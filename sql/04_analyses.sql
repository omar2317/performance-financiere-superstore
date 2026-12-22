-- Treize questions métier. Chaque bloc « -- @nom » est exporté dans data/processed/nom.csv.

-- @01_annees : Le chiffre d'affaires et la marge progressent-ils ?
WITH a AS (
    SELECT annee, SUM(ventes) AS ventes, SUM(profit) AS profit, COUNT(DISTINCT id_commande) AS commandes
    FROM v_ventes GROUP BY annee
)
SELECT annee, ROUND(ventes, 2) AS ventes, ROUND(profit, 2) AS profit, profit / ventes AS marge,
       commandes, ventes / commandes AS panier_moyen,
       ventes / LAG(ventes) OVER (ORDER BY annee) - 1 AS croissance_ventes,
       profit / LAG(profit) OVER (ORDER BY annee) - 1 AS croissance_profit
FROM a ORDER BY annee;

-- @02_mois : Quelle est la tendance de fond, au-delà de la saisonnalité ?
WITH m AS (SELECT annee_mois, SUM(ventes) AS ventes, SUM(profit) AS profit FROM v_ventes GROUP BY annee_mois)
SELECT annee_mois, ROUND(ventes, 2) AS ventes, ROUND(profit, 2) AS profit,
       CASE WHEN COUNT(*) OVER w = 12 THEN ROUND(SUM(ventes) OVER w, 2) END AS ventes_12_mois,
       CASE WHEN COUNT(*) OVER w = 12 THEN SUM(profit) OVER w / SUM(ventes) OVER w END AS marge_12_mois
FROM m WINDOW w AS (ORDER BY annee_mois ROWS 11 PRECEDING) ORDER BY annee_mois;

-- @03_sous_categories : Quels rayons gagnent ou perdent de l'argent ?
SELECT categorie, sous_categorie, ROUND(SUM(ventes), 2) AS ventes, ROUND(SUM(profit), 2) AS profit,
       SUM(profit) / SUM(ventes) AS marge, 1 - SUM(ventes) / SUM(ventes_catalogue) AS remise_moyenne,
       RANK() OVER (ORDER BY SUM(profit) DESC) AS rang_profit
FROM v_ventes GROUP BY categorie, sous_categorie ORDER BY profit DESC;

-- @04_remises : À partir de quelle remise perd-on de l'argent ?
SELECT CASE WHEN remise = 0 THEN '0 %' WHEN remise <= 0.2 THEN '1 à 20 %'
            WHEN remise <= 0.4 THEN '21 à 40 %' ELSE 'plus de 40 %' END AS tranche_remise,
       COUNT(*) AS lignes, ROUND(SUM(ventes), 2) AS ventes, ROUND(SUM(profit), 2) AS profit,
       SUM(profit) / SUM(ventes) AS marge, AVG(profit < 0) AS part_lignes_perte
FROM v_ventes GROUP BY tranche_remise ORDER BY MIN(remise);

-- @05_taux_remise : Même question, pour chaque taux pratiqué
SELECT remise, COUNT(*) AS lignes, ROUND(SUM(ventes), 2) AS ventes, ROUND(SUM(profit), 2) AS profit,
       SUM(profit) / SUM(ventes) AS marge
FROM v_ventes GROUP BY remise ORDER BY remise;

-- @06_etats : Où perd-on de l'argent, et la remise l'explique-t-elle ?
SELECT etat, region, responsable, ROUND(SUM(ventes), 2) AS ventes, ROUND(SUM(profit), 2) AS profit,
       SUM(profit) / SUM(ventes) AS marge, 1 - SUM(ventes) / SUM(ventes_catalogue) AS remise_moyenne,
       ROUND(SUM(CASE WHEN remise > 0.2 THEN profit ELSE 0 END), 2) AS profit_remises_fortes
FROM v_ventes GROUP BY etat, region, responsable ORDER BY profit;

-- @07_effet_mix : La marge a baissé en 2018. Effet des taux ou effet du mix de produits ?
WITH s AS (
    SELECT sous_categorie,
           SUM(CASE WHEN annee = 2017 THEN ventes ELSE 0 END) AS v0, SUM(CASE WHEN annee = 2017 THEN profit ELSE 0 END) AS p0,
           SUM(CASE WHEN annee = 2018 THEN ventes ELSE 0 END) AS v1, SUM(CASE WHEN annee = 2018 THEN profit ELSE 0 END) AS p1
    FROM v_ventes WHERE annee IN (2017, 2018) GROUP BY sous_categorie
),
t AS (SELECT *, SUM(v0) OVER () AS tv0, SUM(v1) OVER () AS tv1, SUM(p0) OVER () / SUM(v0) OVER () AS m0 FROM s)
SELECT sous_categorie, p0 / v0 AS marge_2017, p1 / v1 AS marge_2018, v0 / tv0 AS poids_2017, v1 / tv1 AS poids_2018,
       v1 / tv1 * (p1 / v1 - p0 / v0) AS effet_taux, (v1 / tv1 - v0 / tv0) * (p0 / v0 - m0) AS effet_mix
