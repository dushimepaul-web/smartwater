from rest_framework import serializers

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


class EmplacementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Emplacement
        fields = '__all__'


class TypeCapteurSerializer(serializers.ModelSerializer):
    module = serializers.SlugRelatedField(slug_field='code', read_only=True)

    class Meta:
        model = TypeCapteur
        fields = '__all__'


class ModuleSerializer(serializers.ModelSerializer):
    types = TypeCapteurSerializer(source='types_capteurs', many=True, read_only=True)

    class Meta:
        model = ModuleEnvironnemental
        fields = '__all__'


class StationSerializer(serializers.ModelSerializer):
    emplacement = EmplacementSerializer(read_only=True)
    nb_capteurs = serializers.IntegerField(source='capteurs.count', read_only=True)

    class Meta:
        model = StationEnvironnementale
        fields = '__all__'


class CapteurSerializer(serializers.ModelSerializer):
    type_capteur = TypeCapteurSerializer(read_only=True)
    station_nom = serializers.CharField(source='station.nom', read_only=True)
    module_code = serializers.CharField(source='module.code', read_only=True)
    module_nom = serializers.CharField(source='module.nom', read_only=True)
    etat_reel = serializers.CharField(source='statut_reel', read_only=True)
    niveau = serializers.CharField(source='niveau_valeur', read_only=True)

    class Meta:
        model = CapteurEnvironnemental
        fields = '__all__'
        read_only_fields = ('cle_api', 'date_creation', 'derniere_transmission', 'valeur_actuelle')

    def to_representation(self, instance):
        donnees = super().to_representation(instance)
        request = self.context.get('request')
        if not (request and getattr(request.user, 'est_admin', False)):
            donnees.pop('cle_api', None)
        return donnees


class MesureSerializer(serializers.ModelSerializer):
    capteur_nom = serializers.CharField(source='capteur.nom', read_only=True)
    type_code = serializers.CharField(source='capteur.type_capteur.code', read_only=True)
    module_code = serializers.CharField(source='capteur.module.code', read_only=True)

    class Meta:
        model = MesureEnvironnementale
        fields = '__all__'


class ScenarioSerializer(serializers.ModelSerializer):
    module_code = serializers.CharField(source='module.code', read_only=True)

    class Meta:
        model = ScenarioSimulation
        fields = '__all__'


class SessionSerializer(serializers.ModelSerializer):
    scenario = ScenarioSerializer(read_only=True)
    scenario_code = serializers.CharField(source='scenario.code', read_only=True)
    progression = serializers.ReadOnlyField()

    class Meta:
        model = SessionSimulation
        fields = '__all__'


class RegleSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegleAlerte
        fields = '__all__'


class AlerteSerializer(serializers.ModelSerializer):
    module_code = serializers.CharField(source='module.code', read_only=True)
    module_nom = serializers.CharField(source='module.nom', read_only=True)
    station_nom = serializers.CharField(source='station.nom', read_only=True)
    capteur_nom = serializers.CharField(source='capteur.nom', read_only=True)
    statut_libelle = serializers.CharField(source='get_statut_display', read_only=True)
    acquittee_par_nom = serializers.StringRelatedField(source='acquittee_par', read_only=True)
    resolue_par_nom = serializers.StringRelatedField(source='resolue_par', read_only=True)
    couleur = serializers.ReadOnlyField()
    icone = serializers.ReadOnlyField()

    class Meta:
        model = AlerteEnvironnementale
        fields = '__all__'


class JournalSerializer(serializers.ModelSerializer):
    capteur_nom = serializers.CharField(source='capteur.nom', read_only=True)

    class Meta:
        model = JournalSysteme
        fields = '__all__'
