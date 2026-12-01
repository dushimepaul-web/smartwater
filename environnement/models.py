import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


def generer_cle_capteur():
    return secrets.token_hex(20)


class Emplacement(models.Model):
    id_emplacement = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=120)
    ville = models.CharField(max_length=120, blank=True, default='')
    pays = models.CharField(max_length=120, blank=True, default='Burundi')
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    description = models.CharField(max_length=255, blank=True, default='')
    est_fictif = models.BooleanField(default=True)

    class Meta:
        db_table = 'env_emplacements'
        ordering = ['nom']
        verbose_name = 'emplacement'

    def __str__(self):
        return self.nom


class ModuleEnvironnemental(models.Model):
    AIR = 'air'
    EAU_NIVEAU = 'eau_niveau'
    EAU_QUALITE = 'eau_qualite'
    METEO = 'meteo'

    CODES = [
        (AIR, 'Qualité de l\'air'),
        (EAU_NIVEAU, 'Niveau d\'eau'),
        (EAU_QUALITE, 'Qualité de l\'eau'),
        (METEO, 'Météorologie'),
    ]

    id_module = models.AutoField(primary_key=True)
    code = models.SlugField(max_length=30, unique=True)
    nom = models.CharField(max_length=80)
    description = models.CharField(max_length=255, blank=True, default='')
    icone = models.CharField(max_length=60, default='bi-grid')
    couleur = models.CharField(max_length=20, default='#198754')
    ordre = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = 'env_modules'
        ordering = ['ordre', 'nom']
        verbose_name = 'module environnemental'

    def __str__(self):
        return self.nom


class TypeCapteur(models.Model):
    id_type = models.AutoField(primary_key=True)
    code = models.SlugField(max_length=50, unique=True)
    nom = models.CharField(max_length=100)
    module = models.ForeignKey(ModuleEnvironnemental, on_delete=models.PROTECT, db_column='id_module',
                               related_name='types_capteurs')
    unite = models.CharField(max_length=20)
    description = models.CharField(max_length=255, blank=True, default='')
    icone = models.CharField(max_length=60, default='bi-activity')
    min_physique = models.FloatField(default=0)
    max_physique = models.FloatField(default=100)
    valeur_initiale = models.FloatField(default=50)
    seuil_bas_normal = models.FloatField(null=True, blank=True)
    seuil_haut_normal = models.FloatField(null=True, blank=True)
    seuil_critique_bas = models.FloatField(null=True, blank=True)
    seuil_critique_haut = models.FloatField(null=True, blank=True)
    precision = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = 'env_types_capteurs'
        ordering = ['module__ordre', 'nom']
        verbose_name = 'type de capteur'

    def __str__(self):
        return f'{self.nom} ({self.unite})'


class StationEnvironnementale(models.Model):
    ACTIVE = 'active'
    MAINTENANCE = 'maintenance'
    INACTIVE = 'inactive'
    STATUTS = [(ACTIVE, 'Active'), (MAINTENANCE, 'Maintenance'), (INACTIVE, 'Inactive')]

    id_station = models.AutoField(primary_key=True)
    code = models.SlugField(max_length=50, unique=True)
    nom = models.CharField(max_length=120)
    emplacement = models.ForeignKey(Emplacement, on_delete=models.PROTECT, db_column='id_emplacement',
                                    related_name='stations')
    statut = models.CharField(max_length=20, choices=STATUTS, default=ACTIVE)
    description = models.CharField(max_length=255, blank=True, default='')
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'env_stations'
        ordering = ['nom']
        verbose_name = 'station environnementale'

    def __str__(self):
        return self.nom

    @property
    def est_active(self):
        return self.statut == self.ACTIVE


