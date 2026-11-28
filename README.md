# Kochbuch

Ein digitales Rezeptbuch als kleine Web-App mit **Python**, **Flask** und **SQLite**.
Rezepte lassen sich anlegen, anzeigen, bearbeiten und löschen.

## Funktionen

- **Menü:** alle Rezepte in einem Dropdown auswählen oder ein neues Rezept anlegen
- **Rezept anzeigen:** Kategorie, Dauer, Zutatenliste und Zubereitung
- **Rezept anlegen und bearbeiten:** ein gemeinsames Formular für beides
  - Zutaten werden zeilenweise eingetragen, mit **Menge**, **Einheit** und **Zutat** in eigenen Feldern
  - Zeilen lassen sich mit „+ Zutat hinzufügen“ ergänzen und mit „Entfernen“ löschen
- **Pflichtangaben:** Titel, Kategorie, Dauer und mindestens eine Zutat.
  Fehlt etwas, wird nicht gespeichert und alle fehlenden Angaben werden als Fehlermeldung angezeigt.
- **Löschen mit Nachfrage:** vor dem Löschen öffnet sich ein eigenes Bestätigungsfenster

## Starten

Voraussetzung: Python 3 (getestet mit 3.11).

```bash
pip install -r requirements.txt
python app.py
```

Dann im Browser **http://127.0.0.1:5000** öffnen.

Beim ersten Start wird automatisch die Datenbankdatei `rezeptbuch.db` angelegt und mit drei
Beispielrezepten gefüllt. Man muss also nichts installieren oder einrichten außer Flask.

## Aufbau des Projekts

```
Mini-Projekt-Kochbuch/
├── app.py              Startpunkt: Flask-App mit allen Routen (Seiten)
├── models.py           Datenklassen Rezept und Zutat, Prüfung der Pflichtangaben
├── datenbank.py        Klasse Datenbank: der einzige Ort mit SQL-Code (SQLite)
├── datenbank_mongo.py  ältere Version der Datenbank-Klasse für MongoDB (wird nicht benutzt)
├── main.py             startet ebenfalls die App (python main.py)
├── requirements.txt    benötigte Pakete (Flask)
├── templates/
│   ├── menue.html      Startseite mit Rezeptauswahl
│   ├── rezept.html     Anzeige eines Rezepts + Lösch-Fenster
│   └── formular.html   Formular für Neu und Bearbeiten
└── static/
    ├── style.css       gemeinsames Design für alle Seiten
    └── kochbuch.jpg    Cover-Bild
```

Die Aufgaben sind getrennt:

- `app.py` kümmert sich nur um die Seiten: Anfrage annehmen, Daten holen, Template anzeigen.
- `models.py` beschreibt, wie ein Rezept aussieht. Dort steht kein SQL und kein HTML.
- `datenbank.py` spricht mit der Datenbank und gibt fertige `Rezept`-Objekte zurück.

So könnte man die Datenbank austauschen, zum Beispiel zurück auf MongoDB, ohne `app.py` ändern zu müssen.
Es ändert sich nur die `import`-Zeile.

## Seiten (Routen)

| Adresse                       | Was passiert                                   |
|-------------------------------|------------------------------------------------|
| `/`                           | Menü mit allen Rezepten                        |
| `/auswahl?rezept_id=…`        | leitet vom Dropdown zur Rezeptseite weiter     |
| `/rezept/<id>`                | ein Rezept anzeigen                            |
| `/neu`                        | Formular für ein neues Rezept, speichern       |
| `/rezept/<id>/bearbeiten`     | Formular mit den alten Werten, speichern       |
| `/rezept/<id>/loeschen`       | Rezept löschen (nur per Formular, POST)        |

## Datenbank

SQLite speichert alles in einer einzigen Datei. Es gibt zwei Tabellen, verbunden über einen Fremdschlüssel:

- **rezepte**: `id`, `titel`, `kategorie`, `dauer`, `anleitung`
- **zutaten**: `id`, `rezept_id`, `name`, `menge`, `einheit`

`zutaten.rezept_id` zeigt auf `rezepte.id`. Ein Rezept hat also viele Zutaten (1:n-Beziehung).
Wird ein Rezept gelöscht, löscht SQLite seine Zutaten automatisch mit (`ON DELETE CASCADE`).

Die Datei `rezeptbuch.db` ist nicht im Repository (siehe `.gitignore`), damit die eigenen Rezepte lokal bleiben.
