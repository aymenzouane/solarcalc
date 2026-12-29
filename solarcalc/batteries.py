"""Parc de batteries : nombre, montage série/parallèle, charge et autonomie.

Convention de rendement : p["rendement_batterie"] est le rendement ALLER-RETOUR
(énergie rendue / énergie fournie). On l'applique moitié à la charge, moitié
à la décharge : rendement de chaque sens = racine carrée du rendement aller-retour.
"""

import math
from .config import erreur_tensions
from .verifications import nombre, entier


def rendement_sens(p):
    """Rendement d'un seul sens (charge OU décharge) = racine du rendement aller-retour."""
    return math.sqrt(p["rendement_batterie"])


def energie_batterie(p):
    """Énergie nominale d'une batterie (Wh) = V x Ah."""
    return p["tension_batterie"] * p["capacite_batterie"]


def batteries_en_serie(p):
    """Nombre de batteries en série = tension système / tension batterie."""
    erreur = erreur_tensions(p["tension_systeme"], p["tension_batterie"])
    if erreur != "":
        raise ValueError(erreur)
    return int(p["tension_systeme"] // p["tension_batterie"])


def verifier_parc(p, nb_batteries):
    """Vérifie qu'un nombre de batteries forme des branches complètes.

    Ex : en 24 V avec des batteries de 12 V, il faut un nombre pair.
    Renvoie le nombre de branches en parallèle. Lève ValueError sinon.
    """
    entier("Le nombre de batteries", nb_batteries, 1)
    en_serie = batteries_en_serie(p)
    if nb_batteries % en_serie != 0:
        raise ValueError("Avec " + str(en_serie) + " batteries en série (" + str(p["tension_systeme"])
                         + " V), le nombre de batteries doit être un multiple de " + str(en_serie) + ".")
    return nb_batteries // en_serie


def configuration_batteries(p, consommation, jours):
    """Dimensionne le parc de batteries.

    1) capacité nominale = consommation x jours / (décharge max x rendement de décharge)
    2) batteries en série = tension système / tension batterie
    3) branches en parallèle = arrondi supérieur (capacité / énergie d'une branche)
    Renvoie un dictionnaire avec le détail, ou des zéros si jours = 0.
    """
    nombre("La consommation", consommation, 0)
    nombre("Le nombre de jours", jours, 0)
    en_serie = batteries_en_serie(p)
    if jours == 0 or consommation == 0:
        return {"energie_demandee": 0, "energie_a_stocker": 0, "en_serie": en_serie,
                "branches": 0, "total": 0, "energie_installee": 0, "energie_utilisable": 0}
    demandee = consommation * jours                                  # énergie à fournir (Wh)
    a_stocker = demandee / (p["decharge_max"] * rendement_sens(p))   # capacité nominale (Wh)
    energie_branche = en_serie * energie_batterie(p)
    branches = math.ceil(a_stocker / energie_branche)
    installee = branches * energie_branche
    return {
        "energie_demandee": demandee,
        "energie_a_stocker": a_stocker,
        "en_serie": en_serie,
        "branches": branches,
        "total": en_serie * branches,
        "energie_installee": installee,
        "energie_utilisable": installee * p["decharge_max"] * rendement_sens(p),
    }


def energie_utilisable(p, nb_batteries):
    """Énergie que nb_batteries peuvent FOURNIR entre 100 % et la réserve (Wh)."""
    verifier_parc(p, nb_batteries)
    return nb_batteries * energie_batterie(p) * p["decharge_max"] * rendement_sens(p)


def temps_charge(p, nb_batteries, courant_charge, depart_pct=None, arrivee_pct=100):
    """Temps pour recharger de depart_pct à arrivee_pct (h).

    énergie à stocker = capacité x (arrivée - départ) ; énergie à fournir = énergie / rendement de charge ;
    temps = énergie à fournir / (courant x tension système).
    Par défaut on part de la réserve (100 % - décharge max). Charge à courant constant :
    la fin de charge réelle (absorption) est plus lente.
    """
    verifier_parc(p, nb_batteries)
    nombre("Le courant de charge", courant_charge, 0, strict=True)
    if depart_pct is None:
        depart_pct = (1 - p["decharge_max"]) * 100
    nombre("La charge de départ", depart_pct, 0)
    nombre("La charge d'arrivée", arrivee_pct, 0)
    if not depart_pct <= arrivee_pct <= 100:
        raise ValueError("Il faut 0 <= départ <= arrivée <= 100 %.")
    energie = nb_batteries * energie_batterie(p) * (arrivee_pct - depart_pct) / 100
    return energie / rendement_sens(p) / (courant_charge * p["tension_systeme"])


def autonomie(p, nb_batteries, puissance_charge):
    """Durée pendant laquelle les batteries alimentent une charge (h)."""
    nombre("La puissance de la charge", puissance_charge, 0, strict=True)
    return energie_utilisable(p, nb_batteries) / puissance_charge