class CapteurEnvironnemental(models.Model):
    SIMULE = 'SIMULATED'
    REEL = 'REAL'
    API = 'API'
    SOURCES = [(SIMULE, 'Simulée'), (REEL, 'Réelle'), (API, 'API (Open-Meteo)')]

    ACTIF = 'actif'
    INACTIF = 'inactif'
    PANNE = 'panne'
    ETATS = [(ACTIF, 'Actif'), (INACTIF, 'Inactif'), (PANNE, 'En panne')]

    id_capteur = models.AutoField(primary_key=True)
    code = models.SlugField(max_length=60, unique=True)
    nom = models.CharField(max_length=120)
    type_capteur = models.ForeignKey(TypeCapteur, on_delete=models.PROTECT, db_column='id_type',
                                     related_name='capteurs')
    station = models.ForeignKey(StationEnvironnementale, on_delete=models.CASCADE, db_column='id_station',
                                related_name='capteurs')
    module = models.ForeignKey(ModuleEnvironnemental, on_delete=models.PROTECT, db_column='id_module',
                               related_name='capteurs')
    source = models.CharField(max_length=10, choices=SOURCES, default=SIMULE)
    etat = models.CharField(max_length=10, choices=ETATS, default=ACTIF)
    frequence_mesure_s = models.PositiveIntegerField(default=10)
    derniere_transmission = models.DateTimeField(null=True, blank=True)
    valeur_actuelle = models.FloatField(null=True, blank=True)
    unite = models.CharField(max_length=20, blank=True, default='')
    seuil_min = models.FloatField(null=True, blank=True)
    seuil_max = models.FloatField(null=True, blank=True)
    cle_api = models.CharField(max_length=64, unique=True, default=generer_cle_capteur)
    parametres = models.JSONField(default=dict, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'env_capteurs'
        ordering = ['module__ordre', 'nom']
        verbose_name = 'capteur environnemental'
        indexes = [models.Index(fields=['module', 'etat'], name='idx_env_capteur_module_etat')]

    def __str__(self):
        return f'{self.nom} ({self.station})'

    def save(self, *args, **kwargs):
        if not self.unite and self.type_capteur_id:
            self.unite = self.type_capteur.unite
        super().save(*args, **kwargs)

    @property
    def en_ligne(self):
        if not self.derniere_transmission:
            return False
        delai = max(settings.CAPTEUR_DELAI_HORS_LIGNE, 3 * self.frequence_mesure_s)
        return timezone.now() - self.derniere_transmission <= timedelta(seconds=delai)

    @property
    def statut_reel(self):
        if self.etat == self.PANNE:
            return self.PANNE
        return self.ACTIF if self.en_ligne else self.INACTIF

    def derniere_mesure(self):
        return self.mesures.order_by('-date_mesure', '-id_mesure').first()

    def niveau_valeur(self):
        if self.valeur_actuelle is None:
            return 'inconnu'
        type_capteur = self.type_capteur
        if type_capteur.seuil_critique_haut is not None and self.valeur_actuelle >= type_capteur.seuil_critique_haut:
            return 'critique'
        if type_capteur.seuil_critique_bas is not None and self.valeur_actuelle <= type_capteur.seuil_critique_bas:
            return 'critique'
        if type_capteur.seuil_haut_normal is not None and self.valeur_actuelle >= type_capteur.seuil_haut_normal:
            return 'avertissement'
        if type_capteur.seuil_bas_normal is not None and self.valeur_actuelle <= type_capteur.seuil_bas_normal:
            return 'avertissement'
        return 'normal'


class MesureEnvironnementale(models.Model):
    BONNE = 'bonne'
    DOUTEUSE = 'douteuse'
    INVALIDE = 'invalide'
    QUALITES = [(BONNE, 'Bonne'), (DOUTEUSE, 'Douteuse'), (INVALIDE, 'Invalide')]

    id_mesure = models.BigAutoField(primary_key=True)
    capteur = models.ForeignKey(CapteurEnvironnemental, on_delete=models.CASCADE, db_column='id_capteur',
                                related_name='mesures')
    valeur = models.FloatField()
    unite = models.CharField(max_length=20, blank=True, default='')
    source = models.CharField(max_length=10, choices=CapteurEnvironnemental.SOURCES,
                              default=CapteurEnvironnemental.SIMULE)
    qualite = models.CharField(max_length=10, choices=QUALITES, default=BONNE)
    # Identifiant unique du message (MQTT/HTTP) : la même mesure n'est jamais enregistrée deux fois.
    message_id = models.CharField(max_length=64, unique=True, null=True, blank=True)
    session = models.ForeignKey('SessionSimulation', on_delete=models.SET_NULL, null=True, blank=True,
                                db_column='id_session', related_name='mesures')
    date_mesure = models.DateTimeField(default=timezone.now, db_index=True)
    meta = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'env_mesures'
        ordering = ['-date_mesure', '-id_mesure']
        verbose_name = 'mesure environnementale'
        indexes = [models.Index(fields=['capteur', 'date_mesure'], name='idx_env_mesure_capteur_date'),
                   models.Index(fields=['date_mesure'], name='idx_env_mesure_date')]

    def __str__(self):
        return f'{self.capteur.nom} = {self.valeur} {self.unite}'


class ScenarioSimulation(models.Model):
    NORMAL = 'normal'
    RISQUE_INONDATION = 'risque_inondation'
    PENURIE_EAU = 'penurie_eau'
    CONTAMINATION_EAU = 'contamination_eau'
    PANNE_CAPTEUR = 'panne_capteur'
    PERSONNALISE = 'personnalise'
    POLLUTION_AIR = 'pollution_air'
    FORTES_PLUIES = 'fortes_pluies'

    CODES = [
        (NORMAL, 'Environnement normal'),
        (POLLUTION_AIR, 'Pollution de l\'air'),
        (FORTES_PLUIES, 'Fortes pluies'),
        (RISQUE_INONDATION, 'Risque de montée des eaux'),
        (PENURIE_EAU, 'Pénurie d\'eau'),
        (CONTAMINATION_EAU, 'Contamination de l\'eau'),
        (PANNE_CAPTEUR, 'Panne d\'un capteur'),
        (PERSONNALISE, 'Scénario personnalisé'),
    ]

    id_scenario = models.AutoField(primary_key=True)
    code = models.SlugField(max_length=50, unique=True)
    nom = models.CharField(max_length=120)
    description = models.TextField(blank=True, default='')
    module = models.ForeignKey(ModuleEnvironnemental, on_delete=models.SET_NULL, null=True, blank=True,
                               db_column='id_module', related_name='scenarios')
    parametres = models.JSONField(default=dict, blank=True)
    duree_s = models.PositiveIntegerField(default=0)
    est_systeme = models.BooleanField(default=True)
    actif = models.BooleanField(default=True)

    class Meta:
        db_table = 'env_scenarios'
        ordering = ['nom']
        verbose_name = 'scénario de simulation'

    def __str__(self):
        return self.nom


class SessionSimulation(models.Model):
    EN_ATTENTE = 'en_attente'
    EN_COURS = 'en_cours'
    EN_PAUSE = 'en_pause'
    ARRETEE = 'arretee'
    TERMINEE = 'terminee'
    ETATS = [
        (EN_ATTENTE, 'En attente'),
        (EN_COURS, 'En cours'),
        (EN_PAUSE, 'En pause'),
        (ARRETEE, 'Arrêtée'),
        (TERMINEE, 'Terminée'),
    ]

    id_session = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=150, blank=True, default='')
    scenario = models.ForeignKey(ScenarioSimulation, on_delete=models.PROTECT, db_column='id_scenario',
                                 related_name='sessions')
    etat = models.CharField(max_length=20, choices=ETATS, default=EN_ATTENTE)
    intervalle_s = models.PositiveIntegerField(default=10)
    facteur_vitesse = models.FloatField(default=1.0)
    parametres = models.JSONField(default=dict, blank=True)
    message = models.CharField(max_length=255, blank=True, default='')
    demarree_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     db_column='demarree_par', related_name='sessions_simulation')
    date_debut = models.DateTimeField(null=True, blank=True)
    date_fin = models.DateTimeField(null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'env_sessions_simulation'
        ordering = ['-date_creation']
        verbose_name = 'session de simulation'

    def __str__(self):
        return f'{self.scenario.nom} ({self.get_etat_display()})'

    @property
    def duree_ecoulee_s(self):
        if not self.date_debut:
            return 0
        fin = self.date_fin or timezone.now()
        return max(0, int((fin - self.date_debut).total_seconds()))

    @property
    def progression(self):
        if not self.scenario.duree_s:
            return None
        return min(100, round(100 * self.duree_ecoulee_s / self.scenario.duree_s))


class JournalSysteme(models.Model):
    INFO = 'info'
    WARNING = 'warning'
    ERROR = 'error'
    CRITICAL = 'critical'
    NIVEAUX = [(INFO, 'Information'), (WARNING, 'Avertissement'), (ERROR, 'Erreur'), (CRITICAL, 'Critique')]

    id_journal = models.BigAutoField(primary_key=True)
    date = models.DateTimeField(default=timezone.now, db_index=True)
    niveau = models.CharField(max_length=10, choices=NIVEAUX, default=INFO)
    categorie = models.CharField(max_length=40, default='systeme')
    message = models.CharField(max_length=255)
    details = models.JSONField(default=dict, blank=True)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    db_column='id_utilisateur', related_name='journaux_env')
    session = models.ForeignKey(SessionSimulation, on_delete=models.SET_NULL, null=True, blank=True,
                                db_column='id_session', related_name='journaux')
    capteur = models.ForeignKey(CapteurEnvironnemental, on_delete=models.SET_NULL, null=True, blank=True,
                                db_column='id_capteur', related_name='journaux')

    class Meta:
        db_table = 'env_journaux'
        ordering = ['-date', '-id_journal']
        verbose_name = 'journal système'


