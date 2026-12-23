# Évaluation d'impact : l'aide Progresa a-t-elle gardé les enfants à l'école ?

Au Mexique, le programme Progresa versait une aide aux familles pauvres dont les enfants allaient à l'école. Ce projet mesure son effet sur de vraies données, puis cherche tout ce qui pourrait fausser le résultat.

*Impact evaluation on real household data (26,376 children, 505 villages): difference-in-differences with cluster-robust inference, placebo group, randomization inference, attrition bounds and a sample-size calculator. The same code runs on your own baseline/endline survey.*

![Évolution de la scolarisation](resultats/evolution.png)

## Le problème

Entre 1997 et 1998, la scolarisation des enfants aidés a **baissé** de 2,3 points. Un simple avant / après conclurait que le programme a échoué.

C'est faux : les enfants ont un an de plus, et beaucoup quittent l'école en grandissant. Dans les villages témoins, la baisse atteint 5,7 points. Le programme a donc évité une partie des départs.

| Méthode | Effet mesuré | Intervalle à 95 % |
|---|---:|---:|
| Avant / après, bénéficiaires seuls | −2,3 points | −3,0 à −1,6 |
| Bénéficiaires et témoins, en 1998 seulement | +3,9 points | +1,9 à +5,9 |
| **Double différence** | **+3,4 points** | **+2,2 à +4,6** |

La double différence compare l'évolution des deux groupes. C'est le résultat retenu.

## Pour qui l'effet est-il le plus fort ?

![Effets par groupe](resultats/effets.png)

Le moment décisif est l'entrée au collège. Parmi les enfants en dernière année de primaire en 1997, 79 % sont encore scolarisés l'année suivante avec le programme, contre 71 % sans : **+8,2 points**. L'effet semble plus fort pour les filles, mais les intervalles se recouvrent trop pour l'affirmer.

## Le résultat résiste-t-il ?

| Question | Vérification | Réponse |
|---|---|---|
| Les deux groupes se ressemblaient-ils avant ? | Neuf caractéristiques comparées | Oui : aucun écart ne dépasse 0,04 écart-type |
| L'effet apparaît-il chez ceux qui n'étaient pas éligibles ? | Même calcul sur les enfants non pauvres | Non : +0,2 point (−2,0 à +2,3) |
| Est-ce un hasard du tirage au sort ? | 10 000 nouveaux tirages des villages | Aucun ne donne un effet aussi grand |
| Et si les enfants perdus de vue changeaient tout ? | Bornes de Lee, 9 à 10 % de pertes | L'effet reste entre +2,5 et +4,5 points |
| Est-ce cohérent avec la recherche publiée ? | Article de T. Paul Schultz, 2004 | Oui : +3,4 points en moyenne sur les huit premières classes, avec une méthode proche |

Les enfants d'un même village se ressemblent. Ignorer ce point réduirait la marge d'erreur d'un tiers et donnerait une fausse impression de précision. Tous les intervalles en tiennent compte.

## Combien de villages faut-il enquêter ?

C'est la première question d'un protocole d'évaluation. Avec la variabilité observée ici, une puissance de 80 % et deux groupes de même taille, il faut au total :

| Effet à détecter | 10 enfants par village | 20 enfants | 40 enfants |
|---|---:|---:|---:|
| 3 points | 405 villages | 238 | 155 |
| 5 points | 146 villages | 86 | 56 |
| 8 points | 57 villages | 34 | 22 |

Ces nombres supposent que tous les enfants sont retrouvés à la seconde enquête. Il faut les augmenter pour couvrir les pertes.

## Utilisation

```bash
pip install -r requirements.txt
python src/analyser.py     # télécharge les données, refait les calculs et les graphiques
python -m pytest           # tests
```

**Avec votre propre enquête**, une ligne par personne et par vague :

```bash
python src/evaluer.py mon_enquete.csv --resultat scolarise --traite projet --apres enquete_finale --grappe village
```

Le programme refuse un fichier incohérent, par exemple un village à la fois bénéficiaire et témoin, et prévient quand il y a trop peu de villages.

## Limites

- Ce sont des données d'exercice, tirées de l'enquête d'origine et déjà nettoyées. Je n'ai pas vérifié ce nettoyage.
- L'effet est mesuré après un an, dans des villages ruraux pauvres du Mexique. Rien ne garantit le même effet ailleurs.
- Ici, les villages ont été tirés au sort. Sans tirage au sort, la double différence suppose que les deux groupes auraient évolué de la même façon. Il faut alors plusieurs enquêtes avant le projet pour rendre cette hypothèse crédible.
- Le résultat est la scolarisation déclarée, pas l'assiduité ni les acquis scolaires.
- Plusieurs groupes sont testés sans correction : les effets par groupe sont à lire comme des pistes.

## Données et référence

- Échantillon Progresa 1997-1998, copie publique utilisée dans plusieurs cours d'économétrie. Il n'est pas redistribué ici : `src/preparer_donnees.py` le télécharge et vérifie que le fichier n'a pas changé.
- Schultz, T. P. (2004), *School subsidies for the poor: evaluating the Mexican Progresa poverty program*, Journal of Development Economics, 74, 199-250.
