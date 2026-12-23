"""Télécharge l'échantillon Progresa et prépare une ligne par enfant et par année."""
import hashlib
import urllib.request
from pathlib import Path

import pandas as pd

SOURCE = "https://raw.githubusercontent.com/vaibhavwalvekar/Econometric-Analysis-Progresa-Mexico/master/progresa_sample.csv"
EMPREINTE = "16710eb49779021df7994f37d5b59db388f72a9593a6ef275a863b1b4c8450e1"
FICHIER = Path(__file__).parents[1] / "donnees/progresa_sample.csv"


def telecharger():
    if not FICHIER.exists():
        FICHIER.parent.mkdir(exist_ok=True)
        contenu = urllib.request.urlopen(SOURCE, timeout=60).read()
        if hashlib.sha256(contenu).hexdigest() != EMPREINTE:
            raise ValueError("Le fichier source a changé : vérifiez-le avant de l'utiliser.")
        FICHIER.write_bytes(contenu)
    return FICHIER


def charger(chemin=None):
    d = pd.read_csv(chemin or telecharger())
    return pd.DataFrame({
        "enfant": d.folnum, "village": d.village, "apres": (d.year == 98).astype(int),
        "beneficiaire": (d.progresa == "basal").astype(int), "pauvre": (d.poor == "pobre").astype(int),
        "scolarise": d.sc, "classe_1997": d.grc97, "garcon": d.sex, "age": d.age, "autochtone": d.indig,
        "distance_college_km": d.dist_sec, "taille_menage": d.fam_n, "etudes_chef_menage": d.hohedu,
        "indice_bien_etre": d.welfare_index})


def une_ligne_par_enfant(d):
    """Passe au format large : scolarisation avant, après, et changement."""
    fixe = d[d.apres == 0].drop(columns="apres").rename(columns={"scolarise": "avant"})
    apres = d.loc[d.apres == 1, ["enfant", "scolarise"]].rename(columns={"scolarise": "apres"})
    w = fixe.merge(apres, on="enfant", validate="one_to_one")
    return w.assign(changement=w["apres"] - w["avant"])
