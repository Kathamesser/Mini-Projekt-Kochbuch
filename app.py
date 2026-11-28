"""
app.py
Startpunkt der Web-App. Jede Route ist eine Seite der App.
Jede Route holt sich Daten über die Klasse Datenbank und gibt sie an ein HTML-Template.
Die Daten liegen in der SQLite-Datei rezeptbuch.db (wird beim ersten Start automatisch angelegt).
Starten mit:  python app.py   ->  im Browser http://127.0.0.1:5000 öffnen
"""

from flask import Flask, render_template, request, redirect, url_for, abort

from datenbank import Datenbank
from models import Rezept

app = Flask(__name__)
db = Datenbank()  # öffnet bzw. erstellt die SQLite-Datei rezeptbuch.db


@app.route("/")
def menue():
    """Das Menü: Dropdown mit allen Rezepten + Button 'Neues Rezept'."""
    rezepte = db.alle_rezepte()
    return render_template("menue.html", rezepte=rezepte)


@app.route("/auswahl")
def rezept_auswaehlen():
    """Wird vom Dropdown im Menü aufgerufen: liest die gewählte ID und leitet zur Rezeptseite weiter."""
    rezept_id = request.args.get("rezept_id")
    if not rezept_id:
        return redirect(url_for("menue"))
    return redirect(url_for("rezept_anzeigen", rezept_id=rezept_id))


@app.route("/rezept/<rezept_id>")
def rezept_anzeigen(rezept_id):
    """Zeigt ein Rezept mit Zutaten."""
    rezept = db.rezept_holen(rezept_id)
    if rezept is None:
        abort(404)
    return render_template("rezept.html", rezept=rezept)


@app.route("/neu", methods=["GET", "POST"])
def rezept_neu():
    """Button 'Neues Rezept': GET zeigt das leere Formular, POST speichert es."""
    if request.method == "POST":
        rezept = Rezept.aus_formular(request.form)
        fehler = rezept.fehler()
        if fehler:
            # Pflichtangabe fehlt: Formular mit den eingegebenen Werten und den Fehlermeldungen nochmal zeigen
            return render_template("formular.html", rezept=rezept, kategorien=Rezept.KATEGORIEN,
                                   fehler=fehler)
        neue_id = db.rezept_hinzufuegen(rezept)
        return redirect(url_for("rezept_anzeigen", rezept_id=neue_id))
    return render_template("formular.html", rezept=None, kategorien=Rezept.KATEGORIEN)


@app.route("/rezept/<rezept_id>/bearbeiten", methods=["GET", "POST"])
def rezept_bearbeiten(rezept_id):
    """Gleiches Formular wie 'Neu', aber mit den alten Werten vorausgefüllt."""
    rezept = db.rezept_holen(rezept_id)
    if rezept is None:
        abort(404)
    if request.method == "POST":
        geaendert = Rezept.aus_formular(request.form, id=rezept_id)
        fehler = geaendert.fehler()
        if fehler:
            return render_template("formular.html", rezept=geaendert, kategorien=Rezept.KATEGORIEN,
                                   fehler=fehler)
        db.rezept_aendern(geaendert)
        return redirect(url_for("rezept_anzeigen", rezept_id=rezept_id))
    return render_template("formular.html", rezept=rezept, kategorien=Rezept.KATEGORIEN)


@app.route("/rezept/<rezept_id>/loeschen", methods=["POST"])
def rezept_loeschen(rezept_id):
    db.rezept_loeschen(rezept_id)
    return redirect(url_for("menue"))


if __name__ == "__main__":
    app.run(debug=True)
