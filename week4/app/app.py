from flask import Flask, make_response
import pymysql

app = Flask(__name__)


@app.route("/viikko4/")
def index():
    conn = pymysql.connect(
        read_default_file="/etc/viikko4-db.cnf",
        charset="utf8mb4",
        autocommit=True
    )

    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT maara FROM laskuri WHERE id = 1")
            maara = cursor.fetchone()[0]
    finally:
        conn.close()

    response = make_response(f"""<!DOCTYPE html>
<html lang="fi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Viikko 4 – palvelin B</title>
    <style>
        body {{
            background: #071b35;
            color: white;
            font-family: Arial, sans-serif;
            padding: 40px 20px;
        }}
        main {{
            background: #102a4c;
            max-width: 800px;
            margin: auto;
            padding: 30px;
            border-top: 6px solid #e63946;
            border-radius: 8px;
        }}
        h1, h2 {{ color: #ff7884; }}
        .counter {{ font-size: 64px; font-weight: bold; }}
        p {{ line-height: 1.6; }}
        a {{ color: #9bd5ff; }}
    </style>
</head>
<body>
    <main>
        <h1>Viikko 4 – palvelin B</h1>
        <h2>Vain luettava replika</h2>
        <p>Laskuri luetaan B:n paikallisesta MariaDB-tietokannasta.
        Tämän sivun avaaminen ei kasvata laskuria.</p>

        <div class="counter">{maara}</div>

        <p>Laskuri kasvaa A:n viikon 2 sivulla.
        Muutokset siirtyvät B:lle jatkuvan replikoinnin kautta.</p>

        <p><a href="http://195.148.21.103/viikko2/">A:n laskurisivu</a></p>
        <p><a href="http://193.166.25.189/viikko4/">B:n laskurisivu</a></p>
<h2>Tehtävän toteutus</h2>
<p>Loin B:n cPoudassa A:n snapshotista. Palvelimilla on omat IP-osoitteet.</p>

<p>Sivut ovat /var/www-kansiossa. Varmuuskopiot tallennetaan
B:n /var/backups/week4-kansioon tunnin välein cronilla.
Kansion oikeus on 700 ja arkistojen 600.
Siirrossa käytetään erillistä webbackup-käyttäjää ja rajattua SSH-avainta.</p>

<p>MariaDB siirtää laskurin muutokset A:lta B:lle jatkuvasti.
Replikointitunnus sallitaan vain B:n sisäisestä IP-osoitteesta.
B:n tietokanta on read-only ja sivun tunnuksella on vain SELECT-oikeus.
Replikointi ei korvaa vanhoja varmuuskopioita, koska myös poistot siirtyvät.</p>

<p>Testasin molemmat sivut, laskurin päivittymisen ja sen,
ettei B kasvata laskuria. Replikoinnin molemmat säikeet olivat Yes.
Tiedoston palautus onnistui ja sisältö vastasi alkuperäistä.
B:n sivu, replikointi ja varmuuskopioiden vastaanotto toimivat uudelleenkäynnistyksen jälkeen.</p>

<p>Ensimmäinen automaattinen varmuuskopio onnistui 22.11.2026 klo 21.00.
Toinen automaattinen ajo tarkistetaan vielä.</p>

<p>Opin tarkistamaan MariaDB:n tallennuskansion:
tässä se oli /var/lib/mariadb eikä /var/lib/mysql.</p>

<p><a href="https://github.com/eraappana/Linux-Week-Assigments/tree/main/week4">
Tehtävän koodit GitHubissa</a></p>
    </main>
</body>
</html>""")

    response.headers["Cache-Control"] = "no-store"
    return response
