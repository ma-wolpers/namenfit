# NamenFit – Architektur (app)

Dieses Dokument beschreibt die modulare Aufteilung von NamenFit im Paket `app`.

## Paketstruktur

```text
app/
├─ app.py
├─ config.py
├─ ui/
│  ├─ startup_dialog.py
│  ├─ ui.py
│  ├─ phase_ui.py
│  ├─ level_dialog.py
│  ├─ learning_menu.py
│  ├─ keybinding_registry.py
│  ├─ popup_policy.py
│  ├─ save_warning.py
│  └─ ui_theme.py
├─ theme_defaults.py
├─ core/
│  ├─ ports.py
│  ├─ session.py
│  ├─ layout.py
│  ├─ models.py
│  ├─ solve_logic.py
│  ├─ quiz_texts.py
│  ├─ feedback.py
│  ├─ stats_format.py
│  ├─ review_scheduler.py
│  └─ learning_profiles.py
└─ storage/
   ├─ progress.py
   └─ app_state_store.py
```

## Verantwortlichkeiten

- `app.py`
  - Startpunkt für den Laufzeitfluss.
  - Verbindet Startdialog, Session-Laden und Quiz-Fenster.

- `config.py`
  - App-Pfade (`bw_gui.files.AppPaths`) und Konfigurationsdataklassen.

- `bootstrap/wiring.py`
  - Composition-Root: Datenordner, beide Stores, `core.ports.SessionPorts`
    (`bw_gui.files.read_bytes`, Quellen-Abfragen aus `storage/source_queries.py`,
    ProgressStore-Fabrik, Datenordner) und die
    Speicherwarnungen (`ui/save_warning.py`).

- `theme_defaults.py`
  - Theme-Default und Schlüsselprüfung ohne UI-Import; `ui/ui_theme.py` exportiert
    beides weiter. Damit importiert `storage/` die UI nicht mehr (Schichtumkehr behoben).

- `ui/*`
  - Tkinter-Interaktion, Dialoge, Layout-Zustände und Theming.
  - `ui.py` orchestriert den Quizablauf.
  - `startup_dialog.py` kapselt Quellenauswahl und Start-Defaults.
  - `keybinding_registry.py` ist die zentrale Registry fuer modebasierte Tastatursteuerung.
  - `popup_policy.py` ist die zentrale Policy fuer Popup-Lifecycle, Fokus und Escape-Verhalten.
  - `hsm_contract.py` und `ui_intents.py` bilden den zentralen HSM-Vertrag fuer Intent-Semantik, Escape-Prioritaet und Transition-Regeln.

- `core/*`
  - Domänenlogik ohne direkte Tkinter-Abhängigkeit; importiert weder `bw_gui` noch `storage`.
  - `ports.py` (`SessionPorts`): alles, was der Kern von außen braucht (CSV lesen,
    `is_file`, `list_folder`, ProgressStore öffnen, Datenordner). Der Kern stellt
    keine eigene Dateisystem-Frage (Etappe B des bw-gui-Plans).
  - `session.py` baut den Runtime-Kontext über die Ports; `log_path_for_csv` legt den
    Namen des versteckten Lernstands neben der CSV fest.
  - `solve_logic.py`, `stats_format.py`, `feedback.py` kapseln Auswertung/Text.
  - `learning_profiles.py` und `review_scheduler.py` kapseln Lernsteuerung.

- `storage/*`
  - Persistenz pro Training (`progress.py`) und globaler App-Status (`app_state_store.py`).
  - `source_queries.py`: die eine Stelle für „gibt es die Quelle noch?“ und „was liegt im
    Foto-Ordner?“ (über `bw_gui.files.query`). Ein leerer Pfad ist nie Datei oder Ordner
    (`Path("")` wäre der aktuelle Ordner).
  - Dateizugriff nur über `bw_gui.files` (Prinzip F): Lesen mit Default bei fehlender oder
    kaputter Datei, Schreiben atomar. Der Lernstand wird nach jedem Speichern wieder
    versteckt (Ersetzen macht ihn sichtbar); einen schreibgeschützten Lernstand hebt
    Namenfit bewusst auf (Nutzerentscheidung 2026-12-14).
  - Speicherfehler gehen an den Pflicht-Callback `on_save_error`; die GUI warnt einmal
    pro Problem (`ui/save_warning.py`, Regel 45).

## Datenfluss pro Aufgabe

1. `ui/ui.py` wählt nächste Person und setzt Phase.
2. Nutzerantworten werden in Widgets erfasst.
3. `ui/ui.py` ruft `core/solve_logic.py` zur fachlichen Auswertung auf.
4. `storage/progress.py` aktualisiert Lernstand und Wiederholungsplan.
5. `core/stats_format.py` erzeugt Statistiktexte.
6. `core/feedback.py` liefert eine kontextabhängige Reaktion.
7. `ui/phase_ui.py` stellt den nächsten Eingabezustand ein.

## Qualitätsziel

Die GUI bleibt wartbar, weil UI, Domänenlogik und Persistenz klar getrennt sind.
