import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.formula.api as smf

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import methodes as m  # noqa: E402
from evaluer import evaluer  # noqa: E402


def enquete(effet=0.0, villages=80, enfants=25, graine=0, tendance=-0.5):
    """Enquête simulée : les bénéficiaires partent plus haut et tout le monde baisse avec le temps."""
    r = np.random.default_rng(graine)
    v = np.repeat(np.arange(villages), enfants)
    t = r.permutation(np.arange(villages) % 2)[v]
    niveau = r.normal(0, .5, villages)[v] + r.normal(0, 1, len(v)) + .4 * t
    choc = r.normal(0, .3, villages)[v]
    lignes = [pd.DataFrame({"id": np.arange(len(v)), "village": v, "t": t, "a": a,
                            "y": niveau + a * (tendance + choc + effet * t) + r.normal(0, .5, len(v))}) for a in (0, 1)]
    return pd.concat(lignes, ignore_index=True)


def large(d):
    w = d.pivot(index=["id", "village", "t"], columns="a", values="y").reset_index()
    return w.assign(delta=w[1] - w[0])


def test_identique_a_statsmodels():
    d = enquete(.3)
    ref = smf.ols("y ~ t * a", d).fit(cov_type="cluster", cov_kwds={"groups": d.village})
    r = m.double_difference(d, "y", "t", "a", "village")
    assert r["effet"] == pytest.approx(ref.params["t:a"]) and r["erreur_type"] == pytest.approx(ref.bse["t:a"])


def test_panel_et_empile_donnent_le_meme_effet():
    d = enquete(.3)
    assert m.ecart(large(d), "delta", "t", "village")["effet"] == pytest.approx(m.double_difference(d, "y", "t", "a", "village")["effet"])


def test_retrouve_l_effet_la_ou_avant_apres_se_trompe():
    did, naif = [], []
    for g in range(60):
        d = enquete(.3, graine=g)
        did.append(m.double_difference(d, "y", "t", "a", "village")["effet"])
        b = d[d.t == 1]
        naif.append(b[b.a == 1].y.mean() - b[b.a == 0].y.mean())
    assert np.mean(did) == pytest.approx(.3, abs=.03) and np.mean(naif) < 0


def test_intervalle_a_95_pour_cent_et_utilite_des_grappes():
    dedans = {"village": 0, "id": 0}
    for g in range(300):
        w = large(enquete(0, 60, 20, graine=g))
        for c in dedans:
            r = m.ecart(w, "delta", "t", c)
            dedans[c] += r["ic_bas"] <= 0 <= r["ic_haut"]
    assert .91 <= dedans["village"] / 300 <= .985
    assert dedans["id"] / 300 < .85


def test_permutation():
    assert m.test_permutation(large(enquete(.5)), "delta", "t", "village", 500)["p"] < .01
    assert m.test_permutation(large(enquete(0, graine=3)), "delta", "t", "village", 500)["p"] > .05


def test_bornes_attrition():
    d = pd.DataFrame({"t": [1] * 10 + [0] * 10, "delta": [0, 0, 0, 0, 0, 0, 0, 1, 1, 1] + [0] * 8 + [np.nan] * 2})
    r = m.bornes_attrition(d, "delta", "t")
    assert (r["bas"], r["haut"]) == (pytest.approx(1 / 8), pytest.approx(3 / 8))
    r = m.bornes_attrition(d.assign(t=1 - d.t), "delta", "t")
    assert (r["bas"], r["haut"]) == (pytest.approx(-3 / 8), pytest.approx(-1 / 8))


def test_taille_d_echantillon():
    assert m.villages_necessaires(.5, 1, 0, 1) in (125, 126)  # résultat classique : 63 par groupe
    n = m.villages_necessaires(.3, np.sqrt(.5 + .09), .09 / .59, 20)
    puissance = np.mean([m.ecart(large(enquete(.3, n, 20, graine=g)), "delta", "t", "village")["p"] < .05 for g in range(300)])
    assert .72 <= puissance <= .88


def test_correlation_intra_grappe():
    rho = np.mean([m.correlation_intra_grappe(large(enquete(0, graine=g)), "delta", "village") for g in range(40)])
    assert rho == pytest.approx(.09 / .59, abs=.02)


def test_refuse_les_fichiers_incoherents():
    d = enquete(.3)
    assert evaluer(d, "y", "t", "a", "village")["grappes"] == 80
    with pytest.raises(ValueError, match="absentes"):
        evaluer(d, "revenu", "t", "a", "village")
    with pytest.raises(ValueError, match="0 ou 1"):
        evaluer(d.assign(t=d.t + 1), "y", "t", "a", "village")
    with pytest.raises(ValueError, match="même grappe"):
        evaluer(d.assign(t=d.id % 2), "y", "t", "a", "village")
    with pytest.raises(ValueError, match="avant et après"):
        evaluer(d[(d.t == 1) | (d.a == 1)], "y", "t", "a", "village")
