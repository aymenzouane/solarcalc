"""Production solaire : nombre de panneaux, production, saisons, toit, orientation."""

import math
from .config import ECLAIREMENT_STC
from .verifications import nombre, entier, pourcentage


def production_panneau_jour(p, heures_soleil):
    """Énergie produite par UN panneau en un jour (Wh) = P_crête x heures x rendement."""
    nombre("Les heures de soleil", heures_soleil, 0)
    return p["puissance_panneau"] * heures_soleil * p["rendement"]


def production_journaliere(p, nb_panneaux, heures_soleil, ombrage=0, nuages=0):
    """Énergie produite par jour (Wh), avec pertes d'ombre et de nuages (en %)."""
    entier("Le nombre de panneaux", nb_panneaux, 0)
    pourcentage("L'ombre", ombrage)
    pourcentage("Les nuages", nuages)
    brute = nb_panneaux * production_panneau_jour(p, heures_soleil)
    return brute * (1 - ombrage / 100) * (1 - nuages / 100)


def nombre_panneaux(p, consommation, heures_soleil=None):
    """Nombre de panneaux pour couvrir la consommation journalière (Wh)."""
    if heures_soleil is None:
        heures_soleil = p["heures_soleil"]
    nombre("La consommation", consommation, 0)
    if consommation == 0:
        return 0
    energie_panneau = production_panneau_jour(p, heures_soleil)
    if energie_panneau <= 0:
        raise ValueError("La production par panneau doit être positive pour dimensionner l'installation.")
    return math.ceil(consommation / energie_panneau)


def comparaison_saisons(p, consommation):
    """Nombre de panneaux en été, en moyenne et en hiver."""
    return {
        "ete": nombre_panneaux(p, consommation, p["heures_soleil_ete"]),
        "moyenne": nombre_panneaux(p, consommation, p["heures_soleil"]),
        "hiver": nombre_panneaux(p, consommation, p["heures_soleil_hiver"]),
    }


def surface_panneaux(p, nb_panneaux):
    """Surface occupée par les panneaux (m²)."""
    entier("Le nombre de panneaux", nb_panneaux, 0)
    return nb_panneaux * p["surface_panneau"]


def panneaux_sur_toit(p, surface_toit):
    """Nombre de panneaux qui tiennent sur une surface de toit (m²)."""
    nombre("La surface du toit", surface_toit, 0)
    return int(surface_toit // p["surface_panneau"])


def rendement_panneau(p):
    """Rendement d'un panneau (%) = P_crête / (1000 W/m² x surface)."""
    return p["puissance_panneau"] / (ECLAIREMENT_STC * p["surface_panneau"]) * 100


def orientation(p):
    """Orientation et inclinaison conseillées (règle simple, à vérifier)."""
    lat = abs(p["latitude"])
    return {
        "direction": "plein sud" if p["latitude"] >= 0 else "plein nord",
        "annee": round(lat),
        "hiver": round(min(lat + 15, 90)),
        "ete": round(max(lat - 15, 0)),
    }


def production_sur_annees(p, nb_panneaux, annees):
    """Production de chaque année (kWh) avec la dégradation des panneaux."""
    entier("La durée d'étude", annees, 1)
    premiere = production_journaliere(p, nb_panneaux, p["heures_soleil"]) * 365 / 1000
    taux = p["degradation_annuelle"] / 100
    return [premiere * (1 - taux) ** n for n in range(annees)]
