-- Chaque contrôle renvoie une valeur et la valeur attendue. Le script s'arrête si l'un échoue.
SELECT 'Lignes sources' AS controle, (SELECT COUNT(*) FROM src_ventes) AS valeur, 9994 AS attendu
UNION ALL SELECT 'Lignes après retrait du doublon', (SELECT COUNT(*) FROM fait_ventes), 9993
UNION ALL SELECT 'Commandes', (SELECT COUNT(DISTINCT id_commande) FROM fait_ventes), 5009
UNION ALL SELECT 'Clients', (SELECT COUNT(*) FROM dim_client), 793
UNION ALL SELECT 'Commandes retournées', (SELECT COUNT(DISTINCT id_commande) FROM fait_ventes WHERE retournee = 1), 296
UNION ALL SELECT 'Expéditions avant la commande', (SELECT COUNT(*) FROM fait_ventes WHERE date_expedition < date_commande), 0
UNION ALL SELECT 'Commandes avec plusieurs clients',
    (SELECT COUNT(*) FROM (SELECT 1 FROM fait_ventes GROUP BY id_commande HAVING COUNT(DISTINCT id_client) > 1)), 0
-- Ventes sources moins la ligne en double (281,372) = ventes du modèle
UNION ALL SELECT 'Écart de ventes source / modèle, en cents',
    (SELECT ABS(ROUND(100 * ((SELECT SUM(CAST("Sales" AS REAL)) FROM src_ventes) - 281.372 - SUM(ventes)))) FROM fait_ventes), 0;
