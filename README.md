# Bodediagramm & Ortskurve – R/L/C-Netzwerke

Ein interaktives Lernwerkzeug, das für sechs Grundschaltungen gleichzeitig
**Bodediagramm** (Betrag und Phase) und **Ortskurve** (Nyquist-Darstellung) von
**Impedanz Z(jω)** und **Admittanz Y(jω)** zeigt.

Ziel ist nicht die exakte Auslegung einer Schaltung, sondern das *Gefühl* dafür,
wie die vier Darstellungen zusammenhängen: Ein gemeinsamer Marker läuft auf
allen vier Kurven synchron mit, sodass unmittelbar sichtbar wird, welcher Punkt
der Ortskurve zu welcher Stelle im Bodediagramm gehört.

Dargestellte Schaltungen:

* **Parallelschaltungen:** `R ∥ C`, `R ∥ L`, `R ∥ L ∥ C`
* **Reihenschaltungen:** `R + C`, `R + L`, `R + L + C`

---

## Installation

Benötigt werden Python 3.8 oder neuer, NumPy und Matplotlib sowie ein
GUI-Toolkit für die Anzeige:

```bash
pip install numpy matplotlib
```

Dazu **eines** der folgenden Backends:

| Backend | Paket | Bemerkung |
|---|---|---|
| Qt5Agg / QtAgg | `pip install PyQt5` bzw. `PySide6` | schnellste Darstellung |
| TkAgg | Teil von CPython | unter Linux ggf. `python3-tk` nachinstallieren |
| MacOSX | in macOS-Python enthalten | – |

Empfohlen wird Matplotlib ≥ 3.5; ältere Versionen funktionieren, dann sind die
Schieberegler lediglich schlichter gestaltet.

## Start

```bash
python3 rlc_bode_ortskurven.py
```

Das Programm sucht sich selbst ein interaktives Backend
(`Qt5Agg` → `QtAgg` → `TkAgg` → `MacOSX`). Erzwingen lässt sich eines über die
Umgebungsvariable `MPLBACKEND`, z. B. `MPLBACKEND=TkAgg python3 rlc_bode_ortskurven.py`.
Beim Start wird das tatsächlich verwendete Backend ausgegeben.

---

## Bedienung

Das Bedienfeld links ist in vier Abschnitte gegliedert:

**SCHALTUNG** – Auswahl einer der sechs Grundschaltungen.

**BAUTEILWERTE** – Je ein Schieber für R, L und C. Die Skala ist dekadisch und
läuft von 10⁻² bis 10², die Werte reichen also von 0,01 bis 100 (Ω, H, F).
Bauteile, die in der gewählten Schaltung nicht vorkommen, werden ausgegraut.

**MARKERFREQUENZ** – Verschiebt den Marker. Der Schieber arbeitet *relativ* zur
Kennfrequenz ω₀ der aktuellen Schaltung (Bereich ω/ω₀ = 10⁻³ … 10³), damit der
Marker beim Ändern der Bauteilwerte immer im interessanten Bereich bleibt.

**ARBEITSPUNKT** – Z und Y am Marker, jeweils in kartesischer und in
Polarform. In den Bodediagrammen gehört der **gefüllte** Marker zu Z, der
**offene** zu Y.

Die Werkzeugleiste von Matplotlib (Zoom, Verschieben, Speichern) funktioniert
wie gewohnt. Mit `q` schließt sich das Fenster.

---

## Was man an den Diagrammen ablesen kann

Die Bauteilwerte sind bewusst frei wählbar, aber mit den Vorgabewerten
R = L = C = 1 liegt die Kennfrequenz bei ω₀ = 1 rad/s — praktisch, um die
grundsätzliche Form der Kurven zu studieren.

**1. Y und Z sind Spiegelbilder.** Wegen Y = 1/Z gilt
|Y|<sub>dB</sub> = −|Z|<sub>dB</sub> und arg Y = −arg Z. Beide Bode-Kurven
spiegeln sich an der 0-Linie. Wer eine der beiden Darstellungen verstanden hat,
kennt die andere.

