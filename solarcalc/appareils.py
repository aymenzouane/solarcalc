"""Appareils électriques : création, vérification et totaux.

Un appareil est un dictionnaire :
    {"nom": str, "puissance": W, "heures": h/jour, "quantite": int, "moteur": bool}
"moteur" = True pour les appareils à moteur (frigo, clim...) qui ont une
pointe de courant au démarrage.
"""

import math

QUANTITE_MAX = 100

# Exemples d'appareils courants. Les puissances sont des ordres de grandeur :
# lisez la plaque signalétique de vos appareils.
APPAREILS_COURANTS = [
    {"nom": "Lampe LED", "puissance": 10, "heures": 6, "moteur": False},
    {"nom": "Réfrigérateur", "puissance": 150, "heures": 10, "moteur": True},
    {"nom": "Télévision", "puissance": 100, "heures": 4, "moteur": False},
    {"nom": "Ordinateur portable", "puissance": 60, "heures": 5, "moteur": False},
    {"nom": "Ventilateur", "puissance": 50, "heures": 8, "moteur": True},
    {"nom": "Climatiseur", "puissance": 1200, "heures": 6, "moteur": True},
    {"nom": "Machine à laver", "puissance": 500, "heures": 1, "moteur": True},
]


def erreur_appareil(nom, puissance, heures, quantite):
    """Renvoie "" si l'appareil est valable, sinon la raison du refus."""
    if not isinstance(nom, str) or nom.strip() == "":
        return "Le nom ne peut pas être vide."
    for valeur in (puissance, heures):
        if not isinstance(valeur, (int, float)) or not math.isfinite(valeur):
            return "Puissance et heures doivent être des nombres finis."
    if puissance <= 0:
        return "La puissance doit être supérieure à 0."
    if heures < 0 or heures > 24:
        return "Les heures doivent être entre 0 et 24."
    if not isinstance(quantite, int) or quantite < 1 or quantite > QUANTITE_MAX:
        return "La quantité doit être un entier entre 1 et " + str(QUANTITE_MAX) + "."
    return ""


def creer_appareil(nom, puissance, heures, quantite=1, moteur=False):
    """Crée un appareil vérifié. Lève ValueError si une valeur est impossible."""
    erreur = erreur_appareil(nom, puissance, heures, quantite)
    if erreur != "":
        raise ValueError(erreur)
    return {"nom": nom.strip(), "puissance": float(puissance), "heures": float(heures),
            "quantite": quantite, "moteur": bool(moteur)}


def energie_appareil(appareil):
    """Énergie consommée par jour par un appareil (Wh)."""
    return appareil["puissance"] * appareil["heures"] * appareil["quantite"]


def consommation_journaliere(appareils):
    """Énergie totale consommée par jour (Wh)."""
    return sum(energie_appareil(a) for a in appareils)


def puissance_totale(appareils):
    """Puissance si tous les appareils marchent en même temps (W)."""
    return sum(a["puissance"] * a["quantite"] for a in appareils)


def plus_gros_consommateur(appareils):
    """Appareil qui consomme le plus d'énergie par jour (None si la liste est vide)."""
    if len(appareils) == 0:
        return None
    return max(appareils, key=energie_appareil)


def plus_puissant(appareils):
    """Appareil qui demande le plus de puissance (None si la liste est vide)."""
    if len(appareils) == 0:
        return None
    return max(appareils, key=lambda a: a["puissance"] * a["quantite"])


def niveau_consommation(consommation):
    """Avis simple sur la consommation journalière (seuils choisis pour ce programme)."""
    if consommation == 0:
        return "nulle : aucun appareil n'est utilisé (heures = 0)."
    if consommation < 3000:
        return "faible : une petite installation suffit."
    elif consommation < 8000:
        return "moyenne : installation standard pour une maison."
    else:
        return "élevée : pensez à réduire les gros consommateurs."