class RegleAlerte(models.Model):
    SUP = '>'
    SUP_EGAL = '>='
    INF = '<'
    INF_EGAL = '<='
    EGAL = '='
    DIFFERENT = '!='
    OPERATEURS = [(SUP, '>'), (SUP_EGAL, '>='), (INF, '<'), (INF_EGAL, '<='), (EGAL, '='), (DIFFERENT, '!=')]

    id_regle = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=150)
    capteur = models.ForeignKey(CapteurEnvironnemental, on_delete=models.CASCADE, null=True, blank=True,
                                db_column='id_capteur', related_name='regles')
    module = models.ForeignKey(ModuleEnvironnemental, on_delete=models.CASCADE, null=True, blank=True,
                               db_column='id_module', related_name='regles')
    type_capteur = models.ForeignKey(TypeCapteur, on_delete=models.CASCADE, null=True, blank=True,
                                     db_column='id_type', related_name='regles')
    operateur = models.CharField(max_length=2, choices=OPERATEURS, default=SUP)
    seuil = models.FloatField()
    duree_s = models.PositiveIntegerField(default=0)
    niveau = models.CharField(
        max_length=10,
        choices=[('info', 'Information'), ('warning', 'Avertissement'), ('critical', 'Critique')],
        default='warning',
    )
    message = models.CharField(max_length=255, blank=True, default='')
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'env_regles_alertes'
        ordering = ['nom']
        verbose_name = 'règle d\'alerte'

    def __str__(self):
        return self.nom

    def est_depassee(self, valeur):
        if valeur is None:
            return False
        return {
            self.SUP: valeur > self.seuil,
            self.SUP_EGAL: valeur >= self.seuil,
            self.INF: valeur < self.seuil,
            self.INF_EGAL: valeur <= self.seuil,
            self.EGAL: valeur == self.seuil,
            self.DIFFERENT: valeur != self.seuil,
        }[self.operateur]