**2. Gerade ↔ Kreis.** Die Inversion w = 1/z bildet eine Gerade, die nicht durch
den Ursprung geht, auf einen Kreis durch den Ursprung ab. Deshalb gilt in jeder
der sechs Schaltungen: Ist die eine Ortskurve eine Gerade, ist die andere ein
Kreis.

| | Z-Ortskurve | Y-Ortskurve |
|---|---|---|
| Reihenschaltungen | Gerade bei Re{Z} = R | Kreis, Durchmesser 1/R |
| Parallelschaltungen | Kreis, Durchmesser R | Gerade bei Re{Y} = 1/R |

Am R-Schieber lässt sich das direkt beobachten: Der Kreisdurchmesser folgt R
bzw. 1/R, die Gerade wandert entsprechend.

**3. Die Kennfrequenz ω₀** ist in den Bodediagrammen gepunktet eingezeichnet:

| Schaltung | ω₀ | Bedeutung |
|---|---|---|
| RC | 1/(RC) | Grenzfrequenz, Phase ±45° |
| RL | R/L | Grenzfrequenz, Phase ±45° |
| RLC | 1/√(LC) | Resonanz, Blindanteil = 0 |

Bei den RLC-Varianten schneidet die Ortskurve bei ω₀ die reelle Achse — genau
dort, wo im Phasendiagramm der Nulldurchgang liegt. Der Marker macht diesen
Zusammenhang sichtbar, wenn man ihn über die Resonanz hinwegzieht.

**4. Grenzwerte.** Für ω → 0 wirkt L als Kurzschluss und C als Unterbrechung,
für ω → ∞ umgekehrt. Die Enden der Ortskurven und die Asymptoten im
Bodediagramm sind nichts anderes als diese beiden Grenzfälle.

---

## Aufbau des Programms

Alles steckt in einer Datei. Die interessanten Stellen:

| Funktion / Klasse | Aufgabe |
|---|---|
| `zy(key, w, R, L, C)` | Physik: liefert Z und Y als komplexe Arrays |
| `char_frequency(...)` | Kennfrequenz ω₀ der jeweiligen Schaltung |
| `App._build_artists()` | legt alle Zeichenobjekte **einmalig** an |
| `App.update()` | rechnet neu und aktualisiert die Objekte per `set_data` |
| `BlitManager` | schneller Zeichenpfad |
| `check_layout(app)` | Regressionstest fürs Bedienfeld-Layout |

### Warum das Tool flüssig läuft

Ein vollständiges Neuzeichnen der Figure kostet 30–130 ms, weil einige hundert
Tick-, Gitter- und Textobjekte gerastert werden müssen. Beim Ziehen eines
Schiebers wäre das pro Mausereignis fällig — spürbares Ruckeln. Dagegen wirken
drei Maßnahmen:

1. **Persistente Artists.** Kein `ax.clear()`, keine neu erzeugten Legenden und
   kein `loc="best"` (das prüft die Überlappung mit allen Datenpunkten). Nur
   `set_data`.
2. **Blitting.** Nach einem vollen Zeichenvorgang wird der Hintergrund als
   Bitmap zwischengespeichert; danach werden nur dieser Block und die wenigen
   bewegten Objekte gezeichnet. Wichtig dabei: `Widget.drawon = False`, sonst
   löst Matplotlibs Slider bei *jeder* Mausbewegung selbst ein volles
   Neuzeichnen aus.
3. **Gerasterte Achsengrenzen.** Sie folgen 1-2-5-Stufen (Ortskurven),
   20-dB-Stufen (Betrag) und ganzen Dekaden (Frequenz) statt stetig den
   Bauteilwerten. So bleibt der zwischengespeicherte Hintergrund beim Ziehen
   meist gültig — und die Achsen zappeln optisch nicht.

Unterstützt ein Backend kein Blitting, schaltet der `BlitManager` sich selbst ab
und das Programm läuft normal weiter, nur langsamer.

