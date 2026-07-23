# RLC Bode & Ortskurven

Interaktives Lernwerkzeug: Bodediagramm und Ortskurve von Impedanz Z(jω) und
Admittanz Y(jω) für sechs R/L/C-Grundschaltungen. Ein gemeinsamer Marker läuft
synchron auf allen vier Kurven mit.

![Screenshot](screenshot.png)

## Funktionen

* Sechs Schaltungen: `R ∥ C`, `R ∥ L`, `R ∥ L ∥ C`, `R + C`, `R + L`, `R + L + C`
* Bodediagramm (Betrag und Phase) sowie Ortskurve, jeweils für Z und Y
* Bauteilwerte live einstellbar, 0.01 … 100
* Arbeitspunkt in kartesischer und Polarform
* Linux, macOS und Windows

## Installation

```bash
pip install numpy matplotlib
```

Zusätzlich wird ein GUI-Backend benötigt — eines von:

* `pip install PyQt5` oder `pip install PySide6`
* Tkinter (unter Debian/Ubuntu: Paket `python3-tk`, sonst meist schon dabei)

Matplotlib ≥ 3.5 wird empfohlen.

## Verwendung

```bash
python3 rlc_bode_ortskurven.py
```

Das Backend wird automatisch gewählt (`Qt5Agg` → `QtAgg` → `TkAgg` → `MacOSX`)
und beim Start ausgegeben. Erzwingen über `MPLBACKEND`:

```bash
MPLBACKEND=TkAgg python3 rlc_bode_ortskurven.py
```

### Bedienelemente

| Element | Funktion |
|---|---|
| **Schaltung** | Auswahl der Grundschaltung |
| **R, L, C** | Bauteilwerte, dekadische Skala 10⁻² … 10² |
| **ω** | Markerfrequenz, relativ zur Kennfrequenz ω₀ (ω/ω₀ = 10⁻³ … 10³) |
| **Zurücksetzen** | alle Werte auf 1 |

Nicht verwendete Bauteile werden ausgegraut. In den Bodediagrammen gehört der
gefüllte Marker zu Z, der offene zu Y. Die Kennfrequenz ω₀ ist gepunktet
eingezeichnet. Zoom, Verschieben und Speichern über die Matplotlib-Werkzeugleiste.

## Konfiguration

Konstanten am Dateianfang:

| Konstante | Vorgabe | Wirkung |
|---|---|---|
| `N_POINTS` | 600 | Stützstellen der Frequenzachse |
| `DECADES` | 3.0 | dargestellter Bereich um ω₀ |
| `REDRAW_INTERVAL_MS` | 25 | Bündelung von Mausereignissen |
| `PANEL_*`, `LX`, `RX`, `SLIDER_BOX`, `PLOT_LEFT` | – | Geometrie des Bedienfelds |

Nach Änderungen an der Geometrie prüft `check_layout(app)`, ob Beschriftungen
aus dem Bedienfeld laufen.

## Fehlerbehebung

**„Kein interaktives Backend gefunden"** — PyQt5, PySide6 oder Tkinter
installieren.

**Träge Darstellung** — `figsize` in `App.__init__` verkleinern oder
`N_POINTS` reduzieren. Meldet `app.blit.supported` den Wert `False`, greift der
beschleunigte Zeichenpfad nicht.

## Lizenz

GPLv3 — siehe [LICENSE](LICENSE).
