import csv
import sqlite3
import sys
from pathlib import Path
import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
import construire_base


@pytest.fixture(scope="module")
def con():
    construire_base.main()  # s'arrête si un contrôle SQL échoue
    c = sqlite3.connect(construire_base.BASE)
    yield c
    c.close()


def un(con, sql):
    return con.execute(sql).fetchone()[0]


def test_totaux(con):
    assert un(con, "SELECT ROUND(SUM(ventes), 2) FROM fait_ventes") == 2296919.49
    assert un(con, "SELECT ROUND(SUM(profit), 2) FROM fait_ventes") == 286409.08


def test_cles_etrangeres(con):
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []


def test_dates(con):
    """Recalcul indépendant des dates avec Python."""
    from datetime import datetime
    brut = {int(l[0]): datetime.strptime(l[2], "%m/%d/%Y").strftime("%Y-%m-%d") for l in construire_base.lire_source()["src_ventes"][1:]}
    for i, d in con.execute("SELECT id_ligne, date_commande FROM fait_ventes"):
        assert brut[i] == d


def test_vue_sans_perte_de_lignes(con):
    assert un(con, "SELECT COUNT(*) FROM v_ventes") == un(con, "SELECT COUNT(*) FROM fait_ventes") == 9993


def test_effets_taux_et_mix(con):
    """La somme des effets doit expliquer exactement la variation de marge."""
    lire = lambda n: list(csv.DictReader(open(construire_base.PROCESSED / f"{n}.csv", encoding="utf-8")))
    total = sum(float(l["effet_taux"]) + float(l["effet_mix"]) for l in lire("07_effet_mix"))
    m = {l["annee"]: float(l["marge"]) for l in lire("01_annees")}
    assert total == pytest.approx(m["2018"] - m["2017"], abs=1e-9)
