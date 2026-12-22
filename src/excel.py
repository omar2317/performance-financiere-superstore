"""Construit le classeur d'analyse Excel et la source Power BI : python src/excel.py"""
import sqlite3
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.table import Table, TableStyleInfo

RACINE = Path(__file__).resolve().parents[1]
ARIAL = "Arial"
ENTETE, SAISIE = PatternFill("solid", fgColor="0F4A96"), PatternFill("solid", fgColor="FFFF00")
USD, PCT = '#,##0 "$";-#,##0 "$";-', "0.0%;-0.0%;-"
F = lambda **k: Font(name=ARIAL, size=k.pop("size", 10), **k)


def titre(ws, t, sous=""):
    ws["A1"], ws["A2"] = t, sous
    ws["A1"].font, ws["A2"].font = F(size=16, bold=True, color="0F4A96"), F(italic=True, color="666666")
    ws.sheet_view.showGridLines = False


def entetes(ws, r, noms, c0=1):
    for j, n in enumerate(noms, c0):
        c = ws.cell(r, j, n)
        c.font, c.fill = F(bold=True, color="FFFFFF"), ENTETE
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def mettre(ws, ref, v, fmt=None, font=None):
    c = ws[ref]
    c.value = v
    if fmt:
        c.number_format = fmt
    c.font = font or F()
    return c


def largeurs(ws, t):
    for j, w in enumerate(t, 1):
        ws.column_dimensions[L(j)].width = w


def graphique(cls, titre_, ws, vals, cats, fmt, couleur="257DE0"):
    g = cls()
    g.title, g.legend, g.height, g.width = titre_, None, 8.5, 17
    g.add_data(vals)
    g.set_categories(cats)
    g.x_axis.delete = g.y_axis.delete = False
    g.y_axis.number_format = fmt
    g.roundedCorners, g.title.overlay = False, False
    s = g.series[0]
    if cls is BarChart:
        s.graphicalProperties.solidFill, g.gapWidth, s.invertIfNegative = couleur, 50, False
        g.x_axis.tickLblPos = "low"
    else:
        s.graphicalProperties.line.solidFill, s.smooth = couleur, False
    return g


def finir(wb, chemin):
    chemin.parent.mkdir(exist_ok=True)
    for ws in wb:
        ws.page_setup.orientation, ws.page_setup.fitToHeight = "landscape", 0
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        for ligne in ws.iter_rows():
            for c in ligne:
                if c.value is not None and c.font.name != ARIAL:
                    c.font = F()
    wb.save(chemin)


