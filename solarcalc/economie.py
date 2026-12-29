"""Économie : coût, facture évitée, retour sur investissement, LCOE, CO2."""

from .verifications import nombre, entier


def cout_materiel(nb_panneaux, nb_batteries, puissance_onduleur_w,
                  prix_panneau, prix_batterie, prix_onduleur_kw):
    """Coût du matériel principal (DA)."""
    entier("Le nombre de panneaux", nb_panneaux, 0)
    entier("Le nombre de batteries", nb_batteries, 0)
    for nom, valeur in (("La puissance de l'onduleur", puissance_onduleur_w),
                        ("Le prix d'un panneau", prix_panneau), ("Le prix d'une batterie", prix_batterie),
                        ("Le prix de l'onduleur", prix_onduleur_kw)):
        nombre(nom, valeur, 0)
    return (nb_panneaux * prix_panneau + nb_batteries * prix_batterie
            + puissance_onduleur_w / 1000 * prix_onduleur_kw)


def energie_utile_an(production_kwh, consommation_kwh):
    """Énergie solaire réellement utilisée (kWh) : le surplus n'est pas compté."""
    return min(production_kwh, consommation_kwh)


def bilan_economique(productions_kwh, consommation_kwh_an, prix_kwh, hausse_prix_pct,
                     cout_initial, entretien_an=0, cout_batteries=0, duree_vie_batteries=0):
    """Calcul année par année sur toute la durée de productions_kwh.

    productions_kwh : production de chaque année (kWh), avec dégradation.
    Renvoie l'année de retour (None si jamais), l'économie totale, le coût total
    et le LCOE (coût total / énergie utilisée, sans actualisation).
    """
    if len(productions_kwh) == 0:
        raise ValueError("Il faut au moins une année de production.")
    for production in productions_kwh:
        nombre("La production annuelle", production, 0)
    nombre("La consommation annuelle", consommation_kwh_an, 0)
    nombre("Le prix du kWh", prix_kwh, 0)
    nombre("La hausse du prix", hausse_prix_pct, -100, strict=True)
    nombre("Le coût initial", cout_initial, 0)
    nombre("L'entretien", entretien_an, 0)
    nombre("Le coût des batteries", cout_batteries, 0)
    entier("La durée de vie des batteries", duree_vie_batteries, 0)
    cumul = -cout_initial
    cout_total = cout_initial
    energie_totale = 0
    annee_retour = None
    for n, production in enumerate(productions_kwh):
        annee = n + 1
        utile = energie_utile_an(production, consommation_kwh_an)
        economie = utile * prix_kwh * (1 + hausse_prix_pct / 100) ** n
        depense = entretien_an
        if duree_vie_batteries > 0 and annee % duree_vie_batteries == 0 and annee < len(productions_kwh):
            depense = depense + cout_batteries
        cumul = cumul + economie - depense
        cout_total = cout_total + depense
        energie_totale = energie_totale + utile
        if annee_retour is None and cumul >= 0:
            annee_retour = annee
    lcoe = cout_total / energie_totale if energie_totale > 0 else None
    return {"annee_retour": annee_retour, "gain_net": cumul,
            "cout_total": cout_total, "energie_totale": energie_totale, "lcoe": lcoe}


def co2_evite(energie_kwh, facteur_kg_par_kwh):
    """CO2 évité (kg) = énergie solaire utilisée x facteur du réseau."""
    nombre("L'énergie", energie_kwh, 0)
    nombre("Le facteur CO2", facteur_kg_par_kwh, 0)
    return energie_kwh * facteur_kg_par_kwh
