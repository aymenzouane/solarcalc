"""Interface en ligne de commande : toutes les saisies et tous les affichages.

Les calculs sont dans les autres modules ; ce fichier ne fait que demander
les valeurs à l'utilisateur et afficher les résultats.
"""

import math
from . import appareils as ap
from . import production as prod
from . import batteries as bat
from . import electrique as elec
from . import economie as eco
from . import simulation as sim
from . import fichiers
from .config import (PARAMETRES_DEFAUT, TENSIONS_SYSTEME, parametres_par_defaut,
                     verifier_parametre, erreur_valeur, erreur_tensions)

FICHIER_PROJET = "projet_solaire.json"
FICHIER_BILAN = "bilan_solaire.txt"


# ======================= Saisies =======================
def lire_nombre(message, signe=False):
    """Demande un nombre fini (positif, sauf si signe=True)."""
    while True:
        texte = input(message)
        try:
            valeur = float(texte.replace(",", "."))
        except ValueError:
            print("Erreur : tapez un nombre (ex : 150).")
            continue
        if not math.isfinite(valeur):
            print("Erreur : entrez un nombre fini.")
        elif valeur < 0 and not signe:
            print("Erreur : le nombre doit être positif.")
        else:
            return valeur


def lire_entier(message, minimum, maximum):
    """Demande un entier entre minimum et maximum."""
    while True:
        valeur = lire_nombre(message, signe=True)
        if valeur == int(valeur) and minimum <= valeur <= maximum:
            return int(valeur)
        print("Erreur : tapez un entier entre", minimum, "et", maximum, ".")


def lire_positif(message):
    """Demande un nombre strictement positif (ex : une surface)."""
    while True:
        valeur = lire_nombre(message)
        if valeur > 0:
            return valeur
        print("Erreur : la valeur doit être supérieure à 0.")


def lire_borne(message, minimum, maximum):
    """Demande un nombre entre minimum et maximum (bornes comprises)."""
    while True:
        valeur = lire_nombre(message, signe=(minimum < 0))
        if minimum <= valeur <= maximum:
            return valeur
        print("Erreur : la valeur doit être entre", minimum, "et", maximum, ".")


def lire_pourcentage(message):
    """Demande un pourcentage entre 0 et 100."""
    while True:
        valeur = lire_nombre(message)
        if valeur <= 100:
            return valeur
        print("Erreur : un pourcentage est entre 0 et 100.")


def lire_oui_non(message):
    """Renvoie True pour o/oui, False pour n/non."""
    while True:
        reponse = input(message).strip().lower()
        if reponse in ("o", "oui"):
            return True
        if reponse in ("n", "non"):
            return False
        print("Répondez o ou n.")


def lire_nom(message):
    """Demande un nom non vide."""
    nom = input(message).strip()
    while nom == "":
        print("Erreur : le nom ne peut pas être vide.")
        nom = input(message).strip()
    return nom


# ======================= Paramètres =======================
def afficher_parametres(p):
    """Affiche tous les paramètres avec leur unité et leur description."""
    print("\n--- Paramètres de calcul (hypothèses modifiables) ---")
    noms = list(PARAMETRES_DEFAUT.keys())
    for i, nom in enumerate(noms):
        unite = PARAMETRES_DEFAUT[nom][1]
        description = PARAMETRES_DEFAUT[nom][2]
        print(str(i + 1).rjust(2), "-", description, ":", p[nom], unite)


def modifier_parametres(p):
    """Montre les paramètres et permet d'en changer autant qu'on veut."""
    noms = list(PARAMETRES_DEFAUT.keys())
    while True:
        afficher_parametres(p)
        numero = lire_entier("Numéro à modifier (0 = terminé, " + str(len(noms) + 1)
                             + " = valeurs par défaut) : ", 0, len(noms) + 1)
        if numero == 0:
            return
        if numero == len(noms) + 1:
            p.update(parametres_par_defaut())
            print("Valeurs par défaut remises.")
            continue
        nom = noms[numero - 1]
        valeur = lire_nombre("Nouvelle valeur (" + PARAMETRES_DEFAUT[nom][1] + ") : ",
                             signe=(nom == "latitude"))
        erreur = erreur_valeur(nom, valeur)
        if erreur != "":
            print("Valeur refusée :", erreur)
            continue
        if verifier_parametre(p, nom, valeur) == "":
            p[nom] = valeur
            print("Modifié :", PARAMETRES_DEFAUT[nom][2], "=", valeur)
        else:
            changer_tensions(p, nom, valeur)


