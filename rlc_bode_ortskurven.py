#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# Bodediagramm und Ortskurve von Impedanz und Admittanz einfacher
# R/L/C-Netzwerke - ein interaktives Lernwerkzeug.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026  veryglizzy
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""
Interaktives Lernwerkzeug: Bodediagramm und Ortskurve von Impedanz Z(jω)
und Admittanz Y(jω) einfacher R/L/C-Netzwerke.

Dargestellte Schaltungen
------------------------
  Parallel : R∥C, R∥L, R∥L∥C
  Reihe    : R+C, R+L, R+L+C

Bedienung
---------
  * Radiobuttons links   : Schaltung wählen
  * Schieber R, L, C     : Bauteilwerte (dekadisch, 10^x)
  * Schieber ω           : Markerfrequenz, bezogen auf die Kennfrequenz ω₀
                           der jeweiligen Schaltung. Der Marker erscheint
                           gleichzeitig in allen vier Diagrammen. Sein
                           Stellbereich ist eine halbe Dekade kleiner als
                           der Anzeigebereich, damit der Marker die
                           gerasterte Frequenzachse nie verlassen kann.
  * Button "Zurücksetzen": Bauteilwerte zurück auf 1, Marker zurück auf ω₀

Didaktische Kernaussagen
------------------------
  1. Y = 1/Z  =>  |Y|_dB = -|Z|_dB und arg(Y) = -arg(Z).
     Die beiden Bode-Kurven sind stets Spiegelbilder an der 0-Linie.
  2. Die Inversion w = 1/z bildet Geraden (nicht durch den Ursprung) auf
     Kreise durch den Ursprung ab. Deshalb gilt in jeder der sechs
     Schaltungen: ist die eine Ortskurve eine Gerade, ist die andere ein
     Kreis durch den Ursprung.
       Reihe    R+C / R+L / R+L+C   : Z = Gerade Re{Z}=R   -> Y = Kreis
       Parallel R∥C / R∥L / R∥L∥C   : Y = Gerade Re{Y}=1/R -> Z = Kreis
  3. Der Kreisdurchmesser ist R (Z-Ebene) bzw. 1/R (Y-Ebene).
  4. Kennfrequenz ω₀: 1/(RC) bei RC, R/L bei RL, 1/sqrt(LC) bei RLC.
     Bei RLC ist ω₀ die Resonanzfrequenz - dort wird der Blindanteil null,
     die Ortskurve schneidet die reelle Achse.

Warum das Tool flüssig läuft (drei Maßnahmen)
--------------------------------------------
  1. Artists werden einmalig angelegt und nur per set_data aktualisiert.
     Kein ax.clear(), keine neu erzeugten Legenden, kein loc="best".
  2. Blitting: Ein vollständiges Neuzeichnen der Figure kostet 30..130 ms,
     weil hunderte Tick-, Grid- und Textobjekte gerastert werden. Beim
     Schieben wird deshalb nur der zwischengespeicherte Hintergrund
     wiederhergestellt und die wenigen bewegten Objekte darüber gezeichnet
     (~2..10 ms). Voraussetzung: die Widgets dürfen nicht selbst
     canvas.draw_idle() auslösen -> Widget.drawon = False.
  3. Gerasterte Achsengrenzen: Sie folgen 1-2-5- bzw. 20-dB-Stufen statt
     stetig den Bauteilwerten. Dadurch bleibt der Hintergrund beim Ziehen
     meist gültig, und die Achsen zappeln optisch nicht.
  Zusätzlich bündelt ein Timer schnelle Schieberereignisse
  (REDRAW_INTERVAL_MS) und die log-Achsen bekommen weniger Minor-Ticks.

Layout
------
Beschriftungen im Bedienfeld sind zweispaltig gesetzt: Name linksbündig,
Wert rechtsbündig am Feldrand. Lange Zusatzangaben stehen in einer eigenen,
kleiner gesetzten Zeile. Dadurch kann kein Text mehr aus dem Feld in die
Diagramme laufen. Die Grenzen des Felds stehen in PANEL_* und werden von
check_layout() geprüft; der Test läuft ohne Fenster über
    python3 rlc_bode_ortskurven.py --check-layout
(Exit-Code 0 = alle Texte im Feld, 1 = Überstand).

