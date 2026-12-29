"""Électricité : onduleur, régulateur, chaînes de panneaux, câbles, groupe."""

import math
from .config import RHO_CUIVRE, SECTIONS_NORMALISEES
from .appareils import puissance_totale
from .verifications import nombre, entier


def dimension_onduleur(p, appareils):
    """Puissance continue et pointe au démarrage que l'onduleur doit supporter (W).

    continue = somme des puissances x marge
    pointe   = somme des puissances + (facteur de démarrage - 1) x plus gros moteur
    (on suppose qu'un seul moteur démarre à la fois)
    """
    continue_w = math.ceil(puissance_totale(appareils) * p["marge_onduleur"])
    moteurs = [a["puissance"] for a in appareils if a["moteur"]]
    pointe = puissance_totale(appareils)
    if moteurs:
        pointe = pointe + (p["facteur_demarrage"] - 1) * max(moteurs)
    return {"continue": continue_w, "pointe": math.ceil(pointe)}


def courant_regulateur(p, nb_panneaux):
    """Courant de sortie du régulateur côté batterie (A).

    I = P_panneaux / V_système x marge. On utilise la tension nominale :
    c'est un choix prudent (la tension de charge réelle est un peu plus haute).
    """
    entier("Le nombre de panneaux", nb_panneaux, 0)
    courant = nb_panneaux * p["puissance_panneau"] / p["tension_systeme"]
    return math.ceil(courant * p["marge_regulateur"])


def chaine_panneaux(p, nb_panneaux, voc, isc, v_max_regulateur, i_max_regulateur):
    """Montage des panneaux en série/parallèle compatible avec l'entrée du régulateur.

    voc, isc : tension à vide et courant de court-circuit d'un panneau (fiche technique).
    Panneaux en série max = Vmax régulateur / (Voc x facteur froid).
    """
    entier("Le nombre de panneaux", nb_panneaux, 1)
    for nom, valeur in (("Voc", voc), ("Isc", isc), ("La tension max du régulateur", v_max_regulateur),
                        ("Le courant max du régulateur", i_max_regulateur)):
        nombre(nom, valeur, 0, strict=True)
    serie_max = int(v_max_regulateur // (voc * p["facteur_froid"]))
    if serie_max < 1:
        return {"possible": False, "raison": "Un seul panneau dépasse déjà la tension d'entrée."}
    en_serie = min(serie_max, nb_panneaux)
    branches = math.ceil(nb_panneaux / en_serie)
    courant = branches * isc
    tension = en_serie * voc * p["facteur_froid"]
    resultat = {"en_serie": en_serie, "branches": branches, "total": en_serie * branches,
                "tension_froid": tension, "courant": courant, "possible": True, "raison": ""}
    if courant > i_max_regulateur:
        resultat["possible"] = False
        resultat["raison"] = "Courant trop fort pour l'entrée du régulateur : prenez-en un plus gros ou deux."
    return resultat


def section_cable(p, longueur, courant, tension):
    """Section de câble cuivre pour respecter la chute de tension max.

    S = rho x 2L x I / dU   (2L : aller + retour)
    Renvoie la section calculée, la section normalisée (None si > 120 mm²)
    et la chute de tension obtenue. Ne vérifie PAS l'échauffement du câble.
    """
    nombre("La longueur", longueur, 0, strict=True)
    nombre("Le courant", courant, 0, strict=True)
    nombre("La tension", tension, 0, strict=True)
    chute_admise = tension * p["chute_tension_max"] / 100
    s_mini = RHO_CUIVRE * 2 * longueur * courant / chute_admise
    s_choisie = None
    for s in SECTIONS_NORMALISEES:
        if s >= s_mini:
            s_choisie = s
            break
    resultat = {"s_mini": s_mini, "s_choisie": s_choisie, "chute_v": None, "chute_pct": None}
    if s_choisie is not None:
        chute = RHO_CUIVRE * 2 * longueur * courant / s_choisie
        resultat["chute_v"] = chute
        resultat["chute_pct"] = chute / tension * 100
    return resultat


def puissance_groupe(p, appareils):
    """Groupe électrogène de secours : au moins la pointe de démarrage (W)."""
    return dimension_onduleur(p, appareils)["pointe"]


def verifier_configuration(p, appareils):
    """Liste de remarques de compatibilité (liste vide = configuration cohérente)."""
    remarques = []
    if p["tension_systeme"] % p["tension_batterie"] != 0:
        remarques.append("La tension système doit être un multiple de la tension batterie.")
    if puissance_totale(appareils) > 3000 and p["tension_systeme"] == 12:
        remarques.append("Au-dessus de 3 kW, passez en 24 ou 48 V (courant plus faible).")
    if p["decharge_max"] > 0.8:
        remarques.append("Décharge très profonde : vérifiez que vos batteries le permettent (ex : lithium).")
    if p["rendement"] > 0.9:
        remarques.append("Rendement global très optimiste (> 90 %).")
    return remarques