def changer_tensions(p, nom, valeur):
    """Une tension incompatible avec l'autre : propose de changer les deux ensemble."""
    autre = "tension_batterie" if nom == "tension_systeme" else "tension_systeme"
    print("Cette valeur ne va pas avec", PARAMETRES_DEFAUT[autre][2].lower(), "(",
          p[autre], "V ).")
    if not lire_oui_non("Changer aussi " + PARAMETRES_DEFAUT[autre][2].lower() + " ? (o/n) : "):
        print("Rien n'a été modifié.")
        return
    if autre == "tension_systeme":
        print("Tensions système possibles :", TENSIONS_SYSTEME, "V")
    nouvelle = lire_nombre("Nouvelle valeur (V) : ")
    essai = dict(p)
    essai[nom] = valeur
    essai[autre] = nouvelle
    erreur = erreur_valeur(autre, nouvelle) or erreur_tensions(essai["tension_systeme"],
                                                               essai["tension_batterie"])
    if erreur == "":
        p.update(essai)
        print("Modifié : système", p["tension_systeme"], "V, batterie", p["tension_batterie"], "V")
    else:
        print("Rien n'a été modifié :", erreur)


def revoir_parametres_avant_calcul(p):
    """Avant un calcul : montre les paramètres et propose de les changer."""
    afficher_parametres(p)
    if lire_oui_non("Voulez-vous modifier un paramètre avant le calcul ? (o/n) : "):
        modifier_parametres(p)


# ======================= Appareils =======================
def ajouter_appareils(liste):
    nom = lire_nom("\nNom de l'appareil (ou fin pour terminer) : ")
    while nom.lower() != "fin":
        puissance = lire_positif("Puissance (W) : ")
        heures = lire_borne("Heures d'utilisation par jour (0 à 24) : ", 0, 24)
        quantite = lire_entier("Nombre d'appareils identiques : ", 1, ap.QUANTITE_MAX)
        moteur = lire_oui_non("Appareil à moteur (frigo, clim, pompe...) ? (o/n) : ")
        try:
            liste.append(ap.creer_appareil(nom, puissance, heures, quantite, moteur))
            print("Appareil ajouté :", quantite, "x", nom)
        except ValueError as erreur:
            print("Appareil non ajouté :", erreur)
        nom = lire_nom("\nNom de l'appareil (ou fin pour terminer) : ")


def ajouter_appareil_courant(liste):
    print("\n--- Appareils courants (puissances indicatives) ---")
    for i, a in enumerate(ap.APPAREILS_COURANTS):
        print(i + 1, "-", a["nom"], ":", a["puissance"], "W,", a["heures"], "h/jour")
    numero = lire_entier("Numéro de l'appareil : ", 1, len(ap.APPAREILS_COURANTS))
    modele = ap.APPAREILS_COURANTS[numero - 1]
    quantite = lire_entier("Combien ? ", 1, ap.QUANTITE_MAX)
    liste.append(ap.creer_appareil(modele["nom"], modele["puissance"], modele["heures"],
                                   quantite, modele["moteur"]))
    print("Appareil ajouté :", quantite, "x", modele["nom"])


def afficher_appareils(liste):
    if len(liste) == 0:
        print("\nAucun appareil pour l'instant.")
        return
    print("\n--- Liste des appareils ---")
    for i, a in enumerate(liste):
        moteur = " (moteur)" if a["moteur"] else ""
        print(i + 1, "-", a["quantite"], "x", a["nom"] + moteur, ":", a["puissance"], "W x",
              a["heures"], "h =", round(ap.energie_appareil(a)), "Wh/jour")


