"""Tests automatiques : lancer avec  python -m pytest"""

import math
import pytest

from solarcalc.config import (parametres_par_defaut, verifier_parametre, valider_parametres,
                              erreurs_configuration)
from solarcalc import appareils as ap
from solarcalc import production as prod
from solarcalc import batteries as bat
from solarcalc import electrique as elec
from solarcalc import economie as eco
from solarcalc import simulation as sim
from solarcalc import fichiers


@pytest.fixture
def p():
    return parametres_par_defaut()


@pytest.fixture
def maison():
    return [ap.creer_appareil("Réfrigérateur", 150, 10, 1, True),
            ap.creer_appareil("Lampe", 10, 6, 5)]


# ---------- appareils ----------
def test_consommation(maison):
    assert ap.consommation_journaliere(maison) == 150 * 10 + 10 * 6 * 5   # 1800 Wh
    assert ap.puissance_totale(maison) == 150 + 50


@pytest.mark.parametrize("nom,puissance,heures,quantite", [
    ("", 100, 2, 1), ("Lampe", 0, 2, 1), ("Lampe", 10, 25, 1),
    ("Lampe", 10, 2, 0), ("Lampe", 10, 2, 101), ("Lampe", float("nan"), 2, 1),
    ("Lampe", float("inf"), 2, 1)])
def test_appareil_refuse(nom, puissance, heures, quantite):
    with pytest.raises(ValueError):
        ap.creer_appareil(nom, puissance, heures, quantite)


def test_liste_vide():
    assert ap.plus_gros_consommateur([]) is None
    assert ap.consommation_journaliere([]) == 0


# ---------- paramètres ----------
def test_parametres(p):
    assert verifier_parametre(p, "rendement", 0.9) == ""
    assert verifier_parametre(p, "rendement", 5) != ""
    assert verifier_parametre(p, "tension_systeme", 36) != ""
    assert verifier_parametre(p, "latitude", -35) == ""
    assert verifier_parametre(p, "heures_soleil", float("nan")) != ""
    assert verifier_parametre(p, "tension_batterie", 7) != ""     # 7 V n'existe pas
    assert verifier_parametre(p, "tension_batterie", 6) == ""
    p["tension_systeme"] = 24
    assert verifier_parametre(p, "tension_batterie", 48) != ""   # 24 n'est pas multiple de 48


# ---------- production ----------
def test_panneaux(p):
    # 400 W x 5 h x 0,8 = 1600 Wh par panneau et par jour
    assert prod.production_panneau_jour(p, 5) == 1600
    assert prod.nombre_panneaux(p, 1600) == 1
    assert prod.nombre_panneaux(p, 1601) == 2
    assert prod.nombre_panneaux(p, 0) == 0


def test_saisons_hiver_plus_de_panneaux(p):
    s = prod.comparaison_saisons(p, 5000)
    assert s["hiver"] >= s["moyenne"] >= s["ete"]


def test_ombre_nuages(p):
    assert prod.production_journaliere(p, 2, 5, 50, 0) == pytest.approx(1600)
    assert prod.production_journaliere(p, 2, 5, 50, 50) == pytest.approx(800)
    with pytest.raises(ValueError):
        prod.production_journaliere(p, 2, 5, 120, 0)


def test_rendement_orientation(p):
    assert prod.rendement_panneau(p) == pytest.approx(20)       # 400 / (1000 x 2)
    assert prod.orientation(p)["direction"] == "plein sud"
    p["latitude"] = -35
    assert prod.orientation(p)["direction"] == "plein nord"


def test_degradation(p):
    prods = prod.production_sur_annees(p, 1, 3)
    assert prods[1] == pytest.approx(prods[0] * 0.995)


# ---------- batteries ----------
def test_batteries_12v(p):
    # 2160 Wh x 1 j / (0,5 x 0,9) = 4800 Wh ; une batterie = 2400 Wh -> 2
    c = bat.configuration_batteries(p, 2160, 1)
    assert c["total"] == 2 and c["en_serie"] == 1
    assert c["energie_utilisable"] >= 2160


