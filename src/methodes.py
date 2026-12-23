"""Outils d'évaluation d'impact pour une enquête avant / après avec des grappes (villages).

Les effets et les écarts-types sont exprimés dans l'unité du résultat : 0,03 = 3 points de pourcentage."""
import numpy as np
from scipy import stats


def regression_grappes(y, X, grappes):
    """Moindres carrés, avec des erreurs-types qui tiennent compte des grappes. Rend coefficients et erreurs-types."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    _, g = np.unique(np.asarray(grappes), return_inverse=True)
    n, k, G = len(y), X.shape[1], g.max() + 1
    inverse = np.linalg.inv(X.T @ X)
    b = inverse @ X.T @ y
    scores = np.zeros((G, k))
    np.add.at(scores, g, X * (y - X @ b)[:, None])
    correction = G / (G - 1) * (n - 1) / (n - k)
    return b, np.sqrt(np.diag(correction * inverse @ scores.T @ scores @ inverse)), G


def resume(effet, erreur, G):
    """Effet, intervalle à 95 % et p-valeur (loi de Student à G - 1 degrés de liberté)."""
    t = stats.t.ppf(0.975, G - 1)
    return {"effet": float(effet), "erreur_type": float(erreur), "ic_bas": float(effet - t * erreur),
            "ic_haut": float(effet + t * erreur), "p": float(2 * stats.t.sf(abs(effet / erreur), G - 1)), "grappes": int(G)}


def ecart(d, y, groupe, grappe):
    """Différence de moyennes de y entre groupe = 1 et groupe = 0."""
    d = d.dropna(subset=[y])
    b, e, G = regression_grappes(d[y], np.column_stack([np.ones(len(d)), d[groupe]]), d[grappe])
    return resume(b[1], e[1], G) | {"n": len(d)}


def double_difference(d, y, traite, apres, grappe):
    """Évolution du groupe bénéficiaire moins évolution du groupe témoin."""
    d = d.dropna(subset=[y])
    X = np.column_stack([np.ones(len(d)), d[traite], d[apres], d[traite] * d[apres]])
    b, e, G = regression_grappes(d[y], X, d[grappe])
    return resume(b[3], e[3], G) | {"n": len(d)}


def equilibre(d, variables, traite, grappe):
    """Compare les deux groupes avant le programme. L'écart standardisé est la différence divisée par l'écart-type."""
    lignes = []
    for v in variables:
        x = d.dropna(subset=[v])
        r = ecart(x, v, traite, grappe)
        a, b = x.loc[x[traite] == 1, v], x.loc[x[traite] == 0, v]
        lignes.append({"variable": v, "beneficiaires": float(a.mean()), "temoins": float(b.mean()),
                       "ecart_standardise": float((a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2)), "p": r["p"]})
    return lignes


def test_permutation(d, delta, traite, grappe, tirages=10000, graine=42):
    """Refait le tirage au sort des villages : quelle part des tirages donne un effet aussi grand par hasard ?"""
    g = d.dropna(subset=[delta]).groupby(grappe).agg(s=(delta, "sum"), n=(delta, "size"), t=(traite, "first"))
    s, n, t = g.s.to_numpy(float), g.n.to_numpy(float), g.t.to_numpy(bool)
    effet = lambda m: s[m].sum() / n[m].sum() - s[~m].sum() / n[~m].sum()  # noqa: E731
    r, observe = np.random.default_rng(graine), effet(t)
    extremes = sum(abs(effet(r.permutation(t))) >= abs(observe) for _ in range(tirages))
    return {"effet": float(observe), "p": (extremes + 1) / (tirages + 1), "tirages": tirages}


def bornes_attrition(d, delta, traite):
    """Bornes de Lee : l'effet si les enfants perdus de vue avaient été les pires, ou les meilleurs, de leur groupe."""
    t, vu = d[traite] == 1, d[delta].notna()
    r1, r0 = vu[t].mean(), vu[~t].mean()
    a, b = np.sort(d.loc[t & vu, delta]), np.sort(d.loc[~t & vu, delta])
    grand, petit, signe = (a, b, 1) if r1 >= r0 else (b, a, -1)
    k = int(round(len(grand) * abs(r1 - r0) / max(r1, r0)))
    effets = sorted(signe * (x.mean() - petit.mean()) for x in (grand[:len(grand) - k], grand[k:]))
    return {"suivi_beneficiaires": float(r1), "suivi_temoins": float(r0), "bas": float(effets[0]), "haut": float(effets[1])}


def correlation_intra_grappe(d, y, grappe):
    """Part de la variance due au village (estimateur de l'analyse de variance)."""
    d = d.dropna(subset=[y])
    g = d.groupby(grappe)[y].agg(["mean", "size", "var"])
    N, G = len(d), len(g)
    inter = (g["size"] * (g["mean"] - d[y].mean()) ** 2).sum() / (G - 1)
    intra = (g["var"].fillna(0) * (g["size"] - 1)).sum() / (N - G)
    m0 = (N - (g["size"] ** 2).sum() / N) / (G - 1)
    return float(max(0, (inter - intra) / (inter + (m0 - 1) * intra)))


def villages_necessaires(effet, ecart_type, rho, par_village, part_traitee=0.5, puissance=0.8, alpha=0.05):
    """Nombre total de villages pour détecter un effet donné (enquête à grappes de même taille)."""
    z = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(puissance)
    effet_grappe = 1 + (par_village - 1) * rho
    return int(np.ceil((z * ecart_type / effet) ** 2 * effet_grappe / par_village / (part_traitee * (1 - part_traitee))))
