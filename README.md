# 📊 Performance financière : où gagne-t-on et où perd-on de l'argent ?

**Analyse de la rentabilité d'un distributeur sur quatre ans : 2,30 M$ de ventes, 5 009 commandes, 793 clients.**

`SQL` · `Excel` · `Power BI` · `Modèle en étoile` · `Simulation`

## L'essentiel

1. **Les fortes remises détruisent la marge.** Les ventes remisées à plus de 20 % représentent 14 % des lignes et ont coûté **135 364 $**, pour un profit total de 286 409 $.
2. **Trois rayons sur dix-sept perdent de l'argent.** Les tables sont les plus touchées : 17 725 $ de pertes.
3. **Dix États sont déficitaires.** Sans les ventes à forte remise, tous seraient bénéficiaires.
4. **Les ventes accélèrent, mais la marge a reculé** de 13,4 % en 2017 à 12,7 % en 2018.

![Marge selon le taux de remise](reports/figures/02_marge_remise.png)

## Le tableau de bord Power BI

![Tableau de bord Power BI : performance financière](reports/figures/tableau_de_bord.png)

Fichier à télécharger : [`performance_financiere.pbix`](powerbi/performance_financiere.pbix). Les mesures sont expliquées dans [`MESURES_DAX.md`](powerbi/MESURES_DAX.md).

## Recommandation : plafonner les remises à 20 %

| Scénario | Gain de profit sur 4 ans | Variation |
|---|---|---|
| Optimiste : toutes les ventes concernées sont conservées | + 219 151 $ | + 77 % |
| Prudent : toutes les lignes concernées sont perdues | + 135 364 $ | + 47 % |
| Extrême : les clients annulent la commande **entière** | + 111 265 $ | + 39 % |

Le gain reste positif dans les trois cas, car ces commandes sont déficitaires dans leur ensemble. **Ce que les données ne disent pas :** si ces clients cesseraient aussi leurs autres achats. Avant de généraliser, il faut donc tester le plafond dans un ou deux États, par exemple le Texas et l'Ohio.

## Analyse détaillée

### Les rayons
![Profit par rayon](reports/figures/01_profit_rayons.png)

Les machines se vendent mieux que les photocopieurs (189 k$ contre 150 k$), mais rapportent seize fois moins : leur remise moyenne atteint 34 %, contre 14 %.

### Les États déficitaires
![Profit des dix États déficitaires](reports/figures/03_etats_deficitaires.png)

### La tendance
![Ventes et marge sur 12 mois glissants](reports/figures/04_tendance.png)

**Pourquoi la marge a-t-elle baissé en 2018 ?** La décomposition (requête `07_effet_mix`) l'attribue surtout à la chute de rentabilité de trois rayons : classeurs, machines et tables. L'évolution du mix de produits a au contraire joué positivement.

## Méthode

1. **Nettoyage en SQL :** dates converties, 11 codes postaux manquants complétés, une ligne en double retirée.
2. **Modèle en étoile :** une table de faits et quatre dimensions.
3. **Contrôles automatiques :** huit vérifications bloquantes, dont le rapprochement des ventes au cent près.
4. **Treize requêtes métier :** CTE, fonctions de fenêtrage, analyse Pareto, effet taux et effet mix.
5. **Excel :** compte de résultat filtrable et simulateur de remise, entièrement en formules.
6. **Power BI :** tableau de bord interactif et mesures DAX.

```
├── data/raw/          Fichier source
├── data/processed/    Résultat de chaque requête
├── sql/               Schéma, transformation, contrôles, analyses
├── excel/             Classeur d'analyse et simulateur
├── powerbi/           Tableau de bord, données, mesures DAX
├── reports/figures/   Graphiques
├── src/               Scripts d'automatisation
└── tests/             Tests automatiques
```

## Reproduire le projet

```bash
pip install -r requirements.txt
python src/construire_base.py   # crée data/superstore.db et lance les contrôles
python src/graphiques.py
python src/excel.py
pytest
```

Les requêtes peuvent aussi être lues et lancées dans [DB Browser for SQLite](https://sqlitebrowser.org/). Ouvrir une fois le classeur dans Excel après `excel.py` pour calculer les formules.

## Limites

- **Données d'exemple :** Superstore est un distributeur fictif. La démarche est réaliste, les chiffres ne décrivent aucune entreprise.
- **Corrélation :** les remises ne sont pas accordées au hasard. Le lien avec les pertes est comptable, mais la réaction des clients à un plafond reste inconnue.
- **Retours :** 296 commandes sont marquées comme retournées, sans montant remboursé. Elles restent dans les ventes.
- **Coût :** il est déduit de `ventes − profit`, sans détail par nature de charge.

## Source

Sample Superstore, jeu de démonstration de Tableau, récupéré depuis [leonism/sample-superstore](https://github.com/leonism/sample-superstore).
