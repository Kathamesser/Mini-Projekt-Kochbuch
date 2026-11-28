"""Kochbuch – Flask-Webanwendung.

Starten mit:  python main.py   (oder: python app.py)
Dann im Browser öffnen:  http://127.0.0.1:5000

Die eigentliche App steht in app.py, diese Datei startet sie nur.
"""

from app import app

if __name__ == "__main__":
    app.run(debug=True)