class AlerteEnvironnementale(models.Model):
    INFO = 'info'
    AVERTISSEMENT = 'warning'
    CRITIQUE = 'critical'
    NIVEAUX = [(INFO, 'Information'), (AVERTISSEMENT, 'Avertissement'), (CRITIQUE, 'Critique')]

    # Cycle de vie du dossier : OPEN -> ACKNOWLEDGED -> RESOLVED.
    # Les valeurs stockées restent 'nouvelle' / 'lue' / 'resolue' pour ne pas casser les données existantes.
    OUVERTE = NOUVELLE = 'nouvelle'
    ACQUITTEE = LUE = 'lue'
    RESOLUE = 'resolue'
    STATUTS = [(OUVERTE, 'Ouverte'), (ACQUITTEE, 'Acquittée'), (RESOLUE, 'Résolue')]

    id_alerte = models.AutoField(primary_key=True)
    regle = models.ForeignKey(RegleAlerte, on_delete=models.SET_NULL, null=True, blank=True,
                              db_column='id_regle', related_name='alertes')
    capteur = models.ForeignKey(CapteurEnvironnemental, on_delete=models.CASCADE, null=True, blank=True,
                                db_column='id_capteur', related_name='alertes')
    station = models.ForeignKey(StationEnvironnementale, on_delete=models.CASCADE, null=True, blank=True,
                                db_column='id_station', related_name='alertes')
    module = models.ForeignKey(ModuleEnvironnemental, on_delete=models.CASCADE, null=True, blank=True,
                               db_column='id_module', related_name='alertes')
    niveau = models.CharField(max_length=10, choices=NIVEAUX, default=AVERTISSEMENT)
    message = models.CharField(max_length=255)
    valeur = models.FloatField(null=True, blank=True)
    seuil = models.FloatField(null=True, blank=True)
    statut = models.CharField(max_length=10, choices=STATUTS, default=NOUVELLE)
    cle_dedup = models.CharField(max_length=180, db_index=True)
    nb_occurrences = models.PositiveIntegerField(default=1)
    date_alerte = models.DateTimeField(auto_now_add=True, db_index=True)
    derniere_occurrence = models.DateTimeField(null=True, blank=True)
    acquittee_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                      blank=True, db_column='acquittee_par', related_name='+')
    date_acquittement = models.DateTimeField(null=True, blank=True)
    resolue_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                    blank=True, db_column='resolue_par', related_name='+')
    date_resolution = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'env_alertes'
        ordering = ['-date_alerte', '-id_alerte']
        verbose_name = 'alerte environnementale'
        indexes = [models.Index(fields=['statut', 'niveau'], name='idx_env_alerte_statut_niveau')]

    def __str__(self):
        return self.message

    @property
    def lue(self):
        return self.statut != self.NOUVELLE

    @property
    def couleur(self):
        return {self.INFO: 'info', self.AVERTISSEMENT: 'warning', self.CRITIQUE: 'danger'}[self.niveau]

    @property
    def icone(self):
        return {self.INFO: 'bi-info-circle', self.AVERTISSEMENT: 'bi-exclamation-triangle',
                self.CRITIQUE: 'bi-exclamation-octagon'}[self.niveau]