def test_batteries_24v(p):
    p["tension_systeme"] = 24
    c = bat.configuration_batteries(p, 2160, 1)
    assert c["en_serie"] == 2 and c["branches"] == 1 and c["total"] == 2
    c = bat.configuration_batteries(p, 5000, 1)
    assert c["total"] % 2 == 0                      # toujours des paires en 24 V
    assert c["energie_utilisable"] >= 5000


def test_batteries_zero(p):
    assert bat.configuration_batteries(p, 2000, 0)["total"] == 0


def test_charge_autonomie(p):
    # 1 batterie : 2400 Wh x 0,5 x racine(0,9) utilisables -> à 100 W
    assert bat.autonomie(p, 1, 100) == pytest.approx(2400 * 0.5 * math.sqrt(0.9) / 100)
    # recharge de 50 % à 100 % : 1200 Wh / racine(0,9) / (10 A x 12 V)
    assert bat.temps_charge(p, 1, 10) == pytest.approx(1200 / math.sqrt(0.9) / 120)
    with pytest.raises(ValueError):
        bat.temps_charge(p, 1, 0)


# ---------- électricité ----------
def test_onduleur(p, maison):
    o = elec.dimension_onduleur(p, maison)
    assert o["continue"] == math.ceil(200 * 1.25)
    assert o["pointe"] == 200 + 2 * 150                # facteur 3 sur le frigo


def test_regulateur(p):
    assert elec.courant_regulateur(p, 2) == math.ceil(800 / 12 * 1.25)


def test_chaine(p):
    r = elec.chaine_panneaux(p, 6, voc=49, isc=13, v_max_regulateur=150, i_max_regulateur=40)
    assert r["en_serie"] == 2                          # 150 // (49 x 1,15) = 2
    assert r["branches"] == 3 and r["possible"]
    r = elec.chaine_panneaux(p, 6, 49, 13, 40, 40)
    assert r["possible"] is False


def test_cable(p):
    r = elec.section_cable(p, 10, 30, 12)
    assert r["s_mini"] == pytest.approx(0.0175 * 2 * 10 * 30 / (12 * 0.03))
    assert r["s_choisie"] == 35
    assert r["chute_pct"] <= 3
    assert elec.section_cable(p, 100, 200, 12)["s_choisie"] is None   # > 120 mm²


# ---------- économie ----------
def test_economie_retour():
    r = eco.bilan_economique([1000] * 10, 1000, 10, 0, 50000)
    assert r["annee_retour"] == 5                       # 10 000 DA par an
    assert r["lcoe"] == pytest.approx(5)


def test_surplus_non_compte():
    r = eco.bilan_economique([5000] * 5, 1000, 10, 0, 0)
    assert r["energie_totale"] == 5000                  # seulement la consommation


def test_jamais_rembourse():
    assert eco.bilan_economique([100] * 3, 100, 1, 0, 1e6)["annee_retour"] is None


# ---------- simulation ----------
def test_simulation(p):
    r = sim.simuler_journee(p, 2400, 2400, 2, 1.0)
    assert len(r) == 24
    assert all(0 <= h["charge_pct"] <= 100 for h in r)
    assert sum(h["production"] for h in r) == pytest.approx(2400)
    assert sum(h["conso"] for h in r) == pytest.approx(2400)


def test_simulation_reserve(p):
    # grosse consommation, pas de soleil : la batterie s'arrête à la réserve (50 %)
    r = sim.simuler_journee(p, 50000, 0, 1, 1.0)
    assert min(h["charge_pct"] for h in r) == pytest.approx(50)
    assert r[-1]["etat"] == "réserve"
    res = sim.resume_simulation(r)
    # la batterie fournit au plus 1200 Wh x racine(0,9) ; le reste n'est pas servi
    assert res["non_servi"] == pytest.approx(50000 - 1200 * math.sqrt(0.9))


