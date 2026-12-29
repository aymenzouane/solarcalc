"""Simulation d'illustration, heure par heure, de l'état de charge des batteries.

Ce n'est PAS une prévision réelle : le soleil suit une cloche simple
(sinus de 7 h à 19 h) et la consommation suit un profil choisi.

Modèle :
- capacité nominale C = nombre x V x Ah ; réserve = C x (1 - décharge max) ;
- la batterie ne descend jamais sous la réserve : ce qui manque est
  « non servi » (demande non satisfaite) ;
- la batterie ne dépasse pas 100 % : le surplus restant est « perdu » ;
- pertes : rendement de charge et de décharge = racine du rendement aller-retour.
"""

import math
from .batteries import verifier_parc, rendement_sens
from .verifications import nombre

# Profils de consommation : poids de chaque heure (0 à 23 h)
PROFILS = {
    "uniforme": [1] * 24,
    # plus de consommation le matin et le soir (hypothèse d'illustration)
    "matin_soir": [0.5] * 6 + [1.5, 2, 1.5] + [0.8] * 8 + [1.5, 2.5, 2.5, 2, 1.5] + [0.8, 0.5],
}


def profil_soleil(debut=7, fin=19):
    """Poids de production pour chaque heure (cloche sinus entre debut et fin)."""
    duree = fin - debut
    return [math.sin(math.pi * (h - debut + 0.5) / duree) if debut <= h < fin else 0
            for h in range(24)]


def simuler_journee(p, consommation_jour, production_jour, nb_batteries,
                    charge_initiale=1.0, profil="uniforme"):
    """Renvoie une liste de 24 dictionnaires par heure :
    heure, production, conso, charge_pct, non_servi (Wh), perdu (Wh), etat.
    etat : "ok", "réserve" (batterie à la réserve, demande non servie) ou "pleine".
    """
    if profil not in PROFILS:
        raise ValueError("Profil inconnu : " + str(profil))
    nombre("La consommation", consommation_jour, 0)
    nombre("La production", production_jour, 0)
    nombre("La charge initiale", charge_initiale, 0)
    if charge_initiale > 1:
        raise ValueError("La charge initiale doit être entre 0 et 1.")
    verifier_parc(p, nb_batteries)
    capacite = nb_batteries * p["tension_batterie"] * p["capacite_batterie"]   # Wh
    reserve = capacite * (1 - p["decharge_max"])
    eta = rendement_sens(p)
    soleil = profil_soleil()
    poids = PROFILS[profil]
    stock = capacite * charge_initiale
    resultats = []
    for h in range(24):
        prod = production_jour * soleil[h] / sum(soleil)
        conso = consommation_jour * poids[h] / sum(poids)
        bilan = prod - conso
        non_servi = 0.0
        perdu = 0.0
        etat = "ok"
        if bilan >= 0:
            place = capacite - stock                 # énergie que la batterie peut encore stocker
            stocke = min(bilan * eta, place)
            stock = stock + stocke
            perdu = bilan - stocke / eta             # surplus qui n'a pas pu être stocké
            if stock >= capacite - 1e-9:
                etat = "pleine"
        else:
            besoin = -bilan                          # énergie à fournir par la batterie
            disponible = max(stock - reserve, 0) * eta
            fourni = min(besoin, disponible)
            stock = stock - fourni / eta
            non_servi = besoin - fourni
            if non_servi > 1e-9:
                etat = "réserve"
        resultats.append({"heure": h, "production": prod, "conso": conso,
                          "charge_pct": stock / capacite * 100,
                          "non_servi": non_servi, "perdu": perdu, "etat": etat})
    return resultats


def resume_simulation(resultats):
    """Totaux de la journée : demande non servie, surplus perdu, charge mini et finale."""
    if not isinstance(resultats, list) or not resultats:
        raise ValueError("La simulation doit contenir au moins un résultat horaire.")
    conso = sum(r["conso"] for r in resultats)
    non_servi = sum(r["non_servi"] for r in resultats)
    return {
        "non_servi": non_servi,
        "perdu": sum(r["perdu"] for r in resultats),
        "charge_min": min(r["charge_pct"] for r in resultats),
        "charge_fin": resultats[-1]["charge_pct"],
        "couverture_pct": 100 if conso == 0 else (conso - non_servi) / conso * 100,
        "heures_non_servies": sum(1 for r in resultats if r["non_servi"] > 1e-9),
    }
