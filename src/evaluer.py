"""Évalue l'effet d'un projet à partir de votre propre enquête avant / après (fichier CSV, une ligne par personne et par vague)."""
import argparse

import pandas as pd

import methodes as m


def evaluer(d, resultat, traite, apres, grappe):
    colonnes = [resultat, traite, apres, grappe]
    absentes = [c for c in colonnes if c not in d]
    if absentes:
        raise ValueError(f"Colonnes absentes du fichier : {', '.join(absentes)}")
    d = d[colonnes].copy()
    for c in (traite, apres):
        if not d[c].isin([0, 1]).all():
            raise ValueError(f"La colonne {c} doit contenir uniquement 0 ou 1.")
    if (d.groupby(grappe)[traite].nunique() > 1).any():
        raise ValueError("Une même grappe contient des bénéficiaires et des témoins.")
    if d.dropna(subset=[resultat]).groupby([traite, apres]).size().shape[0] < 4:
        raise ValueError("Il faut des bénéficiaires et des témoins, avant et après le projet.")
    if d.groupby(traite)[grappe].nunique().min() < 2:
        raise ValueError("Il faut au moins deux grappes par groupe.")
    return m.double_difference(d, resultat, traite, apres, grappe)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fichier")
    p.add_argument("--resultat", required=True, help="colonne mesurée, par exemple scolarise (0/1) ou revenu")
    p.add_argument("--traite", required=True, help="1 = groupe bénéficiaire, 0 = groupe témoin")
    p.add_argument("--apres", required=True, help="1 = enquête finale, 0 = enquête de référence")
    p.add_argument("--grappe", required=True, help="village, école ou coopérative")
    a = p.parse_args()
    r = evaluer(pd.read_csv(a.fichier), a.resultat, a.traite, a.apres, a.grappe)
    print(f"Effet estimé : {r['effet']:.4g} (intervalle à 95 % : {r['ic_bas']:.4g} à {r['ic_haut']:.4g}), "
          f"{r['n']} observations, {r['grappes']} grappes")
    if r["grappes"] < 40:
        print("Attention : moins de 40 grappes, l'intervalle est probablement trop étroit.")


if __name__ == "__main__":
    main()