# ---------- fichiers ----------
def test_projet_json(tmp_path, p, maison):
    chemin = tmp_path / "projet.json"
    maison.append(ap.creer_appareil("Nom; avec\npoint-virgule", 20, 1))
    fichiers.sauvegarder_projet(chemin, maison, p)
    lus, params, avert = fichiers.charger_projet(chemin)
    assert lus == maison and params == p and avert == []


def test_projet_json_mauvais(tmp_path):
    chemin = tmp_path / "faux.json"
    chemin.write_text("pas du json", encoding="utf-8")
    with pytest.raises(ValueError):
        fichiers.charger_projet(chemin)
    chemin.write_text('{"appareils": [{"nom": "", "puissance": 10, "heures": 2}]}', encoding="utf-8")
    lus, params, avert = fichiers.charger_projet(chemin)
    assert lus == [] and len(avert) == 1


def test_tensions_incompatibles(p):
    p["tension_batterie"] = 7
    with pytest.raises(ValueError):
        bat.configuration_batteries(p, 2000, 1)


def test_toit_zero(p):
    assert prod.panneaux_sur_toit(p, 0) == 0


# =================== v3.1 : tests des problèmes corrigés ===================

# ---------- 1. chargement des paramètres ----------
@pytest.mark.parametrize("systeme,batterie,serie", [(24, 12, 2), (24, 24, 1), (48, 12, 4),
                                                     (48, 24, 2), (48, 48, 1), (12, 6, 2)])
def test_chargement_tensions_compatibles(tmp_path, maison, systeme, batterie, serie):
    p = parametres_par_defaut()
    p["tension_systeme"], p["tension_batterie"] = systeme, batterie
    chemin = tmp_path / "projet.json"
    fichiers.sauvegarder_projet(chemin, maison, p)
    _, lus, avert = fichiers.charger_projet(chemin)
    assert avert == [] and lus["tension_systeme"] == systeme and lus["tension_batterie"] == batterie
    assert bat.batteries_en_serie(lus) == serie


@pytest.mark.parametrize("ordre", [["tension_batterie", "tension_systeme"],
                                   ["tension_systeme", "tension_batterie"]])
def test_ordre_des_lignes_sans_effet(ordre):
    brut = {nom: 24 for nom in ordre}          # batterie 24 V lue AVANT le système 24 V
    p, avert = valider_parametres(brut)
    assert avert == [] and p["tension_systeme"] == 24 and p["tension_batterie"] == 24


def test_tensions_incoherentes_remises_par_defaut():
    p, avert = valider_parametres({"tension_systeme": 24, "tension_batterie": 48})
    assert (p["tension_systeme"], p["tension_batterie"]) == (12, 12) and len(avert) == 1
    assert erreurs_configuration(p) == []


@pytest.mark.parametrize("valeur", [True, "12", None, float("nan"), float("inf"), [12]])
def test_parametre_mauvais_type(valeur):
    p, avert = valider_parametres({"capacite_batterie": valeur})
    assert p["capacite_batterie"] == 200 and len(avert) == 1


def test_parametres_illisibles_et_inconnus():
    p, avert = valider_parametres("pas un dictionnaire")
    assert p == parametres_par_defaut() and len(avert) == 1
    p, avert = valider_parametres({"inconnu": 3})
    assert p == parametres_par_defaut() and len(avert) == 1


def test_configuration_complete(p):
    assert erreurs_configuration(p) == []
    del p["latitude"]
    assert erreurs_configuration(p) != []


def test_verifier_parametre_sur_configuration(p):
    p["tension_systeme"] = 24
    assert verifier_parametre(p, "tension_batterie", 24) == ""
    assert verifier_parametre(p, "tension_systeme", 12) == ""   # 12 V reste multiple de 12 V
    p["tension_batterie"] = 24
    assert verifier_parametre(p, "tension_systeme", 12) != ""   # 12 V n'est pas multiple de 24 V