FROM t ORDER BY effet_taux + effet_mix;

-- @08_produits_deficitaires : Quels sont les 15 produits qui coûtent le plus ?
SELECT nom_produit, sous_categorie, COUNT(*) AS lignes, ROUND(SUM(ventes), 2) AS ventes, ROUND(SUM(profit), 2) AS profit,
       1 - SUM(ventes) / SUM(ventes_catalogue) AS remise_moyenne
FROM v_ventes GROUP BY cle_produit, nom_produit, sous_categorie ORDER BY profit LIMIT 15;

-- @09_pareto_clients : Le profit dépend-il de quelques clients ?
WITH c AS (SELECT id_client, SUM(ventes) AS ventes, SUM(profit) AS profit FROM v_ventes GROUP BY id_client),
     d AS (SELECT *, NTILE(10) OVER (ORDER BY ventes DESC) AS decile FROM c)
SELECT decile, COUNT(*) AS clients, ROUND(SUM(ventes), 2) AS ventes, ROUND(SUM(profit), 2) AS profit,
       SUM(ventes) / SUM(SUM(ventes)) OVER () AS part_ventes,
       SUM(SUM(ventes)) OVER (ORDER BY decile) / SUM(SUM(ventes)) OVER () AS part_cumulee,
       AVG(profit < 0) AS part_clients_perte
FROM d GROUP BY decile ORDER BY decile;

-- @10_segments : Quel segment de clientèle est le plus rentable ?
SELECT segment, COUNT(DISTINCT id_client) AS clients, ROUND(SUM(ventes), 2) AS ventes, ROUND(SUM(profit), 2) AS profit,
       SUM(profit) / SUM(ventes) AS marge, SUM(ventes) / COUNT(DISTINCT id_client) AS ventes_par_client
FROM v_ventes GROUP BY segment ORDER BY ventes DESC;

-- @11_retours : Quel est le poids des commandes retournées ?
SELECT region, COUNT(DISTINCT id_commande) AS commandes,
       COUNT(DISTINCT CASE WHEN retournee = 1 THEN id_commande END) AS commandes_retournees,
       1.0 * COUNT(DISTINCT CASE WHEN retournee = 1 THEN id_commande END) / COUNT(DISTINCT id_commande) AS taux_retour,
       ROUND(SUM(retournee * ventes), 2) AS ventes_retournees, ROUND(SUM(retournee * profit), 2) AS profit_retourne
FROM v_ventes GROUP BY region ORDER BY taux_retour DESC;

-- @12_plafond_remise : Que rapporterait un plafond de remise ?
-- Cas optimiste : volumes et coûts inchangés. Cas prudent : TOUTES les lignes concernées sont perdues.
WITH plafonds(plafond) AS (VALUES (0.2), (0.3), (0.4))
SELECT plafond, SUM(remise > plafond) AS lignes_concernees,
       ROUND(SUM(CASE WHEN remise > plafond THEN profit ELSE 0 END), 2) AS profit_actuel_lignes,
       ROUND(SUM(CASE WHEN remise > plafond THEN ventes_catalogue * (1 - plafond) - cout ELSE 0 END), 2) AS profit_plafonne_lignes,
       ROUND(SUM(CASE WHEN remise > plafond THEN ventes_catalogue * (1 - plafond) - ventes ELSE 0 END), 2) AS gain_volume_constant,
       ROUND(-SUM(CASE WHEN remise > plafond THEN profit ELSE 0 END), 2) AS gain_si_ventes_perdues
FROM plafonds CROSS JOIN v_ventes GROUP BY plafond ORDER BY plafond;

-- @13_cas_extreme : Et si les clients annulaient la commande ENTIÈRE dès qu'une ligne dépasse 20 % de remise ?
WITH c AS (
    SELECT id_commande, SUM(ventes) AS ventes, SUM(profit) AS profit, MAX(remise) > 0.2 AS concernee
    FROM v_ventes GROUP BY id_commande
)
SELECT concernee, COUNT(*) AS commandes, ROUND(SUM(ventes), 2) AS ventes, ROUND(SUM(profit), 2) AS profit
FROM c GROUP BY concernee;
