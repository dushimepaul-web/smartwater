def serialiser_valeur(valeur):
    capteur = valeur.get('capteur')
    return {
        'code': valeur['code'],
        'nom': valeur['nom'],
        'unite': valeur['unite'],
        'icone': valeur['icone'],
        'valeur': valeur['valeur'],
        'etat': valeur['etat'],
        'capteur_id': capteur.pk if capteur else None,
    }


def serialiser_module(entree):
    module = entree['module']
    return {
        'code': module.code,
        'nom': module.nom,
        'icone': module.icone,
        'couleur': module.couleur,
        'etat': entree['etat'],
        'nb_capteurs': entree['nb_capteurs'],
        'nb_actifs': entree['nb_actifs'],
        'nb_pannes': entree['nb_pannes'],
        'nb_alertes': entree['alertes'],
        'valeurs': [serialiser_valeur(v) for v in entree['valeurs']],
    }
