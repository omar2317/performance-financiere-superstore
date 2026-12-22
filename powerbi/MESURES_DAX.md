# Mesures DAX

**Modélisation > Nouvelle mesure**, une à la fois. Si Power BI refuse les virgules, remplacer `,` par `;` (séparateurs régionaux).

```DAX
Total ventes = SUM ( fait_ventes[ventes] )
```
```DAX
Total profit = SUM ( fait_ventes[profit] )
```
```DAX
Marge = DIVIDE ( [Total profit], [Total ventes] )
```
```DAX
Ventes catalogue = SUM ( fait_ventes[ventes_catalogue] )
```
```DAX
Remise moyenne = 1 - DIVIDE ( [Total ventes], [Ventes catalogue] )
```
```DAX
Commandes = DISTINCTCOUNT ( fait_ventes[id_commande] )
```
```DAX
Panier moyen = DIVIDE ( [Total ventes], [Commandes] )
```
```DAX
Ventes N-1 = CALCULATE ( [Total ventes], SAMEPERIODLASTYEAR ( dim_date[date] ) )
```
```DAX
Croissance ventes = DIVIDE ( [Total ventes] - [Ventes N-1], [Ventes N-1] )
```
```DAX
Ventes 12 mois glissants =
CALCULATE ( [Total ventes], DATESINPERIOD ( dim_date[date], MAX ( dim_date[date] ), -12, MONTH ) )
```
```DAX
Profit remises fortes = CALCULATE ( [Total profit], fait_ventes[remise] > 0.2 )
```
```DAX
Taux de retour =
DIVIDE ( CALCULATE ( [Commandes], fait_ventes[retournee] = 1 ), [Commandes] )
```

## Simulateur de plafond

Créer d'abord deux paramètres : **Modélisation > Nouveau paramètre > Plage numérique**.
- `Plafond` : de 0 à 0,8, pas de 0,05, défaut 0,2
- `Part conservée` : de 0 à 1, pas de 0,1, défaut 0,7

```DAX
Gain simulé =
VAR plafond_choisi = SELECTEDVALUE ( Plafond[Plafond], 0.2 )
VAR part = SELECTEDVALUE ( 'Part conservée'[Part conservée], 0.7 )
VAR lignes = FILTER ( fait_ventes, fait_ventes[remise] > plafond_choisi )
RETURN
    SUMX (
        lignes,
        part * ( fait_ventes[ventes_catalogue] * ( 1 - plafond_choisi ) - fait_ventes[cout] ) - fait_ventes[profit]
    )
```

Format : dollars sans décimale pour les montants, pourcentage à une décimale pour les taux.