def analyse(con):
    d = pd.read_sql("SELECT id_ligne, id_commande, date_commande, annee, region, etat, segment, categorie, "
                    "sous_categorie, nom_produit, quantite, remise, ventes, profit FROM v_ventes ORDER BY id_ligne", con)
    n = len(d) + 1
    wb = Workbook()
    ws = wb.active
    ws.title = "Lisez-moi"
    titre(ws, "Performance financière : où gagne-t-on et où perd-on de l'argent ?")
    for i, (a, b) in enumerate([
        ("Source", "Sample Superstore (Tableau), distributeur américain fictif, 2015 à 2018. Montants en dollars."),
        ("Synthèse", "Indicateurs clés. Choisissez l'année et la région dans les cellules jaunes."),
        ("Rayons", "Compte de résultat par sous-catégorie, avec les mêmes filtres que la Synthèse."),
        ("Remises", "Rentabilité selon le taux de remise."),
        ("Simulateur", "Effet d'un plafond de remise. Les hypothèses sont dans les cellules jaunes."),
        ("Contrôles", "Rapprochement des totaux avec la base SQL."),
        ("Données", "9 993 lignes nettoyées. Les colonnes O à Q sont des formules."),
        ("Nettoyage", "Une ligne strictement identique retirée (commande US-2015-150119, 281,37 $)."),
        ("Définitions", "Ventes : montant après remise. Marge : profit / ventes. Ventes catalogue : montant avant remise."),
        ("Couleurs", "Bleu : valeur saisie. Noir : formule. Fond jaune : cellule à modifier."),
    ], 3):
        ws.cell(i, 1, a).font = F(bold=True)
        ws.cell(i, 2, b).alignment = Alignment(wrap_text=True, vertical="top")
    largeurs(ws, [16, 105])

    # Données
    wd = wb.create_sheet("Données")
    entetes(wd, 1, ["Ligne", "Commande", "Date", "Année", "Région", "État", "Segment", "Catégorie", "Sous-catégorie",
                    "Produit", "Quantité", "Remise", "Ventes", "Profit", "Coût", "Ventes catalogue", "Marge"])
    for i, r in enumerate(d.itertuples(index=False), 2):
        for j, v in enumerate(r, 1):
            wd.cell(i, j, pd.Timestamp(v).to_pydatetime() if j == 3 else v)
        wd.cell(i, 15, f"=M{i}-N{i}")
        wd.cell(i, 16, f"=M{i}/(1-L{i})")
        wd.cell(i, 17, f"=N{i}/M{i}").number_format = PCT
        wd.cell(i, 3).number_format = "dd/mm/yyyy"
        wd.cell(i, 12).number_format = "0%"
        for j in (13, 14, 15, 16):
            wd.cell(i, j).number_format = "#,##0.00"
    t = Table(displayName="tVentes", ref=f"A1:Q{n}")
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    wd.add_table(t)
    wd.freeze_panes = "C2"
    largeurs(wd, [8, 17, 12, 9, 10, 18, 13, 16, 16, 45, 10, 10, 12, 12, 12, 16, 10])
    R = {k: f"'Données'!${c}$2:${c}${n}" for k, c in dict(an="D", reg="E", sc="I", rem="L", v="M", p="N", c="O", cat="P").items()}

    # Synthèse
    wy = wb.create_sheet("Synthèse", 1)
    titre(wy, "Synthèse", "Choisissez l'année et la région dans les cellules jaunes (« Toutes » pour l'ensemble).")
    mettre(wy, "A4", "Année", font=F(bold=True))
    mettre(wy, "A5", "Région", font=F(bold=True))
    for ref, liste in (("B4", '"Toutes,2015,2016,2017,2018"'), ("B5", '"Toutes,Central,East,South,West"')):
        mettre(wy, ref, "Toutes", font=F(bold=True, color="0000FF")).fill = SAISIE
        dv = DataValidation(type="list", formula1=liste, allow_blank=False)
        wy.add_data_validation(dv)
        dv.add(ref)
    # Critères : "Toutes" devient ">0" pour l'année et "*" pour la région
    mettre(wy, "D4", "Critère année")
    mettre(wy, "E4", '=IF(B4="Toutes",">0",B4)')
    mettre(wy, "D5", "Critère région")
    mettre(wy, "E5", '=IF(B5="Toutes","*",B5)')
    fil = f"{R['an']},'Synthèse'!$E$4,{R['reg']},'Synthèse'!$E$5"
    entetes(wy, 7, ["Indicateur", "Valeur"])
    kpi = [("Ventes", f"=SUMIFS({R['v']},{fil})", USD), ("Profit", f"=SUMIFS({R['p']},{fil})", USD),
           ("Marge", "=IF(B8=0,0,B9/B8)", PCT), ("Lignes de commande", f"=COUNTIFS({fil})", "#,##0"),
           ("Remise moyenne pondérée", f"=IF(B8=0,0,1-B8/SUMIFS({R['cat']},{fil}))", PCT),
           ("Lignes vendues à perte", f'=COUNTIFS({fil},{R["p"]},"<0")', "#,##0"),
           ("Pertes sur ces lignes", f'=SUMIFS({R["p"]},{fil},{R["p"]},"<0")', USD)]
    for i, (a, f, fm) in enumerate(kpi, 8):
        mettre(wy, f"A{i}", a)
        mettre(wy, f"B{i}", f, fm, F(bold=True))
    entetes(wy, 17, ["Année", "Ventes", "Profit", "Marge", "Croissance ventes", "Croissance profit"])
    for i, a in enumerate((2015, 2016, 2017, 2018), 18):
        mettre(wy, f"A{i}", a, "0")
        crit = f"{R['an']},$A{i},{R['reg']},$E$5"
        mettre(wy, f"B{i}", f"=SUMIFS({R['v']},{crit})", USD)
        mettre(wy, f"C{i}", f"=SUMIFS({R['p']},{crit})", USD)
        mettre(wy, f"D{i}", f"=IF(B{i}=0,0,C{i}/B{i})", PCT)
        if i > 18:
            mettre(wy, f"E{i}", f"=IF(B{i-1}=0,0,B{i}/B{i-1}-1)", PCT)
            mettre(wy, f"F{i}", f"=IF(C{i-1}=0,0,C{i}/C{i-1}-1)", PCT)
    wy["A16"] = "Évolution annuelle (suit le filtre Région, pas le filtre Année)"
    wy["A16"].font = F(bold=True)
    wy.row_dimensions[17].height = 28
    wy.add_chart(graphique(BarChart, "Profit par année", wy, Reference(wy, min_col=3, min_row=18, max_row=21),
                           Reference(wy, min_col=1, min_row=18, max_row=21), '#,##0 "$"'), "H4")
    largeurs(wy, [30, 16, 16, 15, 14, 14, 3])

    # Rayons
    wr = wb.create_sheet("Rayons", 2)
    titre(wr, "Compte de résultat par rayon", "Suit les filtres Année et Région de la feuille Synthèse.")
    entetes(wr, 4, ["Catégorie", "Sous-catégorie", "Ventes catalogue", "Remises", "Ventes", "Coût", "Profit", "Marge", "Part du profit"])
    sc = pd.read_sql("SELECT categorie, sous_categorie FROM v_ventes GROUP BY 1, 2 ORDER BY 1, SUM(profit) DESC", con)
    for i, r in enumerate(sc.itertuples(index=False), 5):
        mettre(wr, f"A{i}", r.categorie)
        mettre(wr, f"B{i}", r.sous_categorie)
        for col, k in (("C", "cat"), ("E", "v"), ("F", "c")):
            mettre(wr, f"{col}{i}", f"=SUMIFS({R[k]},{R['sc']},$B{i},{fil})", USD)
        mettre(wr, f"D{i}", f"=C{i}-E{i}", USD)
        mettre(wr, f"G{i}", f"=E{i}-F{i}", USD)
        mettre(wr, f"H{i}", f"=IF(E{i}=0,0,G{i}/E{i})", PCT)
        mettre(wr, f"I{i}", f"=IF($G$22=0,0,G{i}/$G$22)", PCT)
    mettre(wr, "A22", "Total", font=F(bold=True))
    for c in "CDEFG":
        mettre(wr, f"{c}22", f"=SUM({c}5:{c}21)", USD, F(bold=True))
    mettre(wr, "H22", "=IF(E22=0,0,G22/E22)", PCT, F(bold=True))
    mettre(wr, "I22", "=SUM(I5:I21)", PCT, F(bold=True))
    for j in range(1, 10):
        wr.cell(22, j).border = Border(top=Side(style="thin"))
    wr.conditional_formatting.add("G5:H21", CellIsRule(operator="lessThan", formula=["0"], font=Font(color="C00000", bold=True)))
    wr.freeze_panes = "C5"
    largeurs(wr, [18, 18, 17, 14, 14, 14, 14, 10, 14])
    wr.add_chart(graphique(BarChart, "Profit par sous-catégorie", wr, Reference(wr, min_col=7, min_row=5, max_row=21),
                           Reference(wr, min_col=2, min_row=5, max_row=21), '#,##0 "$"'), "A25")
    wr._charts[0].width, wr._charts[0].height = 27, 10

    # Remises
    wm = wb.create_sheet("Remises", 3)
    titre(wm, "Rentabilité selon la remise", "Suit les filtres Année et Région de la feuille Synthèse.")
    entetes(wm, 4, ["Taux de remise", "Lignes", "Ventes", "Profit", "Marge"])
    taux = sorted(d["remise"].unique())
    for i, x in enumerate(taux, 5):
        mettre(wm, f"A{i}", float(x), "0%")
        mettre(wm, f"B{i}", f"=COUNTIFS({R['rem']},$A{i},{fil})", "#,##0")
        mettre(wm, f"C{i}", f"=SUMIFS({R['v']},{R['rem']},$A{i},{fil})", USD)
        mettre(wm, f"D{i}", f"=SUMIFS({R['p']},{R['rem']},$A{i},{fil})", USD)
        mettre(wm, f"E{i}", f"=IF(C{i}=0,0,D{i}/C{i})", PCT)
    fin = 4 + len(taux)
    mettre(wm, f"A{fin+1}", "Total", font=F(bold=True))
    for c, fm in zip("BCD", ("#,##0", USD, USD)):
        mettre(wm, f"{c}{fin+1}", f"=SUM({c}5:{c}{fin})", fm, F(bold=True))
    mettre(wm, f"E{fin+1}", f"=IF(C{fin+1}=0,0,D{fin+1}/C{fin+1})", PCT, F(bold=True))
    wm.conditional_formatting.add(f"D5:E{fin}", CellIsRule(operator="lessThan", formula=["0"], font=Font(color="C00000", bold=True)))
    wm.add_chart(graphique(BarChart, "Marge selon le taux de remise", wm, Reference(wm, min_col=5, min_row=5, max_row=fin),
                           Reference(wm, min_col=1, min_row=5, max_row=fin), "0%"), "G4")
    largeurs(wm, [17, 11, 15, 15, 11, 3])

    # Simulateur
    wx = wb.create_sheet("Simulateur", 4)
    titre(wx, "Simulateur : plafonner les remises", "Modifiez les deux cellules jaunes. Période complète, toutes régions.")
    mettre(wx, "A4", "Remise maximale autorisée", font=F(bold=True))
    mettre(wx, "B4", 0.2, "0%", F(bold=True, color="0000FF")).fill = SAISIE
    mettre(wx, "A5", "Part des ventes concernées conservées", font=F(bold=True))
    mettre(wx, "B5", 0.7, "0%", F(bold=True, color="0000FF")).fill = SAISIE
    wx["C5"] = "Hypothèse à discuter avec les commerciaux : la source ne permet pas de la mesurer."
    for ref, a, b in (("B4", 0, 0.8), ("B5", 0, 1)):
        dv = DataValidation(type="decimal", operator="between", formula1=str(a), formula2=str(b), showErrorMessage=True)
        wx.add_data_validation(dv)
        dv.add(ref)
    entetes(wx, 7, ["Calcul", "Valeur", "Lecture"])
    cr = f'{R["rem"]},">"&$B$4'
    lignes = [("Lignes au-dessus du plafond", f"=COUNTIFS({cr})", "#,##0", "Lignes dont la remise baisserait"),
              ("Ventes actuelles de ces lignes", f"=SUMIFS({R['v']},{cr})", USD, ""),
              ("Profit actuel de ces lignes", f"=SUMIFS({R['p']},{cr})", USD, ""),
              ("Ventes catalogue de ces lignes", f"=SUMIFS({R['cat']},{cr})", USD, "Montant avant remise"),
              ("Coût de ces lignes", f"=SUMIFS({R['c']},{cr})", USD, ""),
              ("Profit simulé de ces lignes", "=$B$5*(B11*(1-$B$4)-B12)", USD, "Part conservée × (ventes au prix plafonné − coût)"),
              ("Gain de profit", "=B13-B10", USD, "Profit simulé − profit actuel"),
              ("Profit total actuel", f"=SUM({R['p']})", USD, ""),
              ("Profit total simulé", "=B15+B14", USD, ""),
              ("Variation du profit total", "=B14/B15", PCT, "")]
    for i, (a, f, fm, l) in enumerate(lignes, 8):
        mettre(wx, f"A{i}", a)
        mettre(wx, f"B{i}", f, fm, F(bold=i in (14, 17)))
        mettre(wx, f"C{i}", l or None)
    mettre(wx, "A20", "Gain de profit selon le plafond et la part de ventes conservées", font=F(bold=True))
    entetes(wx, 21, ["Plafond", *["" for _ in range(5)]])
    for j, part in enumerate((0, .25, .5, .75, 1), 2):
        c = wx.cell(21, j, part)
        c.number_format = "0%"
    for i, pl in enumerate((0.2, 0.3, 0.4), 22):
        mettre(wx, f"A{i}", pl, "0%", F(color="0000FF"))
        cr = f'{R["rem"]},">"&$A{i}'
        for j in range(2, 7):
            c = L(j)
            mettre(wx, f"{c}{i}", f"={c}$21*(SUMIFS({R['cat']},{cr})*(1-$A{i})-SUMIFS({R['c']},{cr}))-SUMIFS({R['p']},{cr})", USD)
    wx["A26"] = "Limite : le calcul suppose que les autres achats du client ne changent pas."
    wx["A26"].font = F(italic=True, color="666666")
    largeurs(wx, [40, 16, 16, 16, 16, 16])

    # Contrôles
    wq = wb.create_sheet("Contrôles", 5)
    titre(wq, "Contrôles", "Valeurs attendues : calcul direct dans la base SQL.")
    entetes(wq, 4, ["Contrôle", "Classeur", "Attendu", "Statut"])
    for i, (a, f, v) in enumerate([("Lignes", f"=COUNT({R['v']})", len(d)), ("Ventes", f"=SUM({R['v']})", round(d["ventes"].sum(), 2)),
                                   ("Profit", f"=SUM({R['p']})", round(d["profit"].sum(), 2)),
                                   ("Ventes + remises − ventes catalogue (Rayons)", "=Rayons!E22+Rayons!D22-Rayons!C22", 0),
                                   ("Profit Rayons − profit Synthèse", "=Rayons!G22-'Synthèse'!B9", 0),
                                   ("Profit Remises − profit Synthèse", f"=Remises!D{fin+1}-'Synthèse'!B9", 0)], 5):
        mettre(wq, f"A{i}", a)
        mettre(wq, f"B{i}", f, "#,##0.00")
        mettre(wq, f"C{i}", v, "#,##0.00", F(color="0000FF"))
        mettre(wq, f"D{i}", f'=IF(ABS(B{i}-C{i})<0.01,"OK","À vérifier")', font=F(bold=True))
    largeurs(wq, [48, 18, 18, 14])
    finir(wb, RACINE / "excel" / "analyse_performance.xlsx")


def source_powerbi(con):
    wb = Workbook()
    wb.remove(wb.active)
    for nom in ("fait_ventes", "dim_produit", "dim_client", "dim_lieu", "dim_date"):
        d = pd.read_sql(f"SELECT * FROM {nom}", con)
        dates = [c for c in d if c.startswith("date")]
        for c in dates:
            d[c] = pd.to_datetime(d[c])
        ws = wb.create_sheet(nom)
        ws.append(list(d.columns))
        for r in d.itertuples(index=False):
            ws.append([v.to_pydatetime() if isinstance(v, pd.Timestamp) else v for v in r])
        for c in dates:
            for cel in ws[L(d.columns.get_loc(c) + 1)][1:]:
                cel.number_format = "dd/mm/yyyy"
        t = Table(displayName=nom, ref=f"A1:{L(d.shape[1])}{len(d) + 1}")
        t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
        ws.add_table(t)
        largeurs(ws, [18] * d.shape[1])
    finir(wb, RACINE / "powerbi" / "donnees_powerbi.xlsx")


if __name__ == "__main__":
    con = sqlite3.connect(RACINE / "data" / "superstore.db")
    analyse(con)
    source_powerbi(con)