def test_fichier_structure_fausse(tmp_path):
    chemin = tmp_path / "projet.json"
    chemin.write_text('{"appareils": "pas une liste"}', encoding="utf-8")
    with pytest.raises(ValueError):
        fichiers.charger_projet(chemin)
    chemin.write_text('{"appareils": [3, {"nom": "Lampe", "puissance": 10, "heures": 2}]}',
                      encoding="utf-8")
    lus, _, avert = fichiers.charger_projet(chemin)
    assert len(lus) == 1 and len(avert) == 1


# ---------- 2. parc de batteries ----------
@pytest.mark.parametrize("systeme,batterie", [(12, 12), (24, 12), (24, 24), (48, 12), (48, 24), (12, 2)])
def test_parc_branches_completes(p, systeme, batterie):
    p["tension_systeme"], p["tension_batterie"] = systeme, batterie
    for conso in (100, 2160, 7000, 30000):
        c = bat.configuration_batteries(p, conso, 2)
        assert c["total"] == c["en_serie"] * c["branches"]
        assert c["en_serie"] * batterie == systeme
        assert c["energie_utilisable"] >= c["energie_demandee"]
        # une branche de moins ne suffirait pas
        assert (c["branches"] - 1) * c["en_serie"] * batterie * p["capacite_batterie"] < c["energie_a_stocker"]


def test_parc_nombre_impossible(p):
    p["tension_systeme"] = 24                    # 2 batteries de 12 V en série
    with pytest.raises(ValueError):
        bat.energie_utilisable(p, 3)
    with pytest.raises(ValueError):
        bat.temps_charge(p, 3, 10)
    assert bat.verifier_parc(p, 4) == 2
    with pytest.raises(ValueError):
        bat.verifier_parc(p, 0)


def test_temps_charge_24v(p):
    p["tension_systeme"] = 24
    # 2 batteries 12 V 200 Ah en série = 4800 Wh ; 50 % -> 100 % = 2400 Wh à 10 A x 24 V
    assert bat.temps_charge(p, 2, 10) == pytest.approx(2400 / math.sqrt(0.9) / 240)
    assert bat.temps_charge(p, 2, 10, depart_pct=20, arrivee_pct=80) == pytest.approx(
        4800 * 0.6 / math.sqrt(0.9) / 240)
    assert bat.temps_charge(p, 2, 10, depart_pct=100) == 0
    with pytest.raises(ValueError):
        bat.temps_charge(p, 2, 10, depart_pct=90, arrivee_pct=50)


def test_rendement_coherent(p):
    # une charge puis une décharge rendent exactement le rendement aller-retour
    assert bat.rendement_sens(p) ** 2 == pytest.approx(p["rendement_batterie"])


@pytest.mark.parametrize("conso,jours", [(-1, 1), (100, -1), (float("nan"), 1), (100, float("inf"))])
def test_parc_entrees_refusees(p, conso, jours):
    with pytest.raises(ValueError):
        bat.configuration_batteries(p, conso, jours)


# ---------- 3. simulation ----------
def test_simulation_bilan_energie(p):
    """Production = consommation servie + stockage + surplus perdu + pertes (à 1 Wh près)."""
    eta = math.sqrt(p["rendement_batterie"])
    for conso, prod_j, charge in [(2400, 2400, 1.0), (6000, 1000, 0.8), (1000, 9000, 0.6), (3000, 3000, 0.5)]:
        r = sim.simuler_journee(p, conso, prod_j, 2, charge, "matin_soir")
        capacite = 2 * 2400
        stock_debut = capacite * charge
        stock_fin = r[-1]["charge_pct"] / 100 * capacite
        entre, sorti = 0, 0
        for h in r:
            bilan = h["production"] - h["conso"]
            if bilan >= 0:
                entre += (bilan - h["perdu"]) * eta
            else:
                sorti += (-bilan - h["non_servi"]) / eta
        assert stock_fin == pytest.approx(stock_debut + entre - sorti, abs=1e-6)
        assert all(50 - 1e-9 <= h["charge_pct"] <= 100 + 1e-9 or charge < 0.5 for h in r)