def modifier_appareil(liste):
    if len(liste) == 0:
        print("\nAucun appareil à modifier.")
        return
    afficher_appareils(liste)
    numero = lire_entier("Numéro à modifier : ", 1, len(liste))
    ancien = liste[numero - 1]
    puissance = lire_positif("Nouvelle puissance (W) : ")
    heures = lire_borne("Nouvelles heures par jour (0 à 24) : ", 0, 24)
    quantite = lire_entier("Nouvelle quantité : ", 1, ap.QUANTITE_MAX)
    try:
        liste[numero - 1] = ap.creer_appareil(ancien["nom"], puissance, heures,
                                              quantite, ancien["moteur"])
        print("Appareil modifié :", ancien["nom"])
    except ValueError as erreur:
        print("Rien n'a été modifié :", erreur)


def supprimer_appareil(liste):
    if len(liste) == 0:
        print("\nAucun appareil à supprimer.")
        return
    afficher_appareils(liste)
    numero = lire_entier("Numéro à supprimer : ", 1, len(liste))
    print("Appareil supprimé :", liste.pop(numero - 1)["nom"])


def besoin_appareils(liste):
    if len(liste) == 0:
        print("\nAjoutez d'abord des appareils.")
        return False
    return True


def besoin_consommation(liste):
    """Vrai s'il y a des appareils ET une consommation supérieure à 0."""
    if not besoin_appareils(liste):
        return False
    if ap.consommation_journaliere(liste) == 0:
        print("\nConsommation nulle : mettez des heures d'utilisation à vos appareils.")
        return False
    return True


# ======================= Bilan =======================
def lignes_bilan(p, liste, jours, prix_panneau, prix_batterie, prix_onduleur):
    """Construit le texte du bilan (aucune saisie ici)."""
    if len(liste) == 0:
        return ["Aucun appareil : bilan impossible."]
    conso = ap.consommation_journaliere(liste)
    panneaux = prod.nombre_panneaux(p, conso)
    onduleur = elec.dimension_onduleur(p, liste)
    batt = bat.configuration_batteries(p, conso, jours)
    gros = ap.plus_gros_consommateur(liste)
    l = ["========== BILAN (pré-dimensionnement) ==========",
         "Consommation : " + str(round(conso)) + " Wh/jour = " + str(round(conso / 1000, 2))
         + " kWh/jour, " + str(round(conso * 30 / 1000, 1)) + " kWh/mois",
         "Niveau : " + ap.niveau_consommation(conso),
         "Plus gros consommateur : " + (gros["nom"] + " (" + str(round(ap.energie_appareil(gros)))
                                        + " Wh/jour)" if conso > 0 else "aucun (consommation nulle)"),
         "Panneaux de " + str(p["puissance_panneau"]) + " W : " + str(panneaux)
         + " (surface ≈ " + str(round(prod.surface_panneaux(p, panneaux), 1)) + " m²)",
         "Onduleur : au moins " + str(onduleur["continue"]) + " W en continu et "
         + str(onduleur["pointe"]) + " W en pointe (démarrage moteur)",
         "Régulateur : au moins " + str(elec.courant_regulateur(p, panneaux)) + " A côté batterie sous "
         + str(p["tension_systeme"]) + " V (vérifier aussi ses limites d'entrée PV, outil 5)"]
    if jours > 0 and conso > 0:
        l.append("Batteries " + str(p["tension_batterie"]) + " V / " + str(p["capacite_batterie"])
                 + " Ah : " + str(batt["total"]) + " = " + str(batt["branches"]) + " branche(s) de "
                 + str(batt["en_serie"]) + " en série (" + str(p["tension_systeme"]) + " V)")
        l.append("Énergie utilisable : " + str(round(batt["energie_utilisable"])) + " Wh pour "
                 + str(round(batt["energie_demandee"])) + " Wh demandés")
    elif jours > 0:
        l.append("Pas de batteries : la consommation est nulle.")
    else:
        l.append("Pas de batteries : électricité utilisée le jour seulement.")
    cout = eco.cout_materiel(panneaux, batt["total"], onduleur["continue"],
                             prix_panneau, prix_batterie, prix_onduleur)
    if cout > 0:
        l.append("Coût estimé du matériel principal : " + str(round(cout)) + " DA")
    l.append("Ceci est une estimation, pas une étude électrique vérifiée.")
    l.append("=================================================")
    return l


