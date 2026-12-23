"""Évalue l'effet de Progresa sur la scolarisation des enfants pauvres, puis met le résultat à l'épreuve."""
import json
from pathlib import Path

import matplotlib
import numpy as np

import methodes as m
from preparer_donnees import charger, une_ligne_par_enfant

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SORTIE = Path(__file__).parents[1] / "resultats"
BLEU, ORANGE, GRIS, ENCRE = "#2a78d6", "#eb6834", "#8a8a86", "#333333"
VARIABLES = ["avant", "age", "garcon", "autochtone", "classe_1997", "distance_college_km", "taille_menage",
             "etudes_chef_menage", "indice_bien_etre"]


def did(w):
    """Double différence sur les enfants suivis : écart des changements entre bénéficiaires et témoins."""
    return m.ecart(w, "changement", "beneficiaire", "village")


def analyser(d):
    large = une_ligne_par_enfant(d)
    pauvres = large[large.pauvre == 1]
    suivis = pauvres.dropna(subset=["changement"])
    benef = suivis[suivis.beneficiaire == 1]
    pile = lambda x: x.melt(["enfant", "village"], ["avant", "apres"], "vague", "y").assign(  # noqa: E731
        t=lambda z: (z.vague == "apres").astype(int))
    collegiens = suivis[(suivis.classe_1997 == 5) & (suivis.avant == 1)]
    interroges = pauvres[pauvres.avant.notna() & (pauvres.age <= 15)]
    d_pauvres = d[d.pauvre == 1]
    ecart_type, rho = float(suivis.changement.std()), m.correlation_intra_grappe(suivis, "changement", "village")
    taux = suivis.groupby("beneficiaire")[["avant", "apres"]].mean()
    principal = did(suivis)
    sans_grappes = m.ecart(suivis, "changement", "beneficiaire", "enfant")
    return {
        "effectifs": {"enfants_pauvres_suivis": len(suivis), "villages": int(suivis.village.nunique()),
                      "villages_beneficiaires": int(benef.village.nunique())},
        "taux": {"beneficiaires": taux.loc[1].to_dict(), "temoins": taux.loc[0].to_dict()},
        "equilibre": m.equilibre(pauvres, VARIABLES, "beneficiaire", "village"),
        "methodes": {
            "avant_apres": m.ecart(pile(benef), "y", "t", "village"),
            "apres_seul": m.ecart(suivis, "apres", "beneficiaire", "village"),
            "double_difference": principal},
        "groupes": {
            "filles": did(suivis[suivis.garcon == 0]), "garcons": did(suivis[suivis.garcon == 1]),
            "entree_college": did(collegiens), "entree_college_filles": did(collegiens[collegiens.garcon == 0]),
            "entree_college_garcons": did(collegiens[collegiens.garcon == 1])},
        "taux_entree_college": collegiens.groupby("beneficiaire").apres.mean().rename({0: "temoins", 1: "beneficiaires"}).to_dict(),
        "verifications": {
            "non_pauvres": did(large[large.pauvre == 0].dropna(subset=["changement"])),
            "permutation": m.test_permutation(suivis, "changement", "beneficiaire", "village"),
            "perte_de_suivi": m.bornes_attrition(interroges, "changement", "beneficiaire"),
            "tous_les_enfants": m.double_difference(d_pauvres, "scolarise", "beneficiaire", "apres", "village"),
            "erreur_type_sans_grappes": sans_grappes["erreur_type"]},
        "plan_enquete": {
            "ecart_type_changement": ecart_type, "correlation_intra_village": rho,
            "villages_pour_detecter": {f"{e} points": {f"{n} enfants": m.villages_necessaires(e / 100, ecart_type, rho, n)
                                                       for n in (10, 20, 40)} for e in (3, 5, 8)}}}


def fr(x, n=1, signe=False):
    return f"{x:{'+' if signe else ''}.{n}f}".replace(".", ",").replace("-", "−")


