from django.contrib import admin

from .models import (
    AlerteEnvironnementale,
    CapteurEnvironnemental,
    Emplacement,
    JournalSysteme,
    MesureEnvironnementale,
    ModuleEnvironnemental,
    RegleAlerte,
    ScenarioSimulation,
    SessionSimulation,
    StationEnvironnementale,
    TypeCapteur,
)


@admin.register(Emplacement)
class EmplacementAdmin(admin.ModelAdmin):
    list_display = ('nom', 'ville', 'latitude', 'longitude', 'est_fictif')
    search_fields = ('nom', 'ville')
    list_filter = ('est_fictif', 'ville')


@admin.register(ModuleEnvironnemental)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('nom', 'code', 'ordre', 'couleur')
    search_fields = ('nom', 'code')


@admin.register(TypeCapteur)
class TypeCapteurAdmin(admin.ModelAdmin):
    list_display = ('nom', 'code', 'module', 'unite', 'min_physique', 'max_physique')
    list_filter = ('module',)
    search_fields = ('nom', 'code')


@admin.register(StationEnvironnementale)
class StationAdmin(admin.ModelAdmin):
    list_display = ('nom', 'code', 'emplacement', 'statut')
    list_filter = ('statut',)
    search_fields = ('nom', 'code')


@admin.register(CapteurEnvironnemental)
class CapteurAdmin(admin.ModelAdmin):
    list_display = ('nom', 'code', 'type_capteur', 'station', 'etat', 'source', 'valeur_actuelle', 'unite')
    list_filter = ('module', 'etat', 'source', 'station')
    search_fields = ('nom', 'code', 'cle_api')
    readonly_fields = ('cle_api',)


@admin.register(MesureEnvironnementale)
class MesureAdmin(admin.ModelAdmin):
    list_display = ('capteur', 'valeur', 'unite', 'source', 'date_mesure')
    list_filter = ('source', 'qualite', 'date_mesure')
    date_hierarchy = 'date_mesure'


@admin.register(ScenarioSimulation)
class ScenarioAdmin(admin.ModelAdmin):
    list_display = ('nom', 'code', 'module', 'duree_s', 'actif', 'est_systeme')
    list_filter = ('actif', 'est_systeme', 'module')


@admin.register(SessionSimulation)
class SessionAdmin(admin.ModelAdmin):
    list_display = ('id_session', 'scenario', 'etat', 'intervalle_s', 'date_debut', 'date_fin')
    list_filter = ('etat', 'scenario')
    readonly_fields = ('date_creation',)


@admin.register(RegleAlerte)
class RegleAdmin(admin.ModelAdmin):
    list_display = ('nom', 'module', 'type_capteur', 'capteur', 'operateur', 'seuil', 'niveau', 'actif')
    list_filter = ('niveau', 'actif', 'module')


@admin.register(AlerteEnvironnementale)
class AlerteAdmin(admin.ModelAdmin):
    list_display = ('message', 'niveau', 'module', 'station', 'statut', 'date_alerte')
    list_filter = ('niveau', 'statut', 'module', 'date_alerte')
    search_fields = ('message',)


@admin.register(JournalSysteme)
class JournalAdmin(admin.ModelAdmin):
    list_display = ('date', 'niveau', 'categorie', 'message')
    list_filter = ('niveau', 'categorie', 'date')
    search_fields = ('message',)