Plattformen
-----------
Läuft unter Linux, macOS und Windows. Es wird versucht, ein interaktives
Backend zu laden (Qt5Agg -> QtAgg -> TkAgg -> MacOSX). Da matplotlib.use()
den Backend-Import aufschiebt, solange pyplot noch nicht geladen ist, wird
vor der Wahl per importlib.util.find_spec geprüft, ob das zugehörige
GUI-Toolkit überhaupt installiert ist - sonst griffe die Fallback-Kette
nie und das Programm stürzte erst bei der Fenstererzeugung ab. Mit der
Umgebungsvariablen MPLBACKEND kann die Wahl übersteuert werden. Unterstützt ein
Backend kein Blitting, fällt das Tool automatisch auf volles Neuzeichnen
zurück. Alle verwendeten Sonderzeichen sind in den mit matplotlib
ausgelieferten DejaVu-Schriften enthalten.

Abhängigkeiten: numpy, matplotlib (+ PyQt5 oder tkinter für die Anzeige)
"""

import importlib.util
import os
import sys

import numpy as np
import matplotlib

N_POINTS = 600            # Stützstellen der Frequenzachse
N_ANGLE = 181             # Zusatzpunkte, winkeläquidistant auf dem
                          # Ortskurvenkreis (nur RLC, siehe freq_grid)
DECADES = 3.0             # Dekaden ober- und unterhalb von ω₀
MARKER_DECADES = DECADES - 0.5   # Stellbereich des ω-Schiebers; die halbe
                                 # Dekade Reserve deckt die Rasterung
                                 # decade = round(lg ω₀) ab, so dass der
                                 # Marker die x-Achse nie verlassen kann
REDRAW_INTERVAL_MS = 25   # Bündelung schneller Schieberereignisse

# Interaktive Backends und die GUI-Toolkits, von denen sie abhängen.
# matplotlib.use() validiert nur den Namen und importiert das Toolkit erst
# bei der Fenstererzeugung - deshalb muss die Verfügbarkeit hier selbst
# geprüft werden, sonst ist die Fallback-Kette wirkungslos.
BACKEND_CANDIDATES = (
    ("Qt5Agg", ("PyQt5", "PySide2")),
    ("QtAgg", ("PyQt6", "PySide6", "PyQt5", "PySide2")),
    ("TkAgg", ("tkinter",)),
)


def select_backend():
    """Erstes interaktives Backend mit installiertem Toolkit aktivieren."""
    if os.environ.get("MPLBACKEND"):          # Nutzerwunsch hat Vorrang
        return matplotlib.get_backend()
    for candidate, toolkits in BACKEND_CANDIDATES:
        if not any(importlib.util.find_spec(m) for m in toolkits):
            continue
        try:
            matplotlib.use(candidate, force=True)
            return candidate
        except Exception:
            continue
    if sys.platform == "darwin":              # braucht kein Zusatz-Toolkit
        try:
            matplotlib.use("MacOSX", force=True)
            return "MacOSX"
        except Exception:
            pass
    return matplotlib.get_backend()


BACKEND = select_backend()

import matplotlib.pyplot as plt                             # noqa: E402
from matplotlib.patches import FancyBboxPatch               # noqa: E402
from matplotlib.ticker import LogLocator                    # noqa: E402
from matplotlib.widgets import RadioButtons, Slider, Button  # noqa: E402


# --------------------------------------------------------------------------
# Erscheinungsbild
# --------------------------------------------------------------------------

C_Z = "#2a6ebb"      # Impedanz
C_Y = "#c0392b"      # Admittanz
C_M = "#101418"      # Marker
C_WC = "#8d95a0"     # Kennfrequenz-Linie
C_INK = "#1b2027"    # Schrift
C_MUTE = "#8a929c"   # Schrift gedämpft
C_PANEL = "#f3f4f7"  # Bedienfeld
C_EDGE = "#d8dbe1"   # feine Rahmen
C_TRACK = "#d5d8de"  # Schieber-Schiene
C_PLOTBG = "#fdfdfe"

PANEL_X0, PANEL_X1 = 0.014, 0.262     # Bedienfeld in Figure-Koordinaten
LX, RX = 0.034, 0.242                 # Textspalten links / rechts
SLIDER_BOX = (0.034, 0.208, 0.019)    # x, Breite, Höhe der Schieber
PLOT_LEFT = 0.325                     # linker Rand der Diagrammfläche


# --------------------------------------------------------------------------
# Modell
# --------------------------------------------------------------------------

CIRCUITS = [
    ("Parallel:  R ∥ C",      "p_rc"),
    ("Parallel:  R ∥ L",      "p_rl"),
    ("Parallel:  R ∥ L ∥ C",  "p_rlc"),
    ("Reihe:  R + C",         "s_rc"),
    ("Reihe:  R + L",         "s_rl"),
    ("Reihe:  R + L + C",     "s_rlc"),
]
LABEL2KEY = {lab: key for lab, key in CIRCUITS}

USED_ELEMENTS = {
    "p_rc": "RC", "p_rl": "RL", "p_rlc": "RLC",
    "s_rc": "RC", "s_rl": "RL", "s_rlc": "RLC",
}


def char_frequency(key, R, L, C):
    """Kennfrequenz ω₀ der Schaltung in rad/s."""
    if key in ("p_rc", "s_rc"):
        return 1.0 / (R * C)
    if key in ("p_rl", "s_rl"):
        return R / L
    return 1.0 / np.sqrt(L * C)          # RLC: Resonanzfrequenz


def zy(key, w, R, L, C):
    """Impedanz Z(jω) und Admittanz Y(jω) als komplexe Arrays.

    Berechnet wird jeweils die 'natürliche' Größe der Topologie exakt
    (Y bei Parallel-, Z bei Reihenschaltung); die andere folgt durch
    genau eine Inversion."""
    jw = 1j * np.asarray(w, dtype=float)

    if key == "p_rc":
        Y = 1.0 / R + jw * C
    elif key == "p_rl":
        Y = 1.0 / R + 1.0 / (jw * L)
    elif key == "p_rlc":
        Y = 1.0 / R + jw * C + 1.0 / (jw * L)
    elif key == "s_rc":
        Z = R + 1.0 / (jw * C)
    elif key == "s_rl":
        Z = R + jw * L
    elif key == "s_rlc":
        Z = R + jw * L + 1.0 / (jw * C)
    else:
        raise ValueError("unbekannte Schaltung: %s" % key)

    if key.startswith("p_"):
        return 1.0 / Y, Y
    return Z, 1.0 / Z


def db(x):
    return 20.0 * np.log10(np.abs(x))


def freq_grid(key, wc, R, L, C):
    """Frequenzraster: dekadisch gerastertes log-Grundraster; bei RLC
    zusätzlich Punkte, die auf dem Ortskurvenkreis winkeläquidistant
    liegen.

    Hintergrund: Bei hoher Güte Q wird der Kreis fast vollständig in
    einem Band der Breite ~ω₀/Q um die Resonanz durchlaufen. Ein rein
    logarithmisches Raster legt dorthin nur wenige Stützstellen - der
    Kreis würde als Polygon gezeichnet (und die Resonanzspitze im
    Bodediagramm abgestumpft).

    Herleitung: Die Gerade (Re = const) lässt sich als 1 + j·tanφ
    parametrisieren; ihre Inversion ist (d/2)·(1 + e^(-j2φ)) - der
    Kreiswinkel ist also exakt 2φ, äquidistantes φ ergibt äquidistante
    Kreispunkte. Mit u = ω/ω₀ gilt tanφ = Q·(u - 1/u), wobei
    Q = R·sqrt(C/L) (parallel) bzw. Q = sqrt(L/C)/R (Reihe). Auflösen
    nach u (positive Wurzel der quadratischen Gleichung):
        t = tanφ / Q,   u = (t + sqrt(t² + 4)) / 2  > 0.

    Rückgabe: (decade, w_lo, w_hi, w) - die Achsengrenzen bleiben auf
    dem dekadischen Raster, auch wenn Zusatzpunkte darüber hinausragen."""
    decade = float(np.round(np.log10(wc)))
    w_lo = 10.0 ** (decade - DECADES)
    w_hi = 10.0 ** (decade + DECADES)
    w = np.logspace(decade - DECADES, decade + DECADES, N_POINTS)
    if key in ("p_rlc", "s_rlc"):
        q = R * np.sqrt(C / L) if key == "p_rlc" else np.sqrt(L / C) / R
        phi = np.linspace(-0.5 * np.pi, 0.5 * np.pi, N_ANGLE + 2)[1:-1]
        t = np.tan(phi) / q
        u = 0.5 * (t + np.sqrt(t * t + 4.0))    # ω/ω₀, stets > 0
        w = np.unique(np.concatenate([w, wc * u]))
    return decade, w_lo, w_hi, w


def deg(x):
    return np.degrees(np.angle(x))


def nice_scale(v):
    """Kleinster Wert aus {1,2,5}·10^k, der >= v ist (stabile Achsen)."""
    k = np.floor(np.log10(v))
    mant = v / 10.0 ** k
    for m in (1.0, 2.0, 5.0):
        if mant <= m * (1.0 + 1e-9):
            return m * 10.0 ** k
    return 10.0 ** (k + 1)


def _fmt(x):
    """Kompakte Zahlendarstellung."""
    x = float(x)
    if x == 0:
        return "0"
    if 1e-3 <= abs(x) < 1e4:
        return "%.4g" % x
    return "%.3e" % x


def _pol(v, unit):
    """Betrag und Winkel, z. B. '0.707 Ω ∠ +45.0°'."""
    return "%s %s ∠ %+.1f°" % (_fmt(abs(v)), unit, deg(v))


def _rect(v, unit):
    """Real- und Imaginärteil, z. B. '0.500 + j0.500 Ω'."""
    sign = "+" if v.imag >= 0 else "−"
    return "%s %s j%s %s" % (_fmt(v.real), sign, _fmt(abs(v.imag)), unit)


# --------------------------------------------------------------------------
# Blitting
# --------------------------------------------------------------------------

class BlitManager:
    """Hintergrund zwischenspeichern, nur bewegte Artists neu zeichnen."""

    def __init__(self, canvas, artists):
        self.canvas = canvas
        self.artists = [a for a in artists if a is not None]
        for a in self.artists:
            a.set_animated(True)
        self.background = None
        self.supported = True
        canvas.mpl_connect("draw_event", self._on_draw)

    def _on_draw(self, _event):
        if not self.supported:
            return
        try:
            self.background = self.canvas.copy_from_bbox(
                self.canvas.figure.bbox)
            self._draw_artists()
            self.canvas.blit(self.canvas.figure.bbox)
        except Exception:
            self.disable()

    def _draw_artists(self):
        fig = self.canvas.figure
        for a in self.artists:
            fig.draw_artist(a)

    def disable(self):
        """Blitting nicht möglich/gewollt -> normaler Betrieb."""
        self.supported = False
        for a in self.artists:
            a.set_animated(False)

    def update(self):
        if not self.supported or self.background is None:
            self.canvas.draw_idle()
            return
        try:
            self.canvas.restore_region(self.background)
            self._draw_artists()
            self.canvas.blit(self.canvas.figure.bbox)
            self.canvas.flush_events()
        except Exception:
            self.disable()
            self.canvas.draw_idle()


# --------------------------------------------------------------------------
# Anwendung
# --------------------------------------------------------------------------

class App:
    def __init__(self):
        self.key = CIRCUITS[0][1]
        self.R = self.L = self.C = 1.0
        self._view = None
        self._force_full = True
        self._dirty = False
        self._timer = None

        self.fig = plt.figure(figsize=(14.2, 8.2), facecolor="white")
        try:
            self.fig.canvas.manager.set_window_title(
                "Bodediagramm und Ortskurve – R/L/C-Netzwerke")
        except Exception:
            pass

        gs = self.fig.add_gridspec(2, 2, left=PLOT_LEFT, right=0.972,
                                   top=0.925, bottom=0.085,
                                   hspace=0.42, wspace=0.20)
        self.ax_mag = self.fig.add_subplot(gs[0, 0])
        self.ax_pha = self.fig.add_subplot(gs[1, 0])
        self.ax_nz = self.fig.add_subplot(gs[0, 1])
        self.ax_ny = self.fig.add_subplot(gs[1, 1])

        self._build_artists()
        self._build_panel()
        self.blit = BlitManager(self.fig.canvas, self._animated())
        if not self._sliders_blittable:
            # Ohne Zugriff auf die Slider-Interna würde der Griff beim
            # Ziehen im gecachten Hintergrund "einfrieren" - dann lieber
            # sauber auf volles Neuzeichnen zurückfallen.
            self.blit.disable()
        self._patch_save()
        self.update()

    # -------------------------------------------------- Diagramme
    def _build_artists(self):
        """Alle Zeichenobjekte einmalig anlegen - danach nur noch set_data."""
        for ax in (self.ax_mag, self.ax_pha, self.ax_nz, self.ax_ny):
            ax.set_facecolor(C_PLOTBG)
            ax.tick_params(colors=C_MUTE, labelsize=8.5, length=3)
            for sp in ax.spines.values():
                sp.set_color(C_EDGE)
            ax.xaxis.label.set_color(C_INK)
            ax.yaxis.label.set_color(C_INK)

        # --- Bode Betrag
        ax = self.ax_mag
        ax.set_xscale("log")
        self.l_mz, = ax.plot([], [], color=C_Z, lw=1.9, label="|Z|")
        self.l_my, = ax.plot([], [], color=C_Y, lw=1.9, ls="--", label="|Y|")
        self.v_mag = ax.axvline(1.0, color=C_WC, lw=1.1, ls=":", label="ω₀")
        ax.axhline(0.0, color=C_EDGE, lw=1.0)
        self.p_mz, = ax.plot([], [], "o", ms=6.5, color=C_M, zorder=5)
        self.p_my, = ax.plot([], [], "o", ms=6.5, mfc="white", mec=C_M,
                             mew=1.4, zorder=5)
        ax.set_title("Bodediagramm · Betrag", fontsize=11.5, color=C_INK,
                     pad=8)
        ax.set_ylabel("20·lg|Z/Ω|  bzw.  20·lg|Y/S|   in dB", fontsize=9)

        # --- Bode Phase
        ax = self.ax_pha
        ax.set_xscale("log")
        self.l_pz, = ax.plot([], [], color=C_Z, lw=1.9, label="arg Z")
        self.l_py, = ax.plot([], [], color=C_Y, lw=1.9, ls="--", label="arg Y")
        self.v_pha = ax.axvline(1.0, color=C_WC, lw=1.1, ls=":", label="ω₀")
        ax.axhline(0.0, color=C_EDGE, lw=1.0)
        self.p_pz, = ax.plot([], [], "o", ms=6.5, color=C_M, zorder=5)
        self.p_py, = ax.plot([], [], "o", ms=6.5, mfc="white", mec=C_M,
                             mew=1.4, zorder=5)
        ax.set_ylim(-100, 100)
        ax.set_yticks([-90, -45, 0, 45, 90])
        ax.set_title("Bodediagramm · Phase", fontsize=11.5, color=C_INK, pad=8)
        ax.set_xlabel("Kreisfrequenz ω in rad/s", fontsize=9)
        ax.set_ylabel("Phase in Grad", fontsize=9)

        for ax in (self.ax_mag, self.ax_pha):
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            # Minor-Ticks ausdünnen: 2 statt 8 pro Dekade spart ~100 Artists
            ax.xaxis.set_minor_locator(
                LogLocator(base=10.0, subs=(2.0, 5.0), numticks=100))
            ax.grid(True, which="major", color=C_EDGE, lw=0.8)
            ax.grid(True, which="minor", color=C_EDGE, lw=0.5, alpha=0.6)
            ax.set_axisbelow(True)
            leg = ax.legend(fontsize=8.5, loc="upper right", framealpha=0.92,
                            edgecolor=C_EDGE, borderpad=0.5, handlelength=1.8)
            leg.get_frame().set_linewidth(0.8)

        # --- Ortskurven
        self.l_nz, self.p_nz, self.a_nz = self._locus_artists(
            self.ax_nz, C_Z, "Ortskurve  Z(jω)", "Re{Z} in Ω", "Im{Z} in Ω")
        self.l_ny, self.p_ny, self.a_ny = self._locus_artists(
            self.ax_ny, C_Y, "Ortskurve  Y(jω)", "Re{Y} in S", "Im{Y} in S")

    @staticmethod
    def _locus_artists(ax, color, title, xlab, ylab):
        ax.axhline(0.0, color=C_EDGE, lw=1.0)
        ax.axvline(0.0, color=C_EDGE, lw=1.0)
        line, = ax.plot([], [], color=color, lw=1.9)
        pnt, = ax.plot([], [], "o", ms=7, color=C_M, zorder=5)
        arr = ax.annotate("", xy=(0, 0), xytext=(0, 0),
                          arrowprops=dict(arrowstyle="-|>", color=color,
                                          lw=1.5, mutation_scale=14))
        arr.set_visible(False)
        ax.set_aspect("equal", adjustable="box")   # nur einmal setzen
        ax.set_title(title + "     Pfeil: wachsendes ω", fontsize=11.5,
                     color=C_INK, pad=8)
        ax.set_xlabel(xlab, fontsize=9)
        ax.set_ylabel(ylab, fontsize=9)
        ax.grid(True, color=C_EDGE, lw=0.8)
        ax.set_axisbelow(True)
        return line, pnt, arr

    # -------------------------------------------------- Bedienfeld
    def _build_panel(self):
        fig = self.fig
        fig.add_artist(FancyBboxPatch(
            (PANEL_X0, 0.030), PANEL_X1 - PANEL_X0, 0.955,
            transform=fig.transFigure, zorder=-10,
            boxstyle="round,pad=0,rounding_size=0.010",
            facecolor=C_PANEL, edgecolor=C_EDGE, lw=1.0))

        def heading(y, text):
            fig.text(LX, y, text, fontsize=8.5, color=C_MUTE, weight="bold",
                     va="baseline")

        def row(y, name):
            """Name linksbündig, Wert rechtsbündig - kann nicht überlaufen."""
            t_name = fig.text(LX, y, name, fontsize=10, color=C_INK,
                              va="baseline")
            t_val = fig.text(RX, y, "", fontsize=10, color=C_INK,
                             va="baseline", ha="right")
            return t_name, t_val

        def slider(y, lo, hi):
            x, w, h = SLIDER_BOX
            ax = fig.add_axes([x, y, w, h])
            kw = dict(color=C_Z, track_color=C_TRACK, initcolor="none",
                      handle_style=dict(facecolor="white", edgecolor=C_Z,
                                        size=11))
            try:
                s = Slider(ax, "", lo, hi, valinit=0.0, **kw)
            except TypeError:                      # ältere matplotlib
                s = Slider(ax, "", lo, hi, valinit=0.0, color=C_Z)
            s.valtext.set_visible(False)
            s.on_changed(self._on_value)
            return s

        heading(0.952, "SCHALTUNG")
        ax_radio = fig.add_axes([0.030, 0.700, 0.215, 0.238])
        ax_radio.set_facecolor("none")
        for sp in ax_radio.spines.values():
            sp.set_visible(False)
        self.radio = RadioButtons(ax_radio, [lab for lab, _ in CIRCUITS],
                                  active=0, activecolor=C_Z)
        for lbl in self.radio.labels:
            lbl.set_fontsize(9.5)
            lbl.set_color(C_INK)
        self.radio.on_clicked(self._on_circuit)

        heading(0.664, "BAUTEILWERTE")
        self.t_R, self.v_R = row(0.626, "R")
        self.s_R = slider(0.598, -2.0, 2.0)
        self.t_L, self.v_L = row(0.556, "L")
        self.s_L = slider(0.528, -2.0, 2.0)
        self.t_C, self.v_C = row(0.486, "C")
        self.s_C = slider(0.458, -2.0, 2.0)

        heading(0.416, "MARKERFREQUENZ")
        self.t_w, self.v_w = row(0.378, "ω")
        # ±(DECADES - 0.5): Rasterung decade = round(lg ω₀) verschiebt die
        # Achse um höchstens eine halbe Dekade - der Marker bleibt sichtbar.
        self.s_w = slider(0.350, -MARKER_DECADES, MARKER_DECADES)
        self.sub_w = fig.text(LX, 0.318, "", fontsize=8.5, color=C_MUTE,
                              va="baseline")

        ax_btn = fig.add_axes([LX, 0.252, 0.105, 0.040])
        self.btn = Button(ax_btn, "Zurücksetzen", color="#e7e9ee",
                          hovercolor="#dbdee5")
        self.btn.label.set_fontsize(9.5)
        self.btn.label.set_color(C_INK)
        for sp in ax_btn.spines.values():
            sp.set_color(C_EDGE)
        self.btn.on_clicked(self._on_reset)

        heading(0.212, "ARBEITSPUNKT")
        self.info = fig.text(LX, 0.188, "", fontsize=9, color=C_INK,
                             family="DejaVu Sans Mono", va="top",
                             linespacing=1.6)
        fig.text(LX, 0.058, "●  Marker auf Z        ○  Marker auf Y",
                 fontsize=8.5, color=C_MUTE, va="baseline")

        # Kein Widget darf selbst ein volles Neuzeichnen auslösen -
        # das Zeichnen steuert ausschließlich update().
        for wdg in (self.radio, self.btn, self.s_R, self.s_L, self.s_C,
                    self.s_w):
            wdg.drawon = False

    def _animated(self):
        """Artists, die beim Blitting neu gezeichnet werden."""
        arts = [self.l_mz, self.l_my, self.p_mz, self.p_my, self.v_mag,
                self.l_pz, self.l_py, self.p_pz, self.p_py, self.v_pha,
                self.l_nz, self.p_nz, self.a_nz,
                self.l_ny, self.p_ny, self.a_ny,
                self.info, self.sub_w,
                self.v_R, self.v_L, self.v_C, self.v_w]
        # poly und _handle sind matplotlib-Interna (vorhanden bis
        # einschließlich 3.10); fehlen sie einmal, wird Blitting insgesamt
        # deaktiviert statt eingefrorene Slider zu riskieren.
        self._sliders_blittable = True
        for s in (self.s_R, self.s_L, self.s_C, self.s_w):
            poly = getattr(s, "poly", None)
            handle = getattr(s, "_handle", None)
            if poly is None or handle is None:
                self._sliders_blittable = False
            arts.append(poly)
            arts.append(handle)
        return arts

    def _patch_save(self):
        """Animierte Artists werden beim Speichern übersprungen - deshalb
        die Flags während print_figure() kurz zurücknehmen (Toolbar-Button)."""
        canvas = self.fig.canvas
        original = canvas.print_figure

        def print_figure(*args, **kwargs):
            arts = list(self.blit.artists) if self.blit.supported else []
            for a in arts:
                a.set_animated(False)
            try:
                return original(*args, **kwargs)
            finally:
                for a in arts:
                    a.set_animated(True)
                canvas.draw_idle()          # Hintergrund-Cache erneuern

        canvas.print_figure = print_figure

    def start_timer(self):
        """Ereignisse bündeln (nur mit laufender Event-Loop sinnvoll)."""
        try:
            self._timer = self.fig.canvas.new_timer(
                interval=REDRAW_INTERVAL_MS)
            self._timer.add_callback(self._tick)
            self._timer.start()
        except Exception:
            self._timer = None

    # -------------------------------------------------- Callbacks
    def _tick(self):
        if self._dirty:
            self._dirty = False
            self.update()

    def _request_update(self):
        if self._timer is None:
            self.update()
        else:
            self._dirty = True

    def _on_circuit(self, label):
        self.key = LABEL2KEY[label]
        self._force_full = True       # Radiobutton-Markierung neu zeichnen
        self._request_update()

    def _on_value(self, _):
        self._request_update()

    def _on_reset(self, _):
        for s in (self.s_R, self.s_L, self.s_C, self.s_w):
            s.eventson = False        # nur ein Update statt vier
            s.set_val(0.0)
            s.eventson = True
        self._force_full = True
        self._request_update()

    # -------------------------------------------------- Zeichnen
    def update(self):
        self.R = 10.0 ** self.s_R.val
        self.L = 10.0 ** self.s_L.val
        self.C = 10.0 ** self.s_C.val

        used = USED_ELEMENTS[self.key]
        for name, unit, val, t_name, t_val in (
                ("R", "Ω", self.R, self.t_R, self.v_R),
                ("L", "H", self.L, self.t_L, self.v_L),
                ("C", "F", self.C, self.t_C, self.v_C)):
            active = name in used
            col = C_INK if active else C_MUTE
            t_name.set_color(col)
            t_val.set_color(col)
            t_val.set_text("%s %s" % (_fmt(val), unit) if active
                           else "– ungenutzt –")

        wc = char_frequency(self.key, self.R, self.L, self.C)
        decade, w_lo, w_hi, w = freq_grid(self.key, wc, self.R, self.L,
                                          self.C)
        Z, Y = zy(self.key, w, self.R, self.L, self.C)

        ratio = 10.0 ** self.s_w.val
        w_m = wc * ratio
        Zm, Ym = zy(self.key, np.array([w_m]), self.R, self.L, self.C)
        Zm, Ym = Zm[0], Ym[0]
        self.v_w.set_text("%s rad/s" % _fmt(w_m))
        self.sub_w.set_text("ω/ω₀ = %s      ω₀ = %s rad/s"
                            % (_fmt(ratio), _fmt(wc)))

        # --- Bode Betrag
        mz, my = db(Z), db(Y)
        self.l_mz.set_data(w, mz)
        self.l_my.set_data(w, my)
        self.v_mag.set_xdata([wc, wc])
        self.p_mz.set_data([w_m], [db(Zm)])
        self.p_my.set_data([w_m], [db(Ym)])

        # --- Bode Phase
        self.l_pz.set_data(w, deg(Z))
        self.l_py.set_data(w, deg(Y))
        self.v_pha.set_xdata([wc, wc])
        self.p_pz.set_data([w_m], [deg(Zm)])
        self.p_py.set_data([w_m], [deg(Ym)])

        # --- Achsengrenzen, auf grobe Stufen gerastert. Nur sichtbare
        # Punkte zählen - Zusatzpunkte können außerhalb der x-Achse liegen.
        vis = (w >= w_lo) & (w <= w_hi)
        lo = 20.0 * np.floor(min(mz[vis].min(), my[vis].min()) / 20.0)
        hi = 20.0 * np.ceil(max(mz[vis].max(), my[vis].max()) / 20.0)
        hi = max(hi, lo + 20.0)             # entartete Grenzen ausschließen
        sz = nice_scale(self.R)
        sy = nice_scale(1.0 / self.R)
        view = (decade, lo, hi, sz, sy)
        if view != self._view:
            self._view = view
            self.ax_mag.set_xlim(w_lo, w_hi)
            self.ax_mag.set_ylim(lo, hi)
            self.ax_pha.set_xlim(w_lo, w_hi)
            self._set_locus_limits(self.ax_nz, sz)
            self._set_locus_limits(self.ax_ny, sy)
            self._force_full = True

        # --- Ortskurven
        self._update_locus(self.ax_nz, self.l_nz, self.p_nz, self.a_nz, Z, Zm)
        self._update_locus(self.ax_ny, self.l_ny, self.p_ny, self.a_ny, Y, Ym)

        self.info.set_text("Z = %s\n    %s\nY = %s\n    %s"
                           % (_rect(Zm, "Ω"), _pol(Zm, "Ω"),
                              _rect(Ym, "S"), _pol(Ym, "S")))

        if self._force_full:
            self._force_full = False
            self.fig.canvas.draw_idle()     # löst _on_draw -> neuer Cache
        else:
            self.blit.update()              # schneller Pfad

    @staticmethod
    def _set_locus_limits(ax, scale):
        ax.set_xlim(-0.28 * scale, 1.35 * scale)
        ax.set_ylim(-0.82 * scale, 0.82 * scale)

    @staticmethod
    def _update_locus(ax, line, point, arrow, F, marker):
        re, im = F.real, F.imag
        line.set_data(re, im)
        point.set_data([marker.real], [marker.imag])

        x0, x1 = ax.get_xlim()
        y0, y1 = ax.get_ylim()
        inside = np.flatnonzero((re > x0) & (re < x1) & (im > y0) & (im < y1))
        if inside.size > 4:
            i = int(inside[inside.size // 2])
            arrow.set_position((re[i], im[i]))
            arrow.xy = (re[i + 1], im[i + 1])
            arrow.set_visible(True)
        else:
            arrow.set_visible(False)


def check_layout(app, verbose=True):
    """Prüft, ob Texte des Bedienfelds im Feld bleiben (Regressionstest)."""
    fig = app.fig
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    x0 = PANEL_X0 * fig.bbox.width
    x1 = PANEL_X1 * fig.bbox.width
    plot_x = PLOT_LEFT * fig.bbox.width
    bad = []
    texts = [app.t_R, app.v_R, app.t_L, app.v_L, app.t_C, app.v_C,
             app.t_w, app.v_w, app.sub_w, app.info]
    for t in texts:
        bb = t.get_window_extent(rend)
        if bb.x0 < x0 or bb.x1 > x1 or bb.x1 > plot_x:
            bad.append((t.get_text()[:30], round(bb.x0, 1), round(bb.x1, 1)))
    if verbose:
        print("Bedienfeld: %.0f..%.0f px, Diagramme ab %.0f px"
              % (x0, x1, plot_x))
        print("überstehende Texte:", bad if bad else "keine")
    return bad


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)

    if "--check-layout" in args:
        # Regressionstest des Bedienfelds - braucht kein Fenster und
        # funktioniert deshalb auch mit dem Agg-Backend (z. B. in CI).
        plt.switch_backend("Agg")
        app = App()
        bad = check_layout(app)
        return 1 if bad else 0

    if matplotlib.get_backend().lower() == "agg":
        print("Kein interaktives Backend gefunden (aktuell: Agg).",
              file=sys.stderr)
        print("Installieren Sie PyQt5 oder tkinter, oder setzen Sie MPLBACKEND.",
              file=sys.stderr)
        return 1
    print("Matplotlib-Backend: %s" % matplotlib.get_backend())
    app = App()
    app.start_timer()
    plt.show()
    return 0


if __name__ == "__main__":
    sys.exit(main())