def bilan(p, liste):
    if not besoin_appareils(liste):
        return
    revoir_parametres_avant_calcul(p)
    jours = lire_nombre("\nNombre de jours d'autonomie (0 = sans batteries) : ")
    print("Prix du matériel (0 si vous ne savez pas) :")
    prix_panneau = lire_nombre("  Prix d'un panneau (DA) : ")
    prix_batterie = lire_nombre("  Prix d'une batterie (DA) : ")
    prix_onduleur = lire_nombre("  Prix de l'onduleur par kW (DA) : ")
    lignes = lignes_bilan(p, liste, jours, prix_panneau, prix_batterie, prix_onduleur)
    print()
    for ligne in lignes:
        print(ligne)
    if lire_oui_non("\nEnregistrer le bilan dans " + FICHIER_BILAN + " ? (o/n) : "):
        fichiers.ecrire_rapport(FICHIER_BILAN, lignes)
        print("Bilan enregistré.")


def saisons(p, liste):
    if not besoin_consommation(liste):
        return
    res = prod.comparaison_saisons(p, ap.consommation_journaliere(liste))
    print("\n--- Panneaux nécessaires selon la saison ---")
    print("Été (", p["heures_soleil_ete"], "h ) :", res["ete"])
    print("Moyenne (", p["heures_soleil"], "h ) :", res["moyenne"])
    print("Hiver (", p["heures_soleil_hiver"], "h ) :", res["hiver"])
    print("Conseil : dimensionner pour l'hiver, sinon il manquera de l'énergie.")


def rentabilite(p, liste):
    if not besoin_appareils(liste):
        return
    revoir_parametres_avant_calcul(p)
    conso_an = ap.consommation_journaliere(liste) * 365 / 1000
    if conso_an == 0:
        print("\nConsommation nulle : aucune économie possible. Mettez des heures à vos appareils.")
        return
    nb = lire_entier("\nNombre de panneaux installés : ", 0, 10000)
    annees = lire_entier("Durée d'étude (années, ex : 25) : ", 1, 40)
    cout = lire_nombre("Coût de l'installation (DA) : ")
    prix_kwh = lire_nombre("Prix de l'électricité (DA/kWh, voir votre facture) : ")
    hausse = lire_pourcentage("Hausse du prix de l'électricité par an (%) : ")
    entretien = lire_nombre("Entretien par an (DA) : ")
    cout_batt = lire_nombre("Coût d'un remplacement des batteries (DA, 0 si aucune) : ")
    vie_batt = 0
    if cout_batt > 0:
        vie_batt = lire_entier("Durée de vie des batteries (années) : ", 1, 40)
    facteur = lire_nombre("CO2 du réseau (kg/kWh, 0 si inconnu) : ")
    productions = prod.production_sur_annees(p, nb, annees)
    r = eco.bilan_economique(productions, conso_an, prix_kwh, hausse, cout,
                             entretien, cout_batt, vie_batt)
    print("\n--- Rentabilité sur", annees, "ans ---")
    print("Production la 1re année :", round(productions[0]), "kWh (consommation :", round(conso_an), "kWh)")
    print("Énergie solaire utilisée au total :", round(r["energie_totale"]), "kWh")
    if r["annee_retour"] is None:
        print("Installation pas remboursée en", annees, "ans.")
    else:
        print("Installation remboursée après", r["annee_retour"], "ans")
    print("Gain net à la fin :", round(r["gain_net"]), "DA")
    if r["lcoe"] is not None:
        print("Coût du kWh solaire (LCOE, sans actualisation) :", round(r["lcoe"], 2), "DA/kWh")
    if facteur > 0:
        print("CO2 évité au total :", round(eco.co2_evite(r["energie_totale"], facteur)), "kg")
    print("(surplus non vendu, pas d'actualisation : estimation simple)")


