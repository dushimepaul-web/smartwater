EFFETS_SYSTEME = {
    'normal': {
        'facteurs': {},
        'offsets': {},
        'volatilite': 1.0,
        'pluie': 0.0,
        'vent': 0.0,
        'message': 'Conditions environnementales normales',
    },
    'pollution_air': {
        'facteurs': {'pm25': 2.2, 'pm10': 2.0},
        'offsets': {'pm25': 45, 'pm10': 70, 'co2': 650, 'ozone': 70},
        'volatilite': 1.4,
        'pluie': 0.0,
        'vent': -4.0,
        'api_simules': ['pm25', 'pm10', 'aqi', 'co2', 'ozone'],
        'message': 'Pic de pollution de l\'air simulé',
    },
    'fortes_pluies': {
        'facteurs': {},
        'offsets': {'niveau_eau': 25, 'volume_eau': 350, 'distance_eau': -30,
                    'pression': -9, 'humidite_ext': 18, 'temperature_ext': -4, 'turbidite': 12},
        'volatilite': 1.2,
        'pluie': 22.0,
        'vent': 14.0,
        'api_simules': ['pluie', 'pression', 'humidite_ext', 'temperature_ext', 'vent'],
        'message': 'Fortes pluies simulées',
    },
    'risque_inondation': {
        'facteurs': {'niveau_eau': 1.0},
        'offsets': {'niveau_eau': 38, 'volume_eau': 600, 'distance_eau': -45},
        'volatilite': 1.3,
        'pluie': 16.0,
        'vent': 12.0,
        'api_simules': ['pluie', 'vent'],
        'message': 'Montée rapide du niveau des eaux simulée',
    },
    'penurie_eau': {
        'facteurs': {},
        'offsets': {'niveau_eau': -45, 'volume_eau': -700, 'distance_eau': 55},
        'volatilite': 0.8,
        'pluie': 0.0,
        'vent': 2.0,
        'message': 'Pénurie d\'eau simulée',
    },
    'contamination_eau': {
        'facteurs': {},
        'offsets': {'ph': -1.6, 'turbidite': 38, 'conductivite': 720, 'temperature_eau': 3},
        'volatilite': 1.5,
        'pluie': 0.0,
        'vent': 0.0,
        'message': 'Dégradation simulée de la qualité de l\'eau',
    },
    'panne_capteur': {
        'facteurs': {},
        'offsets': {},
        'volatilite': 1.0,
        'pluie': 0.0,
        'vent': 0.0,
        'pannes': 3,
        'message': 'Panne de capteurs simulée',
    },
    'personnalise': {
        'facteurs': {},
        'offsets': {},
        'volatilite': 1.2,
        'pluie': 0.0,
        'vent': 0.0,
        'message': 'Scénario personnalisé',
    },
}


def effets(code, parametres=None):
    base = dict(EFFETS_SYSTEME.get(code, EFFETS_SYSTEME['normal']))
    base['facteurs'] = dict(base.get('facteurs') or {})
    base['offsets'] = dict(base.get('offsets') or {})
    for cle, valeur in (parametres or {}).items():
        if cle in ('facteurs', 'offsets') and isinstance(valeur, dict):
            base[cle].update(valeur)
        elif cle in base:
            base[cle] = valeur
    return base


def types_api_simules(effet):
    """Types de capteurs API (Open-Meteo) que le scénario simule pendant la session."""
    return set(effet.get('api_simules') or [])


def facteur(effet, code_type):
    return float(effet.get('facteurs', {}).get(code_type, 1.0))


def offset(effet, code_type):
    return float(effet.get('offsets', {}).get(code_type, 0.0))