### Stellschrauben

Oben in der Datei:

| Konstante | Vorgabe | Wirkung |
|---|---|---|
| `N_POINTS` | 600 | Stützstellen der Frequenzachse |
| `DECADES` | 3.0 | dargestellter Bereich um ω₀ |
| `REDRAW_INTERVAL_MS` | 25 | Bündelung schneller Mausereignisse |
| `PANEL_X0`, `PANEL_X1`, `LX`, `RX`, `SLIDER_BOX`, `PLOT_LEFT` | – | Geometrie des Bedienfelds |

Die Zeichenzeit skaliert direkt mit der Pixelfläche — wer mehr Reserve braucht,
verkleinert `figsize` in `App.__init__`.

### Layout prüfen

Nach Änderungen an der Geometrie:

```python
import rlc_bode_ortskurven as m
app = m.App()
m.check_layout(app)     # meldet Texte, die aus dem Bedienfeld laufen
```

Die Funktion vergleicht die Bounding-Box jedes Panel-Texts mit den Feldgrenzen.
Sinnvoll ist es, das über Extremwerte aller Schieber laufen zu lassen, weil die
Beschriftungen dann am breitesten werden.

---

## Bekannte Eigenheiten

* Ohne interaktives Backend (nur `Agg` verfügbar) bricht das Programm mit einem
  Hinweis ab, statt ein leeres Fenster zu zeigen.
* Beim Speichern über die Werkzeugleiste werden die für das Blitting als
  `animated` markierten Objekte kurzzeitig zurückgeschaltet, damit sie in der
  Datei landen. Das erledigt `App._patch_save()` automatisch.
* Die Ortskurven-Achsen sind maßstabsgleich (`aspect="equal"`) — Kreise sehen
  deshalb wie Kreise aus, die Achsenbox ist dafür schmaler als die Zelle.

---

## Lizenz

Dieses Programm steht unter der **GNU General Public License, Version 3 oder
später** (GPL-3.0-or-later). Der vollständige Lizenztext liegt der
Veröffentlichung als Datei `COPYING` bei.

    Copyright (C) 2026  <Ihr Name>

    Dieses Programm ist freie Software: Sie können es unter den Bedingungen
    der GNU General Public License, wie von der Free Software Foundation
    veröffentlicht, weitergeben und/oder verändern, entweder gemäß Version 3
    der Lizenz oder (nach Ihrer Option) jeder späteren Version.

    Die Veröffentlichung erfolgt in der Hoffnung, dass es Ihnen von Nutzen
    sein wird, aber OHNE IRGENDEINE GARANTIE, sogar ohne die implizite
    Garantie der MARKTREIFE oder der EIGNUNG FÜR EINEN BESTIMMTEN ZWECK.
    Details finden Sie in der GNU General Public License.

Wer das Programm verändert und weitergibt, muss den geänderten Quelltext
ebenfalls unter der GPLv3 zur Verfügung stellen.

## Abhängigkeiten

| Paket | Lizenz | Anmerkung |
|---|---|---|
| NumPy | BSD-3-Clause | GPL-verträglich |
| Matplotlib | Matplotlib-Lizenz (BSD-verträglich) | GPL-verträglich |
| DejaVu-Schriften | permissiv, liegen Matplotlib bei | werden nicht mitverteilt |
| PyQt5 / PyQt6 | GPL v3 oder kommerziell | GPL-verträglich |
| PySide6 | LGPL v3 oder kommerziell | GPL-verträglich |
| Tkinter | PSF-Lizenz | Teil von CPython |

Alle möglichen Backends sind mit der GPLv3 vereinbar — bei dieser Lizenzwahl
stellt sich die sonst heikle PyQt-Frage also nicht. Keine dieser Bibliotheken
wird hier mitverteilt; das Programm importiert Qt auch nirgends direkt, die
Backend-Auswahl übernimmt Matplotlib zur Laufzeit.
