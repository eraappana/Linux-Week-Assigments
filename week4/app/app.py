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
    </main>
</body>
</html>""")

    response.headers["Cache-Control"] = "no-store"
    return response
