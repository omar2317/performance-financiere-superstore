-- Modèle en étoile : une table de faits (une ligne = un produit dans une commande)
-- et quatre dimensions. Dialecte : SQLite 3.25 ou plus récent (fonctions de fenêtrage).
PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_ventes;
DROP TABLE IF EXISTS fait_ventes;
DROP TABLE IF EXISTS dim_produit;
DROP TABLE IF EXISTS dim_client;
DROP TABLE IF EXISTS dim_lieu;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_produit (
    cle_produit     INTEGER PRIMARY KEY,
    id_produit      TEXT NOT NULL,
    nom_produit     TEXT NOT NULL,
    categorie       TEXT NOT NULL,
    sous_categorie  TEXT NOT NULL,
    UNIQUE (id_produit, nom_produit)      -- 32 identifiants portent deux noms dans la source
);
CREATE TABLE dim_client (
    id_client   TEXT PRIMARY KEY,
    nom_client  TEXT NOT NULL,
    segment     TEXT NOT NULL
);
CREATE TABLE dim_lieu (
    cle_lieu     INTEGER PRIMARY KEY,
    ville        TEXT NOT NULL,
    etat         TEXT NOT NULL,
    code_postal  TEXT NOT NULL,
    region       TEXT NOT NULL,
    responsable  TEXT NOT NULL,
    UNIQUE (ville, etat, code_postal)
);
CREATE TABLE dim_date (
    date         TEXT PRIMARY KEY,        -- AAAA-MM-JJ
    annee        INTEGER NOT NULL,
    trimestre    INTEGER NOT NULL,
    mois         INTEGER NOT NULL,
    annee_mois   TEXT NOT NULL
);
CREATE TABLE fait_ventes (
    id_ligne         INTEGER PRIMARY KEY,
    id_commande      TEXT NOT NULL,
    date_commande    TEXT NOT NULL REFERENCES dim_date (date),
    date_expedition  TEXT NOT NULL,
    mode_livraison   TEXT NOT NULL,
    cle_produit      INTEGER NOT NULL REFERENCES dim_produit (cle_produit),
    id_client        TEXT NOT NULL REFERENCES dim_client (id_client),
    cle_lieu         INTEGER NOT NULL REFERENCES dim_lieu (cle_lieu),
    ventes           REAL NOT NULL CHECK (ventes > 0),        -- après remise
    quantite         INTEGER NOT NULL CHECK (quantite > 0),
    remise           REAL NOT NULL CHECK (remise >= 0 AND remise < 1),
    profit           REAL NOT NULL,
    cout             REAL NOT NULL,                            -- ventes - profit
    ventes_catalogue REAL NOT NULL,                            -- ventes / (1 - remise)
    retournee        INTEGER NOT NULL CHECK (retournee IN (0, 1))
);
