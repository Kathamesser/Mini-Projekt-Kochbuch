"""
models.py
Datenklassen: beschreiben, wie ein Rezept und eine Zutat im Programm aussehen.
Hier steht KEIN Datenbank-Code und KEIN HTML, nur die Daten selbst.
"""


class Zutat:
    """Eine Zutat eines Rezepts, z. B. Menge '200', Einheit 'g', Name 'Mehl'."""

    def __init__(self, name, menge="", einheit=""):
        # Keine ID im Objekt nötig: die Datenbank-Klasse speichert Zutaten immer zusammen mit ihrem Rezept
        self.name = name
        self.menge = menge        # Text, damit auch "1/2" oder "1,5" geht
        self.einheit = einheit    # z. B. "g", "ml", "EL" (darf leer sein, z. B. bei "3 Eier")

    def als_text(self):
        """Lesbare Form für die Rezeptseite, z. B. '200 g Mehl'. Leere Teile fallen weg."""
        return " ".join(teil for teil in (self.menge, self.einheit, self.name) if teil)


class Rezept:
    """Ein Rezept mit seinen Zutaten."""

    KATEGORIEN = ["Frühstück", "Hauptgericht", "Dessert", "Backen", "Snack", "Getränk"]

    def __init__(self, titel, kategorie, dauer, anleitung, id=None, zutaten=None):
        self.id = id                # wird von der Datenbank vergeben (SQLite: Zahl, z. B. 3)
        self.titel = titel
        self.kategorie = kategorie
        self.dauer = dauer          # Zubereitungszeit in Minuten
        self.anleitung = anleitung
        self.zutaten = zutaten if zutaten is not None else []  # Liste von Zutat-Objekten

    @staticmethod
    def aus_formular(formular, id=None):
        """Baut aus den Formulardaten (request.form) ein Rezept-Objekt."""
        # Jede Zutaten-Zeile im Formular hat drei Felder mit denselben Namen.
        # getlist() liefert sie als Listen; der i-te Eintrag jeder Liste gehört zur selben Zutat.
        # zip() nimmt aus jeder Liste immer ein Element und packt sie zu einem Tripel zusammen.
        zutaten = []
        for menge, einheit, name in zip(formular.getlist("menge"),
                                        formular.getlist("einheit"),
                                        formular.getlist("zutat")):
            if name.strip():   # Zeilen ohne Zutat-Namen werden ignoriert
                zutaten.append(Zutat(name.strip(), menge.strip(), einheit.strip()))
        return Rezept(
            id=id,
            titel=formular.get("titel", "").strip(),
            kategorie=formular.get("kategorie", ""),
            dauer=Rezept._dauer_als_zahl(formular.get("dauer")),
            anleitung=formular.get("anleitung", "").strip(),
            zutaten=zutaten,
        )

    def fehler(self):
        """Prüft die Pflichtangaben. Gibt eine Liste mit Fehlermeldungen zurück.
        Ist die Liste leer, ist alles in Ordnung und das Rezept darf gespeichert werden."""
        fehler = []
        if not self.titel:
            fehler.append("Bitte einen Titel eingeben.")
        if self.kategorie not in Rezept.KATEGORIEN:
            fehler.append("Bitte eine Kategorie auswählen.")
        if self.dauer <= 0:
            fehler.append("Bitte die Dauer in Minuten eingeben (mindestens 1).")
        if not self.zutaten:
            fehler.append("Bitte mindestens eine Zutat eingeben.")
        return fehler

    @staticmethod
    def _dauer_als_zahl(text):
        """'20' -> 20, '1,5' -> 2, leer oder ungültig -> 0 (statt Absturz)."""
        try:
            return max(0, round(float((text or "0").replace(",", "."))))
        except ValueError:
            return 0
