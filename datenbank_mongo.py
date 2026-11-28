"""
datenbank_mongo.py  (ALTE MongoDB-Version, wird gerade nicht benutzt)
Um sie zu benutzen: in app.py "from datenbank_mongo import Datenbank" schreiben und pymongo installieren.
Die Klasse Datenbank ist die EINZIGE Stelle im Programm, die mit MongoDB spricht.
Jede Methode ist eine Abfrage. Sie gibt Rezept-/Zutat-Objekte aus models.py zurück,
damit app.py nichts über MongoDB wissen muss.

Aufbau in MongoDB:
  Datenbank "rezeptbuch"  ->  Collection "rezepte"  ->  ein Dokument pro Rezept
  Die Zutaten stecken als Liste DIREKT im Rezept-Dokument (eingebettet), z. B.:
  {
    "_id": ObjectId("..."),
    "titel": "Pfannkuchen", "kategorie": "Frühstück", "dauer": 20,
    "anleitung": "...",
    "zutaten": [ {"name": "Mehl", "menge": "250", "einheit": "g"}, {"name": "Eier", "menge": "3", "einheit": ""} ]
  }
"""

from bson import ObjectId
from pymongo import MongoClient

from models import Rezept, Zutat


class Datenbank:

    def __init__(self, url="mongodb://localhost:27017", datenbankname="rezeptbuch", client=None):
        # client kann man zum Testen von außen übergeben, sonst verbinden wir uns mit dem MongoDB-Server
        self.client = client if client is not None else MongoClient(url)
        self.rezepte = self.client[datenbankname]["rezepte"]  # die Collection
        if self.rezepte.count_documents({}) == 0:
            self.beispieldaten_einfuegen()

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

    # ---------- Lesen (find) ----------

    def alle_rezepte(self):
        """Liste aller Rezepte, nach Titel sortiert (für das Dropdown im Menü)."""
        dokumente = self.rezepte.find().sort("titel", 1)
        return [self._dokument_zu_rezept(d) for d in dokumente]

    def rezept_holen(self, rezept_id):
        """Ein Rezept mit seinen Zutaten, oder None wenn es die ID nicht gibt."""
        if not ObjectId.is_valid(rezept_id):
            return None
        dokument = self.rezepte.find_one({"_id": ObjectId(rezept_id)})
        if dokument is None:
            return None
        return self._dokument_zu_rezept(dokument)

    # ---------- Schreiben (insert / update / delete) ----------

    def rezept_hinzufuegen(self, rezept):
        """Speichert ein neues Rezept und gibt die neue ID (als Text) zurück."""
        ergebnis = self.rezepte.insert_one(self._rezept_zu_dokument(rezept))
        rezept.id = str(ergebnis.inserted_id)
        return rezept.id

    def rezept_aendern(self, rezept):
        """Überschreibt die Felder eines vorhandenen Rezepts (Zutaten inklusive)."""
        self.rezepte.update_one({"_id": ObjectId(rezept.id)},
                                {"$set": self._rezept_zu_dokument(rezept)})

    def rezept_loeschen(self, rezept_id):
        """Löscht ein Rezept. Die Zutaten sind Teil des Dokuments und verschwinden mit."""
        if ObjectId.is_valid(rezept_id):
            self.rezepte.delete_one({"_id": ObjectId(rezept_id)})

    # ---------- Umwandlung Objekt <-> Dokument (nur intern) ----------

    def _rezept_zu_dokument(self, rezept):
        """Rezept-Objekt -> Dictionary, so wie es in MongoDB gespeichert wird."""
        return {
            "titel": rezept.titel,
            "kategorie": rezept.kategorie,
            "dauer": rezept.dauer,
            "anleitung": rezept.anleitung,
            "zutaten": [{"name": z.name, "menge": z.menge, "einheit": z.einheit} for z in rezept.zutaten],
        }

    def _dokument_zu_rezept(self, dokument):
        """MongoDB-Dokument (Dictionary) -> Rezept-Objekt."""
        zutaten = [Zutat(z["name"], z.get("menge", ""), z.get("einheit", "")) for z in dokument.get("zutaten", [])]
        return Rezept(dokument["titel"], dokument.get("kategorie", ""), dokument.get("dauer", 0),
                      dokument.get("anleitung", ""), id=str(dokument["_id"]), zutaten=zutaten)
