"""Paramètres de calcul, limites et constantes physiques.

Toutes les valeurs par défaut sont des HYPOTHÈSES de départ (voir
docs/hypotheses.md). L'utilisateur les voit au démarrage et peut les modifier.
"""

import math

# Constantes physiques (valeurs de référence)
RHO_CUIVRE = 0.0175       # résistivité du cuivre (ohm.mm²/m), valeur usuelle vers 20-25 °C
ECLAIREMENT_STC = 1000    # éclairement des conditions standard de test (W/m²)
SECTIONS_NORMALISEES = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120]   # mm²
TENSIONS_SYSTEME = [12, 24, 48]                                          # V
TENSIONS_BATTERIE = [2, 6, 12, 24, 48]                                   # V (tensions nominales usuelles)

# Paramètres par défaut : nom -> [valeur, unité, description]
PARAMETRES_DEFAUT = {
    "heures_soleil": [5, "h/j", "Heures de plein soleil par jour (moyenne annuelle)"],
    "heures_soleil_ete": [7, "h/j", "Heures de plein soleil en été"],
    "heures_soleil_hiver": [4, "h/j", "Heures de plein soleil en hiver"],
    "puissance_panneau": [400, "W", "Puissance crête d'un panneau"],
    "surface_panneau": [2.0, "m²", "Surface d'un panneau"],
    "rendement": [0.8, "-", "Rendement global du système (câbles, onduleur, poussière)"],
    "tension_batterie": [12, "V", "Tension d'une batterie"],
    "capacite_batterie": [200, "Ah", "Capacité d'une batterie"],
    "decharge_max": [0.5, "-", "Profondeur de décharge maximale (0,5 = 50 %)"],
    "rendement_batterie": [0.9, "-", "Rendement aller-retour de la batterie (charge puis décharge)"],
    "tension_systeme": [12, "V", "Tension du parc de batteries (12, 24 ou 48 V)"],
    "marge_onduleur": [1.25, "-", "Marge de sécurité sur la puissance continue de l'onduleur"],
    "facteur_demarrage": [3, "-", "Pointe au démarrage d'un moteur (x puissance nominale)"],
    "marge_regulateur": [1.25, "-", "Marge de sécurité sur le courant du régulateur"],
    "facteur_froid": [1.15, "-", "Hausse de la tension Voc par temps froid"],
    "chute_tension_max": [3, "%", "Chute de tension maximale admise dans un câble"],
    "latitude": [36.7, "°", "Latitude du lieu (Alger ≈ 36,7 ; sud = négatif)"],
    "degradation_annuelle": [0.5, "%/an", "Baisse de production des panneaux par an"],
}

# Limites de saisie : [minimum, maximum]. Ce sont des choix du programme
# pour éviter les fautes de frappe, PAS des normes.
LIMITES = {
    "heures_soleil": [0.5, 12], "heures_soleil_ete": [0.5, 12], "heures_soleil_hiver": [0.5, 12],
    "puissance_panneau": [10, 1000], "surface_panneau": [0.1, 5],
    "rendement": [0.3, 1], "tension_batterie": [2, 48], "capacite_batterie": [1, 2000],
    "decharge_max": [0.1, 1], "rendement_batterie": [0.5, 1],
    "tension_systeme": [12, 48], "marge_onduleur": [1, 3], "facteur_demarrage": [1, 8],
    "marge_regulateur": [1, 2], "facteur_froid": [1, 1.5], "chute_tension_max": [0.5, 10],
    "latitude": [-90, 90], "degradation_annuelle": [0, 5],
}


def parametres_par_defaut():
    """Renvoie un nouveau dictionnaire {nom: valeur} avec les valeurs par défaut."""
    return {nom: info[0] for nom, info in PARAMETRES_DEFAUT.items()}


def est_nombre(valeur):
    """True si valeur est un nombre réel fini (les booléens sont refusés)."""
    return (isinstance(valeur, (int, float)) and not isinstance(valeur, bool)
            and math.isfinite(valeur))


def erreur_valeur(nom, valeur):
    """Vérifie une valeur seule (type, limites, liste). Renvoie "" ou le message d'erreur."""
    if nom not in LIMITES:
        return "Paramètre inconnu : " + nom
    if not est_nombre(valeur):
        return "La valeur doit être un nombre fini."
    mini, maxi = LIMITES[nom]
    if valeur < mini or valeur > maxi:
        return nom + " doit être entre " + str(mini) + " et " + str(maxi) + "."
    if nom == "tension_systeme" and valeur not in TENSIONS_SYSTEME:
        return "La tension du système doit être 12, 24 ou 48 V."
    if nom == "tension_batterie" and valeur not in TENSIONS_BATTERIE:
        return "La tension d'une batterie doit être 2, 6, 12, 24 ou 48 V."
    return ""


def erreur_tensions(tension_systeme, tension_batterie):
    """Vérifie que la tension système est un multiple de la tension batterie."""
    if tension_systeme % tension_batterie != 0:
        return ("La tension du système (" + str(tension_systeme) + " V) doit être un multiple "
                "de la tension batterie (" + str(tension_batterie) + " V).")
    return ""


def verifier_parametre(parametres, nom, valeur):
    """Vérifie un changement d'UN paramètre dans une configuration complète.

    Renvoie "" si la configuration obtenue est cohérente, sinon le message d'erreur.
    """
    erreur = erreur_valeur(nom, valeur)
    if erreur != "":
        return erreur
    essai = dict(parametres)
    essai[nom] = valeur
    return erreur_tensions(essai["tension_systeme"], essai["tension_batterie"])


def erreurs_configuration(parametres):
    """Vérifie une configuration complète. Renvoie la liste des erreurs (vide = valable)."""
    erreurs = []
    for nom in PARAMETRES_DEFAUT:
        if nom not in parametres:
            erreurs.append("Paramètre manquant : " + nom)
            continue
        erreur = erreur_valeur(nom, parametres[nom])
        if erreur != "":
            erreurs.append(erreur)
    if not erreurs:
        erreur = erreur_tensions(parametres["tension_systeme"], parametres["tension_batterie"])
        if erreur != "":
            erreurs.append(erreur)
    return erreurs


def valider_parametres(brut):
    """Construit une configuration complète et cohérente à partir d'un dictionnaire lu.

    1) on part des valeurs par défaut ;
    2) chaque valeur lue est vérifiée SEULE (l'ordre des lignes ne compte plus) ;
    3) on vérifie ensuite la cohérence des tensions sur l'ensemble.
    Si les deux tensions lues sont incompatibles, on remet les deux par défaut.
    Renvoie (parametres, avertissements).
    """
    parametres = parametres_par_defaut()
    avertissements = []
    if not isinstance(brut, dict):
        return parametres, ["Bloc « parametres » illisible : valeurs par défaut utilisées."]
    for nom, valeur in brut.items():
        erreur = erreur_valeur(nom, valeur)
        if erreur == "":
            parametres[nom] = valeur
        else:
            avertissements.append("Paramètre ignoré (" + str(nom) + ") : " + erreur)
    erreur = erreur_tensions(parametres["tension_systeme"], parametres["tension_batterie"])
    if erreur != "":
        defaut = parametres_par_defaut()
        parametres["tension_systeme"] = defaut["tension_systeme"]
        parametres["tension_batterie"] = defaut["tension_batterie"]
        avertissements.append(erreur + " Tensions remises par défaut ("
                              + str(defaut["tension_systeme"]) + " V / "
                              + str(defaut["tension_batterie"]) + " V).")
    return parametres, avertissements
