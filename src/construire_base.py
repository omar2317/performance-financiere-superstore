"""Charge la source, exécute les scripts SQL et exporte les résultats : python src/construire_base.py"""
import csv
import re
import sqlite3
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SQL, PROCESSED = RACINE / "sql", RACINE / "data" / "processed"
BASE = RACINE / "data" / "superstore.db"


def lire_source():
    """Le fichier contient trois tableaux à la suite : ventes, responsables, retours."""
    with open(RACINE / "data" / "raw" / "superstore.csv", encoding="utf-8", newline="") as f:
        lignes = list(csv.reader(f))
    i = next(k for k, l in enumerate(lignes) if l[:2] == ["Person", "Region"])
    j = next(k for k, l in enumerate(lignes) if l[:2] == ["Returned", "Order ID"])
    garder = lambda bloc: [l[:2] for l in bloc if any(l)]
    return {"src_ventes": [l for l in lignes[:i] if any(l)], "src_responsables": garder(lignes[i:j]),
            "src_retours": garder(lignes[j:])}


def requetes(texte):
    """Découpe 04_analyses.sql en {nom: requête}."""
    blocs = re.split(r"^-- @(\w+).*$", texte, flags=re.M)
    return dict(zip(blocs[1::2], blocs[2::2]))


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    BASE.unlink(missing_ok=True)
    con = sqlite3.connect(BASE)
    for nom, (entete, *lignes) in lire_source().items():
        con.execute(f"CREATE TABLE {nom} ({', '.join(chr(34) + c + chr(34) + ' TEXT' for c in entete)})")
        con.executemany(f"INSERT INTO {nom} VALUES ({', '.join('?' * len(entete))})", lignes)
    for script in ("01_schema.sql", "02_transformation.sql"):
        con.executescript((SQL / script).read_text(encoding="utf-8"))
    controles = con.execute((SQL / "03_controles.sql").read_text(encoding="utf-8")).fetchall()
    for nom, valeur, attendu in controles:
        print(f"{'OK ' if valeur == attendu else 'KO '} {nom} : {valeur}")
    if any(v != a for _, v, a in controles):
        raise SystemExit("Un contrôle a échoué.")
    for nom, sql in requetes((SQL / "04_analyses.sql").read_text(encoding="utf-8")).items():
        cur = con.execute(sql)
        with open(PROCESSED / f"{nom}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow([c[0] for c in cur.description])
            w.writerows(cur)
    con.commit()
    con.close()


if __name__ == "__main__":
    main()
