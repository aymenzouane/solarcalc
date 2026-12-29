"""Sauvegarde et chargement d'un projet (appareils + paramètres) en JSON."""

import json
from .appareils import creer_appareil
from .config import valider_parametres, erreurs_configuration

VERSION_FICHIER = 1


def sauvegarder_projet(chemin, appareils, parametres):
    """Écrit un projet JSON après validation, sans autoriser NaN/Infinity."""
    erreurs = erreurs_configuration(parametres)
    if erreurs:
        raise ValueError("Configuration invalide : " + "; ".join(erreurs))
    if not isinstance(appareils, list):
        raise ValueError("La liste des appareils est invalide.")
    appareils_valides = []
    for appareil in appareils:
        if not isinstance(appareil, dict):
            raise ValueError("Chaque appareil doit être un dictionnaire.")
        try:
            appareils_valides.append(creer_appareil(
                appareil["nom"], appareil["puissance"], appareil["heures"],
                appareil.get("quantite", 1), appareil.get("moteur", False)
            ))
        except (KeyError, TypeError, ValueError) as erreur:
            raise ValueError("Appareil invalide : " + str(erreur)) from erreur
    donnees = {"version": VERSION_FICHIER, "parametres": parametres,
               "appareils": appareils_valides}
    try:
        with open(chemin, "w", encoding="utf-8") as fichier:
            json.dump(donnees, fichier, ensure_ascii=False, indent=2, allow_nan=False)
    except (TypeError, ValueError) as erreur:
        raise ValueError("Le projet contient une valeur qui ne peut pas être enregistrée.") from erreur


def charger_projet(chemin):
    """Lit un projet JSON. Renvoie (appareils, paramètres, avertissements).

    Les appareils invalides sont ignorés avec avertissement. Les versions de
    fichier inconnues sont refusées pour éviter une interprétation silencieuse.
    """
    try:
        with open(chemin, "r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("Fichier JSON mal écrit.")
    if not isinstance(donnees, dict) or not isinstance(donnees.get("appareils"), list):
        raise ValueError("Ce fichier n'est pas un projet du calculateur.")
    version = donnees.get("version", VERSION_FICHIER)
    if isinstance(version, bool) or version != VERSION_FICHIER:
        raise ValueError("Version de projet non prise en charge : " + str(version))
    parametres, avertissements = valider_parametres(donnees.get("parametres", {}))
    appareils = []
    for brut in donnees["appareils"]:
        try:
            if not isinstance(brut, dict):
                raise ValueError("ligne qui n'est pas un appareil")
            appareils.append(creer_appareil(brut["nom"], brut["puissance"], brut["heures"],
                                            brut.get("quantite", 1), brut.get("moteur", False)))
        except (ValueError, KeyError, TypeError) as erreur:
            avertissements.append("Appareil ignoré : " + str(erreur))
    return appareils, parametres, avertissements


def ecrire_rapport(chemin, lignes):
    """Écrit un bilan texte."""
    with open(chemin, "w", encoding="utf-8") as fichier:
        for ligne in lignes:
            fichier.write(ligne + "\n")