def test_simulation_surplus_perdu(p):
    r = sim.simuler_journee(p, 0, 10000, 1, 1.0)
    res = sim.resume_simulation(r)
    assert res["perdu"] == pytest.approx(10000) and res["non_servi"] == 0
    assert res["couverture_pct"] == 100


def test_simulation_sous_reserve_au_depart(p):
    # 30 % < réserve de 50 % : la batterie ne fournit rien la nuit
    r = sim.simuler_journee(p, 2400, 0, 1, 0.3)
    assert all(h["charge_pct"] == pytest.approx(30) for h in r)
    assert sim.resume_simulation(r)["non_servi"] == pytest.approx(2400)


def test_simulation_entrees(p):
    with pytest.raises(ValueError):
        sim.simuler_journee(p, 1000, 1000, 1, 1.5)
    with pytest.raises(ValueError):
        sim.simuler_journee(p, -5, 1000, 1)
    with pytest.raises(ValueError):
        sim.simuler_journee(p, 1000, 1000, 1, 1, "inconnu")
    p["tension_systeme"] = 24
    with pytest.raises(ValueError):
        sim.simuler_journee(p, 1000, 1000, 3)            # 3 batteries en 24 V : impossible


# ---------- 4. validation des fonctions publiques ----------
@pytest.mark.parametrize("appel", [
    lambda p: prod.production_journaliere(p, -1, 5),
    lambda p: prod.production_journaliere(p, 1.5, 5),
    lambda p: prod.production_journaliere(p, 2, -5),
    lambda p: prod.production_journaliere(p, 2, 5, float("nan")),
    lambda p: prod.nombre_panneaux(p, -100),
    lambda p: prod.panneaux_sur_toit(p, float("inf")),
    lambda p: prod.production_sur_annees(p, 2, 0),
    lambda p: elec.courant_regulateur(p, -2),
    lambda p: elec.chaine_panneaux(p, 0, 49, 13, 150, 40),
    lambda p: elec.chaine_panneaux(p, 2, float("nan"), 13, 150, 40),
    lambda p: elec.section_cable(p, 10, float("inf"), 12),
    lambda p: bat.autonomie(p, 1, -100),
])
def test_calculs_refusent_entrees_fausses(p, appel):
    with pytest.raises(ValueError):
        appel(p)


@pytest.mark.parametrize("kwargs", [
    {"productions_kwh": []},
    {"productions_kwh": [-10]},
    {"consommation_kwh_an": -1},
    {"prix_kwh": float("nan")},
    {"hausse_prix_pct": -100},
    {"cout_initial": -1},
    {"entretien_an": -5},
    {"cout_batteries": -1},
    {"duree_vie_batteries": 2.5},
])
def test_economie_refuse_entrees_fausses(kwargs):
    base = {"productions_kwh": [1000] * 5, "consommation_kwh_an": 1000, "prix_kwh": 10,
            "hausse_prix_pct": 0, "cout_initial": 1000}
    base.update(kwargs)
    with pytest.raises(ValueError):
        eco.bilan_economique(**base)


def test_economie_batteries_et_hausse():
    # remplacement des batteries en année 5 seulement (pas la dernière année, 10)
    r = eco.bilan_economique([1000] * 10, 1000, 10, 0, 0, 0, 5000, 5)
    assert r["cout_total"] == 5000 and r["gain_net"] == 100000 - 5000
    # hausse de 10 % par an : 10 000 puis 11 000 DA
    r = eco.bilan_economique([1000] * 2, 1000, 10, 10, 0)
    assert r["gain_net"] == pytest.approx(21000)


def test_cout_et_co2_refuses():
    with pytest.raises(ValueError):
        eco.cout_materiel(-1, 0, 0, 0, 0, 0)
    with pytest.raises(ValueError):
        eco.co2_evite(100, -0.5)
    assert eco.co2_evite(100, 0.5) == 50