def figure_evolution(r):
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    b, t = r["taux"]["beneficiaires"], r["taux"]["temoins"]
    y = lambda g: [100 * g["avant"], 100 * g["apres"]]  # noqa: E731
    attendu = 100 * (b["avant"] + t["apres"] - t["avant"])
    ax.plot([0, 1], [y(b)[0], attendu], color=BLEU, lw=1.5, ls=(0, (4, 3)))
    for g, c in ((b, BLEU), (t, ORANGE)):
        ax.plot([0, 1], y(g), color=c, lw=2, marker="o", ms=8, mec="white", mew=1.5)
        ax.annotate(fr(y(g)[0]), (0, y(g)[0]), (-10, 0), textcoords="offset points", ha="right", va="center", color=ENCRE)
    ax.annotate(f"Bénéficiaires : {fr(y(b)[1])}", (1, y(b)[1]), (12, 0), textcoords="offset points", va="center", color=ENCRE)
    ax.annotate(f"Bénéficiaires sans programme : {fr(attendu)}", (1, attendu), (12, 0), textcoords="offset points", va="center", color=GRIS)
    ax.annotate(f"Témoins : {fr(y(t)[1])}", (1, y(t)[1]), (12, 0), textcoords="offset points", va="center", color=ENCRE)
    ax.annotate("", (1, y(b)[1] - .12), (1, attendu + .02), arrowprops={"arrowstyle": "<->", "color": ENCRE, "lw": 1})
    ax.annotate(f"Effet : {fr(100 * r['methodes']['double_difference']['effet'], signe=True)} points", (1.0, (y(b)[1] + attendu) / 2), (12, 0),
                textcoords="offset points", va="center", color=ENCRE, weight="bold")
    ax.set(xlim=(-.2, 1.85), xticks=[0, 1], ylabel="Enfants scolarisés (%)", ylim=(80, 90))
    ax.set_xticks([0, 1], ["1997, avant", "1998, après"])
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e6e6e2", lw=.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(SORTIE / "evolution.png", dpi=170)


def figure_effets(r):
    g, v = r["groupes"], r["verifications"]
    lignes = [("Tous les enfants pauvres", r["methodes"]["double_difference"], BLEU), ("Filles", g["filles"], BLEU),
              ("Garçons", g["garcons"], BLEU), ("Entrée au collège", g["entree_college"], BLEU),
              ("Entrée au collège, filles", g["entree_college_filles"], BLEU),
              ("Entrée au collège, garçons", g["entree_college_garcons"], BLEU),
              ("Enfants non pauvres (sans aide)", v["non_pauvres"], GRIS)]
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    for i, (nom, e, c) in enumerate(lignes[::-1]):
        ax.plot([100 * e["ic_bas"], 100 * e["ic_haut"]], [i, i], color=c, lw=2, solid_capstyle="round")
        ax.plot(100 * e["effet"], i, "o", color=c, ms=8, mec="white", mew=1.5)
        ax.annotate(fr(100 * e["effet"], signe=True) if abs(e["effet"]) >= .0005 else "0,0", (20.8, i), ha="right", va="center", color=ENCRE)
    ax.axvline(0, color=ENCRE, lw=.8)
    ax.set_yticks(range(len(lignes)), [x[0] for x in lignes[::-1]])
    ax.set(xlim=(-4, 21), xlabel="Effet sur la scolarisation, en points de pourcentage (trait : intervalle à 95 %)")
    ax.tick_params(axis="y", length=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", color="#e6e6e2", lw=.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(SORTIE / "effets.png", dpi=170)


def main():
    r = analyser(charger())
    arrondi = lambda x: ({k: arrondi(y) for k, y in x.items()} if isinstance(x, dict) else [arrondi(y) for y in x]  # noqa: E731
                         if isinstance(x, list) else round(x, 5) if isinstance(x, (float, np.floating)) else x)
    texte = json.dumps(arrondi(r), indent=2, ensure_ascii=False)
    (SORTIE / "resultats.json").write_text(texte + "\n", encoding="utf-8")
    figure_evolution(r)
    figure_effets(r)
    print(texte)


if __name__ == "__main__":
    main()