def sauvegarder(p, liste):
    fichiers.sauvegarder_projet(FICHIER_PROJET, liste, p)
    print("Projet enregistré dans", FICHIER_PROJET, "(", len(liste), "appareils + paramètres )")


def charger(p, liste):
    try:
        nouveaux, params, avertissements = fichiers.charger_projet(FICHIER_PROJET)
    except FileNotFoundError:
        print("\nPas de fichier", FICHIER_PROJET, ": sauvegardez d'abord un projet.")
        return
    except ValueError as erreur:
        print("\nFichier refusé :", erreur, "(rien n'a été modifié)")
        return
    for a in avertissements:
        print(a)
    liste[:] = nouveaux
    p.update(params)
    print("Projet chargé :", len(liste), "appareils.")


# ======================= Outils avancés =======================
def outil_pointe(p, liste):
    if not besoin_appareils(liste):
        return
    o = elec.dimension_onduleur(p, liste)
    a = ap.plus_puissant(liste)
    print("\nDemande si tout marche ensemble :", round(ap.puissance_totale(liste)), "W")
    print("Pointe avec démarrage du plus gros moteur :", o["pointe"], "W")
    print("Appareil le plus puissant :", a["nom"], "(", round(a["puissance"] * a["quantite"]), "W )")


def outil_cout_appareils(p, liste):
    if not besoin_consommation(liste):
        return
    prix = lire_nombre("\nPrix de l'électricité (DA/kWh) : ")
    for a in liste:
        kwh = ap.energie_appareil(a) / 1000
        print(a["nom"], ":", round(kwh * prix, 1), "DA/jour,", round(kwh * prix * 30), "DA/mois")


def outil_rendement(p, liste):
    print("\nRendement du panneau :", round(prod.rendement_panneau(p), 1), "%")


def lire_nb_batteries(p, message):
    """Demande un nombre de batteries qui forme des branches complètes."""
    while True:
        nb = lire_entier(message, 1, 1000)
        try:
            bat.verifier_parc(p, nb)
            return nb
        except ValueError as erreur:
            print("Erreur :", erreur)


def outil_batteries(p, liste):
    print("\nMontage :", bat.batteries_en_serie(p), "batterie(s) en série par branche (",
          p["tension_systeme"], "V )")
    nb = lire_nb_batteries(p, "Nombre de batteries : ")
    courant = lire_nombre("Courant de charge (A, 0 pour passer) : ")
    charge = lire_nombre("Puissance de la charge à alimenter (W, 0 pour passer) : ")
    depart = (1 - p["decharge_max"]) * 100
    if courant > 0:
        print("Recharge de", round(depart), "% à 100 % : environ",
              round(bat.temps_charge(p, nb, courant), 1), "h (courant constant, fin de charge plus lente)")
    if charge > 0:
        print("Énergie utilisable :", round(bat.energie_utilisable(p, nb)), "Wh")
        print("Autonomie avec", charge, "W :", round(bat.autonomie(p, nb, charge), 1), "h")


def outil_chaine(p, liste):
    print("\nValeurs de la fiche technique du panneau et du régulateur :")
    nb = lire_entier("Nombre de panneaux : ", 1, 10000)
    voc = lire_nombre("Voc d'un panneau (V) : ")
    isc = lire_nombre("Isc d'un panneau (A) : ")
    vmax = lire_nombre("Tension PV max du régulateur (V) : ")
    imax = lire_nombre("Courant PV max du régulateur (A) : ")
    try:
        r = elec.chaine_panneaux(p, nb, voc, isc, vmax, imax)
    except ValueError as erreur:
        print("Erreur :", erreur)
        return
    if "en_serie" in r:
        print("Montage :", r["branches"], "branche(s) de", r["en_serie"], "panneaux en série",
              "(", r["total"], "panneaux )")
        print("Tension par froid :", round(r["tension_froid"], 1), "V ; courant :", round(r["courant"], 1), "A")
    print("Compatible." if r["possible"] else "Problème : " + r["raison"])


