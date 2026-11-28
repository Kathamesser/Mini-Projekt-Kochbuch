"""
datenbank.py
Die Klasse Datenbank ist die EINZIGE Stelle im Programm, die mit der Datenbank spricht.
Jede Methode ist eine Abfrage. Sie gibt Rezept-/Zutat-Objekte aus models.py zurück,
damit app.py nichts über SQL wissen muss.
(Die alte MongoDB-Version liegt in datenbank_mongo.py und hat GENAU die gleichen Methoden.
 Wenn wir wechseln, ändert sich nur die import-Zeile in app.py.)

Wir benutzen SQLite: die ganze Datenbank ist EINE Datei (rezeptbuch.db).
sqlite3 gehört zur Python-Standardbibliothek, man muss nichts installieren und keinen Server starten.

Aufbau: zwei Tabellen, verbunden über einen Fremdschlüssel

  rezepte                              zutaten
  +----+-------------+-----+           +----+-----------+-----------+-------+---------+
  | id | titel       | ... |           | id | rezept_id | name      | menge  |
  +----+-------------+-----+           +----+-----------+-----------+-------+---------+
  |  1 | Pfannkuchen | ... |  <--+--+  |  1 |     1     | Mehl      | 250 g  |
  +----+-------------+-----+     '--+  |  2 |     1     | Eier      | 3      |
                                       +----+-----------+-----------+--------+

  zutaten.rezept_id zeigt auf rezepte.id  ->  so weiß jede Zutat, zu welchem Rezept sie gehört.
  Ein Rezept hat viele Zutaten (1:n-Beziehung).
"""

import os
import sqlite3

from models import Rezept, Zutat

# Die Datenbankdatei liegt immer im Projektordner (neben dieser Datei),
# egal aus welchem Ordner man das Programm startet.
STANDARD_DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rezeptbuch.db")