# ---------- 5. cas limites de l'interface ----------
from solarcalc import cli


def entrees(monkeypatch, *reponses):
    it = iter(reponses)
    monkeypatch.setattr("builtins.input", lambda _="": next(it))


def test_cli_consommation_nulle(monkeypatch, capsys, p):
    liste = [ap.creer_appareil("Lampe", 10, 0)]
    cli.outil_graphique(p, liste)                       # plus de division par zéro
    entrees(monkeypatch, "2", "0", "0")
    cli.outil_surplus(p, liste)
    lignes = cli.lignes_bilan(p, liste, 1, 0, 0, 0)
    sortie = capsys.readouterr().out
    assert "Consommation nulle" in sortie
    assert any("consommation nulle" in l.lower() for l in lignes)


def test_cli_heures_bornees(monkeypatch, capsys):
    liste = []
    entrees(monkeypatch, "Lampe", "10", "30", "-2", "abc", "6", "1", "n", "fin")
    cli.ajouter_appareils(liste)
    assert len(liste) == 1 and liste[0]["heures"] == 6


def test_cli_tensions_ensemble(monkeypatch, p):
    # paramètre 7 = tension batterie -> 24 V ; refusé seul en 12 V ; on change le système à 24 V
    entrees(monkeypatch, "7", "24", "o", "24", "0")
    cli.modifier_parametres(p)
    assert (p["tension_systeme"], p["tension_batterie"]) == (24, 24)


def test_cli_tensions_refus(monkeypatch, p):
    entrees(monkeypatch, "7", "24", "n", "0")
    cli.modifier_parametres(p)
    assert (p["tension_systeme"], p["tension_batterie"]) == (12, 12)


def test_cli_nombre_batteries(monkeypatch, capsys, p):
    p["tension_systeme"] = 24
    entrees(monkeypatch, "3", "4", "10", "100")
    cli.outil_batteries(p, [])
    sortie = capsys.readouterr().out
    assert "multiple de 2" in sortie and "Autonomie" in sortie


def test_cli_erreur_ne_plante_pas(capsys, p):
    def faux(p, liste):
        raise ValueError("test")
    cli.executer(faux, p, [])
    assert "Calcul impossible" in capsys.readouterr().out



# ---------- 3.2 : persistance et cas limites supplémentaires ----------
def test_sauvegarde_refuse_configuration_invalide(tmp_path, maison, p):
    p["tension_batterie"] = 24
    chemin = tmp_path / "invalide.json"
    with pytest.raises(ValueError):
        fichiers.sauvegarder_projet(chemin, maison, p)


def test_sauvegarde_refuse_appareil_invalide(tmp_path, p):
    with pytest.raises(ValueError):
        fichiers.sauvegarder_projet(tmp_path / "invalide.json",
                                    [{"nom": "Lampe", "puissance": float("nan"), "heures": 1}], p)


def test_version_fichier_inconnue_refusee(tmp_path):
    chemin = tmp_path / "futur.json"
    chemin.write_text('{"version": 999, "appareils": []}', encoding="utf-8")
    with pytest.raises(ValueError, match="Version"):
        fichiers.charger_projet(chemin)


def test_dimensionnement_sans_soleil_refuse(p):
    with pytest.raises(ValueError, match="production par panneau"):
        prod.nombre_panneaux(p, 1000, 0)


def test_resume_simulation_vide_refuse():
    with pytest.raises(ValueError, match="au moins un"):
        sim.resume_simulation([])


def test_rapport_une_ligne_par_ligne(tmp_path):
    chemin = tmp_path / "bilan.txt"
    fichiers.ecrire_rapport(chemin, ["ligne 1", "ligne 2"])
    assert chemin.read_text(encoding="utf-8").splitlines() == ["ligne 1", "ligne 2"]


def test_version_coherente():
    import solarcalc, pathlib, re
    toml = (pathlib.Path(__file__).parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'version = "([^"]+)"', toml).group(1) == solarcalc.__version__