def outil_cable(p, liste):
    longueur = lire_nombre("\nLongueur du câble, aller simple (m) : ")
    courant = lire_nombre("Courant (A) : ")
    tension = lire_nombre("Tension du circuit (V) : ")
    try:
        r = elec.section_cable(p, longueur, courant, tension)
    except ValueError as erreur:
        print("Erreur :", erreur)
        return
    print("Section minimale :", round(r["s_mini"], 2), "mm²")
    if r["s_choisie"] is None:
        print("Plus grand que 120 mm² : raccourcissez le câble, augmentez la tension")
        print("ou mettez plusieurs câbles en parallèle.")
    else:
        print("Section normalisée :", r["s_choisie"], "mm² ; chute :", round(r["chute_v"], 2),
              "V =", round(r["chute_pct"], 2), "%")
    print("Attention : vérifiez aussi le courant max du câble (fabricant, pose, température).")


def outil_orientation(p, liste):
    o = prod.orientation(p)
    print("\nOrientation :", o["direction"], "; inclinaison toute l'année ≈", o["annee"], "°")
    print("Règle simple : hiver ≈", o["hiver"], "°, été ≈", o["ete"], "°")


def outil_toit(p, liste):
    surface = lire_positif("\nSurface utile du toit (m²) : ")
    nb = prod.panneaux_sur_toit(p, surface)
    print("Panneaux possibles :", nb, "soit", round(nb * p["puissance_panneau"]), "W")


def outil_surplus(p, liste):
    if not besoin_consommation(liste):
        return
    conso = ap.consommation_journaliere(liste)
    nb = lire_entier("\nNombre de panneaux : ", 0, 10000)
    ombre = lire_pourcentage("Pertes dues à l'ombre (%) : ")
    nuages = lire_pourcentage("Baisse due aux nuages (%) : ")
    production = prod.production_journaliere(p, nb, p["heures_soleil"], ombre, nuages)
    print("\nProduction :", round(production), "Wh/jour ; consommation :", round(conso), "Wh/jour")
    if production >= conso:
        print("Surplus :", round(production - conso), "Wh/jour")
    else:
        print("Déficit :", round(conso - production), "Wh/jour")
    print("Couverture solaire (bilan journalier) :", round(min(production / conso, 1) * 100, 1), "%")


def outil_groupe(p, liste):
    if besoin_appareils(liste):
        print("\nGroupe électrogène : au moins", elec.puissance_groupe(p, liste), "W (pointe de démarrage)")


def outil_verifier(p, liste):
    if not besoin_appareils(liste):
        return
    remarques = elec.verifier_configuration(p, liste)
    print("\n--- Vérification ---")
    print("Configuration cohérente." if not remarques else "\n".join(remarques))


def outil_graphique(p, liste):
    if not besoin_consommation(liste):
        return
    total = ap.consommation_journaliere(liste)
    print("\n--- Part de chaque appareil ---")
    for a in liste:
        part = ap.energie_appareil(a) / total * 100
        print(a["nom"][:15].ljust(15), "#" * int(part / 2), round(part, 1), "%")


def outil_simulation(p, liste):
    if not besoin_appareils(liste):
        return
    nb_p = lire_entier("\nNombre de panneaux : ", 0, 10000)
    nb_b = lire_nb_batteries(p, "Nombre de batteries : ")
    charge = lire_pourcentage("Charge des batteries à minuit (%) : ")
    soir = lire_oui_non("Profil matin + soir (o) ou consommation régulière (n) ? : ")
    resultats = sim.simuler_journee(p, ap.consommation_journaliere(liste),
                                    prod.production_journaliere(p, nb_p, p["heures_soleil"]),
                                    nb_b, charge / 100, "matin_soir" if soir else "uniforme")
    print("\nSimulation d'illustration, pas une prévision réelle.")
    print("Heure  Production  Conso   Batterie")
    for r in resultats:
        alerte = ""
        if r["non_servi"] > 0.5:
            alerte = "  <- réserve : " + str(round(r["non_servi"])) + " Wh non servis"
        elif r["perdu"] > 0.5:
            alerte = "  <- pleine : " + str(round(r["perdu"])) + " Wh perdus"
        print(str(r["heure"]).rjust(3), "h", str(round(r["production"])).rjust(9),
              str(round(r["conso"])).rjust(7), str(round(r["charge_pct"])).rjust(6), "%" + alerte)
    res = sim.resume_simulation(resultats)
    print("\nRéserve : la batterie ne descend pas sous", round((1 - p["decharge_max"]) * 100), "%")
    print("Demande non servie :", round(res["non_servi"]), "Wh (", res["heures_non_servies"], "h )")
    print("Surplus perdu (batterie pleine) :", round(res["perdu"]), "Wh")
    print("Couverture de la demande :", round(res["couverture_pct"], 1), "%")
    print("Charge mini :", round(res["charge_min"]), "% ; charge à 23 h :", round(res["charge_fin"]), "%")