class Datenbank:

    def __init__(self, dateiname=STANDARD_DATEI):
        # Der Dateiname der Datenbank. Gibt es die Datei noch nicht, legt SQLite sie automatisch an.
        # Zum Testen kann man einen anderen Dateinamen übergeben, z. B. Datenbank("test.db").
        self.dateiname = dateiname
        self.tabellen_anlegen()
        if self._anzahl_rezepte() == 0:
            self.beispieldaten_einfuegen()

    def _verbinden(self):
        """Öffnet eine Verbindung zur Datenbankdatei.
        Wir verbinden uns für jede Abfrage neu. Das ist einfach und funktioniert auch mit Flask,
        das mehrere Anfragen gleichzeitig (in verschiedenen Threads) bearbeiten kann."""
        verbindung = sqlite3.connect(self.dateiname)
        # Damit wir Spalten mit Namen ansprechen können: zeile["titel"] statt zeile[1]
        verbindung.row_factory = sqlite3.Row
        # SQLite prüft Fremdschlüssel nur, wenn man es einschaltet (muss bei jeder Verbindung passieren)
        verbindung.execute("PRAGMA foreign_keys = ON")
        return verbindung

    def tabellen_anlegen(self):
        """Legt die beiden Tabellen an, falls es sie noch nicht gibt (beim ersten Start)."""
        with self._verbinden() as verbindung:
            verbindung.execute("""
                CREATE TABLE IF NOT EXISTS rezepte (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    titel     TEXT NOT NULL,
                    kategorie TEXT,
                    dauer     INTEGER,
                    anleitung TEXT
                )
            """)
            # FOREIGN KEY: rezept_id muss eine id aus der Tabelle rezepte sein.
            # ON DELETE CASCADE: wird ein Rezept gelöscht, löscht SQLite seine Zutaten automatisch mit.
            verbindung.execute("""
                CREATE TABLE IF NOT EXISTS zutaten (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    rezept_id INTEGER NOT NULL,
                    name      TEXT NOT NULL,
                    menge     TEXT,
                    einheit   TEXT,
                    FOREIGN KEY (rezept_id) REFERENCES rezepte(id) ON DELETE CASCADE
                )
            """)
            self._spalte_einheit_nachruesten(verbindung)

    def _spalte_einheit_nachruesten(self, verbindung):
        """Ältere Datenbankdateien haben noch keine Spalte 'einheit' (da stand z. B. "250 g" komplett in menge).
        Dann fügen wir die Spalte hinzu und teilen die alten Werte am ersten Leerzeichen auf: "250 g" -> "250" + "g"."""
        spalten = [s["name"] for s in verbindung.execute("PRAGMA table_info(zutaten)")]
        if "einheit" in spalten:
            return
        verbindung.execute("ALTER TABLE zutaten ADD COLUMN einheit TEXT")
        for zeile in verbindung.execute("SELECT id, menge FROM zutaten").fetchall():
            teile = (zeile["menge"] or "").split(" ", 1)
            menge = teile[0]
            einheit = teile[1] if len(teile) > 1 else ""
            verbindung.execute("UPDATE zutaten SET menge = ?, einheit = ? WHERE id = ?",
                               (menge, einheit, zeile["id"]))

    def _anzahl_rezepte(self):
        with self._verbinden() as verbindung:
            return verbindung.execute("SELECT COUNT(*) FROM rezepte").fetchone()[0]

    def beispieldaten_einfuegen(self):
        """Damit die App beim ersten Start nicht leer ist."""
        self.rezept_hinzufuegen(Rezept(
            "Pfannkuchen", "Frühstück", 20,
            "Alles verrühren, 10 Minuten ruhen lassen und in der Pfanne ausbacken.",
            zutaten=[Zutat("Mehl", "250", "g"), Zutat("Milch", "500", "ml"),
                     Zutat("Eier", "3"), Zutat("Salz", "1", "Prise")]))
        self.rezept_hinzufuegen(Rezept(
            "Spaghetti mit Tomatensoße", "Hauptgericht", 30,
            "Nudeln kochen. Zwiebel anbraten, Tomaten dazu, würzen, köcheln lassen.",
            zutaten=[Zutat("Spaghetti", "400", "g"), Zutat("Dosentomaten", "1", "Dose"),
                     Zutat("Zwiebel", "1"), Zutat("Olivenöl", "2", "EL")]))
        self.rezept_hinzufuegen(Rezept(
            "Schokomousse", "Dessert", 15,
            "Schokolade schmelzen, Sahne schlagen, beides vorsichtig mischen, kalt stellen.",
            zutaten=[Zutat("Zartbitterschokolade", "200", "g"), Zutat("Sahne", "300", "ml")]))

    # ---------- Lesen (SELECT) ----------

    def alle_rezepte(self):
        """Liste aller Rezepte, nach Titel sortiert (für das Dropdown im Menü)."""
        with self._verbinden() as verbindung:
            zeilen = verbindung.execute("SELECT * FROM rezepte ORDER BY titel").fetchall()
            return [self._zeile_zu_rezept(verbindung, z) for z in zeilen]

    def rezept_holen(self, rezept_id):
        """Ein Rezept mit seinen Zutaten, oder None wenn es die ID nicht gibt."""
        rezept_id = self._id_als_zahl(rezept_id)
        if rezept_id is None:
            return None
        with self._verbinden() as verbindung:
            # Das ? ist ein Platzhalter. SQLite setzt den Wert sicher ein (Schutz vor SQL-Injection).
            zeile = verbindung.execute("SELECT * FROM rezepte WHERE id = ?", (rezept_id,)).fetchone()
            if zeile is None:
                return None
            return self._zeile_zu_rezept(verbindung, zeile)

    # ---------- Schreiben (INSERT / UPDATE / DELETE) ----------

    def rezept_hinzufuegen(self, rezept):
        """Speichert ein neues Rezept mit seinen Zutaten und gibt die neue ID zurück."""
        # "with" sorgt dafür, dass am Ende alles gespeichert wird (commit).
        # Geht etwas schief, wird nichts gespeichert (rollback) -> kein Rezept ohne Zutaten.
        with self._verbinden() as verbindung:
            cursor = verbindung.execute(
                "INSERT INTO rezepte (titel, kategorie, dauer, anleitung) VALUES (?, ?, ?, ?)",
                (rezept.titel, rezept.kategorie, rezept.dauer, rezept.anleitung))
            rezept.id = cursor.lastrowid   # die id, die SQLite gerade vergeben hat
            self._zutaten_speichern(verbindung, rezept)
        return rezept.id

    def rezept_aendern(self, rezept):
        """Überschreibt die Felder eines vorhandenen Rezepts (Zutaten inklusive)."""
        rezept_id = self._id_als_zahl(rezept.id)
        if rezept_id is None:
            return
        rezept.id = rezept_id
        with self._verbinden() as verbindung:
            verbindung.execute(
                "UPDATE rezepte SET titel = ?, kategorie = ?, dauer = ?, anleitung = ? WHERE id = ?",
                (rezept.titel, rezept.kategorie, rezept.dauer, rezept.anleitung, rezept_id))
            # Einfachster Weg für die Zutaten: alle alten löschen und die neuen eintragen
            verbindung.execute("DELETE FROM zutaten WHERE rezept_id = ?", (rezept_id,))
            self._zutaten_speichern(verbindung, rezept)

    def rezept_loeschen(self, rezept_id):
        """Löscht ein Rezept. Die Zutaten löscht SQLite wegen ON DELETE CASCADE automatisch mit."""
        rezept_id = self._id_als_zahl(rezept_id)
        if rezept_id is not None:
            with self._verbinden() as verbindung:
                verbindung.execute("DELETE FROM rezepte WHERE id = ?", (rezept_id,))

    # ---------- Hilfsmethoden (nur intern, deshalb mit _ am Anfang) ----------

    def _zutaten_speichern(self, verbindung, rezept):
        """Trägt alle Zutaten eines Rezepts in die Tabelle zutaten ein."""
        for zutat in rezept.zutaten:
            verbindung.execute(
                "INSERT INTO zutaten (rezept_id, name, menge, einheit) VALUES (?, ?, ?, ?)",
                (rezept.id, zutat.name, zutat.menge, zutat.einheit))

    def _zeile_zu_rezept(self, verbindung, zeile):
        """Eine Zeile aus der Tabelle rezepte -> Rezept-Objekt (holt die Zutaten dazu)."""
        zutaten_zeilen = verbindung.execute(
            "SELECT name, menge, einheit FROM zutaten WHERE rezept_id = ? ORDER BY id", (zeile["id"],)).fetchall()
        zutaten = [Zutat(z["name"], z["menge"] or "", z["einheit"] or "") for z in zutaten_zeilen]
        return Rezept(zeile["titel"], zeile["kategorie"] or "", zeile["dauer"] or 0,
                      zeile["anleitung"] or "", id=zeile["id"], zutaten=zutaten)

    @staticmethod
    def _id_als_zahl(rezept_id):
        """Die ID kommt aus der URL als Text ("3"). SQLite speichert sie als Zahl (3).
        Ist es keine gültige Zahl, geben wir None zurück (-> app.py zeigt dann 404)."""
        try:
            return int(rezept_id)
        except (TypeError, ValueError):
            return None
