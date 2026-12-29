"""Petites fonctions de vérification partagées par les modules de calcul."""

from .config import est_nombre


def nombre(nom, valeur, minimum=None, strict=False):
    """Vérifie qu'une entrée est un nombre fini (>= minimum, ou > minimum si strict).

    Lève ValueError avec un message clair sinon. Renvoie la valeur.
    """
    if not est_nombre(valeur):
        raise ValueError(nom + " doit être un nombre fini.")
    if minimum is not None:
        if strict and valeur <= minimum:
            raise ValueError(nom + " doit être supérieur à " + str(minimum) + ".")
        if not strict and valeur < minimum:
            raise ValueError(nom + " doit être supérieur ou égal à " + str(minimum) + ".")
    return valeur


def entier(nom, valeur, minimum=0):
    """Vérifie qu'une entrée est un entier >= minimum."""
    if isinstance(valeur, bool) or not isinstance(valeur, int) or valeur < minimum:
        raise ValueError(nom + " doit être un entier supérieur ou égal à " + str(minimum) + ".")
    return valeur


def pourcentage(nom, valeur):
    """Vérifie qu'une entrée est un pourcentage entre 0 et 100."""
    nombre(nom, valeur, 0)
    if valeur > 100:
        raise ValueError(nom + " doit être entre 0 et 100 %.")
    return valeur