OUTILS = [
    ["Demande de pointe", outil_pointe],
    ["Coût de chaque appareil", outil_cout_appareils],
    ["Rendement d'un panneau", outil_rendement],
    ["Temps de charge / autonomie batteries", outil_batteries],
    ["Montage des panneaux (compatibilité régulateur)", outil_chaine],
    ["Section de câble et chute de tension", outil_cable],
    ["Orientation et inclinaison", outil_orientation],
    ["Capacité du toit", outil_toit],
    ["Surplus / déficit (ombre, nuages)", outil_surplus],
    ["Groupe électrogène de secours", outil_groupe],
    ["Vérifier la configuration", outil_verifier],
    ["Graphique de consommation", outil_graphique],
    ["Simulation d'une journée (batterie)", outil_simulation],
]


def outils_avances(p, liste):
    while True:
        print("\n--- Outils avancés ---")
        for i, (titre, _) in enumerate(OUTILS):
            print(str(i + 1) + ".", titre)
        print("0. Retour")
        choix = lire_entier("Votre choix : ", 0, len(OUTILS))
        if choix == 0:
            return
        executer(OUTILS[choix - 1][1], p, liste)


# ======================= Menu principal =======================
MENU = [
    ["Ajouter des appareils", lambda p, l: ajouter_appareils(l)],
    ["Ajouter un appareil courant (liste)", lambda p, l: ajouter_appareil_courant(l)],
    ["Afficher les appareils", lambda p, l: afficher_appareils(l)],
    ["Modifier un appareil", lambda p, l: modifier_appareil(l)],
    ["Supprimer un appareil", lambda p, l: supprimer_appareil(l)],
    ["Voir / modifier les paramètres", lambda p, l: modifier_parametres(p)],
    ["Calculer le bilan solaire", bilan],
    ["Comparer été / hiver", saisons],
    ["Rentabilité (retour, LCOE, CO2)", rentabilite],
    ["Sauvegarder le projet", sauvegarder],
    ["Charger le projet", charger],
    ["Outils avancés (13 calculs)", outils_avances],
]


def executer(fonction, p, liste):
    """Lance une option ; une valeur impossible affiche un message au lieu d'arrêter le programme."""
    try:
        fonction(p, liste)
    except ValueError as erreur:
        print("Calcul impossible :", erreur)


def main():
    """Lance le programme ; Ctrl+C ou fin de saisie le ferment proprement."""
    try:
        boucle_principale()
    except (KeyboardInterrupt, EOFError):
        print("\nProgramme arrêté. Au revoir !")


def boucle_principale():
    p = parametres_par_defaut()
    liste = []
    print("=== SolarCalc : calculateur d'installation solaire ===")
    print("Voici les hypothèses de calcul utilisées par défaut.")
    revoir_parametres_avant_calcul(p)
    while True:
        print()
        for i, (titre, _) in enumerate(MENU):
            print(str(i + 1) + ".", titre)
        print(str(len(MENU) + 1) + ". Quitter")
        choix = lire_entier("Votre choix : ", 1, len(MENU) + 1)
        if choix == len(MENU) + 1:
            print("Au revoir !")
            return
        executer(MENU[choix - 1][1], p, liste)
