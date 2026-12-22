-- Des tables brutes (src_*) vers le modèle en étoile.

-- Nettoyage : dates M/J/AAAA -> AAAA-MM-JJ, code postal manquant, doublon strict.
DROP TABLE IF EXISTS tmp_ventes;
CREATE TEMP TABLE tmp_ventes AS
WITH decoupe AS (
    SELECT *,
        substr("Order Date", 1, instr("Order Date", '/') - 1) AS c_m,
        substr("Order Date", instr("Order Date", '/') + 1)    AS c_r,
        substr("Ship Date", 1, instr("Ship Date", '/') - 1)   AS e_m,
        substr("Ship Date", instr("Ship Date", '/') + 1)      AS e_r
    FROM src_ventes
),
typee AS (
    SELECT
        CAST("Row ID" AS INTEGER) AS id_ligne, "Order ID" AS id_commande,
        printf('%s-%02d-%02d', substr(c_r, instr(c_r, '/') + 1), c_m, substr(c_r, 1, instr(c_r, '/') - 1)) AS date_commande,
        printf('%s-%02d-%02d', substr(e_r, instr(e_r, '/') + 1), e_m, substr(e_r, 1, instr(e_r, '/') - 1)) AS date_expedition,
        "Ship Mode" AS mode_livraison, "Customer ID" AS id_client, "Customer Name" AS nom_client,
        "Segment" AS segment, "City" AS ville, "State" AS etat, "Region" AS region,
        -- 11 lignes sans code postal, toutes à Burlington (Vermont) : 05401
        COALESCE(printf('%05d', NULLIF("Postal Code", '')), '05401') AS code_postal,
        "Product ID" AS id_produit, "Product Name" AS nom_produit, "Category" AS categorie,
        "Sub-Category" AS sous_categorie,
        CAST("Sales" AS REAL) AS ventes, CAST("Quantity" AS INTEGER) AS quantite,
        CAST("Discount" AS REAL) AS remise, CAST("Profit" AS REAL) AS profit
    FROM decoupe
),
numerotee AS (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY id_commande, id_produit, nom_produit, date_expedition, ventes, quantite, remise, profit
        ORDER BY id_ligne) AS occurrence
    FROM typee
)
SELECT * FROM numerotee WHERE occurrence = 1;

INSERT INTO dim_produit (id_produit, nom_produit, categorie, sous_categorie)
SELECT DISTINCT id_produit, nom_produit, categorie, sous_categorie FROM tmp_ventes ORDER BY 1, 2;

INSERT INTO dim_client SELECT DISTINCT id_client, nom_client, segment FROM tmp_ventes ORDER BY 1;

INSERT INTO dim_lieu (ville, etat, code_postal, region, responsable)
SELECT DISTINCT v.ville, v.etat, v.code_postal, v.region, r."Person"
FROM tmp_ventes v JOIN src_responsables r ON r."Region" = v.region
ORDER BY 2, 1, 3;

INSERT INTO dim_date
WITH RECURSIVE jours(j) AS (
    SELECT '2015-01-01' UNION ALL SELECT date(j, '+1 day') FROM jours WHERE j < '2018-12-31'
)
SELECT j, CAST(strftime('%Y', j) AS INTEGER), (CAST(strftime('%m', j) AS INTEGER) + 2) / 3,
       CAST(strftime('%m', j) AS INTEGER), strftime('%Y-%m', j)
FROM jours;

INSERT INTO fait_ventes
SELECT v.id_ligne, v.id_commande, v.date_commande, v.date_expedition, v.mode_livraison,
       p.cle_produit, v.id_client, l.cle_lieu, v.ventes, v.quantite, v.remise, v.profit,
       v.ventes - v.profit, v.ventes / (1 - v.remise),
       EXISTS (SELECT 1 FROM src_retours r WHERE r."Order ID" = v.id_commande)
FROM tmp_ventes v
JOIN dim_produit p ON p.id_produit = v.id_produit AND p.nom_produit = v.nom_produit
JOIN dim_lieu l ON l.ville = v.ville AND l.etat = v.etat AND l.code_postal = v.code_postal;

CREATE INDEX ix_ventes_date ON fait_ventes (date_commande);
CREATE INDEX ix_ventes_commande ON fait_ventes (id_commande);

-- Vue à plat, pour simplifier les analyses
CREATE VIEW v_ventes AS
SELECT f.*, d.annee, d.trimestre, d.mois, d.annee_mois, p.categorie, p.sous_categorie, p.nom_produit,
       c.nom_client, c.segment, l.ville, l.etat, l.region, l.responsable
FROM fait_ventes f
JOIN dim_date d ON d.date = f.date_commande
JOIN dim_produit p USING (cle_produit)
JOIN dim_client c USING (id_client)
JOIN dim_lieu l USING (cle_lieu);
