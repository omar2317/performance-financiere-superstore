"""Graphiques du rapport : python src/graphiques.py"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
FIG = RACINE / "reports" / "figures"
ENCRE, GRIS, GRILLE, BLEU, ROUGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#ec4647"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": ENCRE, "axes.labelcolor": GRIS,
                     "xtick.color": GRIS, "ytick.color": ENCRE, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.edgecolor": GRILLE, "savefig.dpi": 160, "axes.titleweight": "bold",
                     "axes.titlesize": 13, "axes.titlelocation": "left"})
RAYONS = {"Copiers": "Photocopieurs", "Phones": "Téléphones", "Accessories": "Accessoires", "Paper": "Papier",
          "Binders": "Classeurs", "Chairs": "Chaises", "Storage": "Rangement", "Appliances": "Appareils",
          "Furnishings": "Décoration", "Envelopes": "Enveloppes", "Art": "Fournitures d'art", "Labels": "Étiquettes",
          "Machines": "Machines", "Fasteners": "Attaches", "Supplies": "Petites fournitures",
          "Bookcases": "Bibliothèques", "Tables": "Tables"}


def lire(nom):
    return pd.read_csv(RACINE / "data" / "processed" / f"{nom}.csv")


def k(v):
    return f"{v / 1000:,.1f} k$".replace(",", " ").replace(".", ",").replace("-", "−")


def cadre(ax, titre, sous):
    ax.set_title(titre, pad=24)
    ax.text(0, 1.03, sous, transform=ax.transAxes, color=GRIS)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)


def enregistrer(fig, nom):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{nom}.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def barres_divergentes(noms, valeurs, titre, sous, nom, taille):
    fig, ax = plt.subplots(figsize=taille)
    ax.barh(noms, valeurs, height=.65, color=[BLEU if v >= 0 else ROUGE for v in valeurs])
    ecart = max(abs(valeurs)) * .015
    for i, v in enumerate(valeurs):
        ax.text(v + (ecart if v >= 0 else -ecart), i, k(v), va="center", ha="left" if v >= 0 else "right", fontsize=9)
    ax.axvline(0, color=GRIS, lw=.8)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.margins(x=.16)
    cadre(ax, titre, sous)
    enregistrer(fig, nom)


def main():
    d = lire("03_sous_categories").iloc[::-1]
    barres_divergentes(d["sous_categorie"].map(RAYONS), d["profit"], "Trois rayons sur dix-sept perdent de l'argent",
                       "Profit cumulé 2015-2018 par sous-catégorie", "01_profit_rayons", (8.5, 6.2))

    d = lire("05_taux_remise")
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    x = [f"{100 * r:.0f} %" for r in d["remise"]]
    ax.bar(x, 100 * d["marge"], width=.62, color=[BLEU if m >= 0 else ROUGE for m in d["marge"]])
    for i, m in enumerate(d["marge"]):
        ax.text(i, 100 * m + (3 if m >= 0 else -3), f"{100 * m:.0f} %".replace("-", "−"), ha="center",
                va="bottom" if m >= 0 else "top", fontsize=9)
    ax.axhline(0, color=GRIS, lw=.8)
    ax.set_yticks([])
    ax.set_ylim(-200, 50)
    ax.spines["bottom"].set_visible(False)
    ax.set_xlabel("Taux de remise accordé")
    cadre(ax, "Au-delà de 20 % de remise, chaque niveau est déficitaire", "Marge (profit / ventes) selon le taux de remise")
    enregistrer(fig, "02_marge_remise")

    d = lire("06_etats").head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    hors = d["profit"] - d["profit_remises_fortes"]
    y = range(len(d))
    ax.barh(y, d["profit_remises_fortes"], height=.6, color=ROUGE, label="Ventes remisées à plus de 20 %")
    ax.barh(y, hors, height=.6, color=BLEU, label="Autres ventes")
    for i, (a, b) in enumerate(zip(d["profit_remises_fortes"], hors)):
        ax.text(a - 300, i, k(a), ha="right", va="center", fontsize=9)
        ax.text(b + 300, i, k(b), ha="left", va="center", fontsize=9)
    ax.axvline(0, color=GRIS, lw=.8)
    ax.set_yticks(y, d["etat"])
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.margins(x=.14)
    ax.legend(frameon=False, loc="lower left", fontsize=9)
    cadre(ax, "Dans les dix États déficitaires, la perte vient des fortes remises", "Profit cumulé 2015-2018")
    enregistrer(fig, "03_etats_deficitaires")

    d = lire("02_mois")
    d["m"] = pd.to_datetime(d["annee_mois"])
    fig, axes = plt.subplots(2, 1, figsize=(8.5, 5.8), sharex=True, gridspec_kw={"hspace": .5})
    s = d.dropna()
    axes[0].plot(s["m"], s["ventes_12_mois"] / 1000, color=BLEU, lw=2)
    axes[0].set_ylim(0, 800)
    axes[1].plot(s["m"], 100 * s["marge_12_mois"], color=BLEU, lw=2)
    axes[1].set_ylim(8, 16)
    for a in axes:
        a.grid(axis="y", color=GRILLE, lw=.8)
    cadre(axes[0], "Les ventes accélèrent, mais la marge a reculé fin 2018", "Ventes sur 12 mois glissants (k$)")
    axes[1].text(0, 1.05, "Marge sur 12 mois glissants (%)", transform=axes[1].transAxes, color=GRIS)
    axes[1].tick_params(length=0)
    enregistrer(fig, "04_tendance")


if __name__ == "__main__":
    main()
