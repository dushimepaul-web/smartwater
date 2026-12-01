from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.reverse import reverse

from . import stats
from .analysis import generer_valeur
from .models import (
    AlerteEnvironnementale,
    CapteurEnvironnemental,
    JournalSysteme,
    MesureEnvironnementale,
    ModuleEnvironnemental,
    ScenarioSimulation,
    SessionSimulation,
    StationEnvironnementale,
)
from .scenarios import effets
from .serializers_helpers import serialiser_module, serialiser_valeur
from .services import (
    arreter_session,
    demarrer_session,
    enregistrer_mesure,
    lancer_scenario,
    MesureDoublon,
    marquer_alerte,
    pause_session,
    reprendre_session,
    session_courante,
)
from .api_serializers import (
    AlerteSerializer,
    CapteurSerializer,
    JournalSerializer,
    MesureSerializer,
    ModuleSerializer,
    ScenarioSerializer,
    SessionSerializer,
    StationSerializer,
)


class EstAdministrateur(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and getattr(request.user, 'est_admin', False))


@api_view(['GET'])
@permission_classes([AllowAny])
def racine(request, format=None):
    liste = reverse('env-api-capteur-list', request=request)
    return Response({
        'public': reverse('env-api-public', request=request),
        'dashboard': reverse('env-api-dashboard', request=request),
        'modules': reverse('env-api-modules', request=request),
        'module': liste.replace('capteurs/', 'modules/<code>/'),
        'series': reverse('env-api-serie', request=request),
        'controle': reverse('env-api-control', request=request),
        'ingestion_mesure (POST, X-API-Key)': reverse('env-api-ingestion', request=request),
        'capteurs': liste,
        'alertes': reverse('env-api-alerte-list', request=request),
        'scenarios': reverse('env-api-scenario-list', request=request),
        'stations': reverse('env-api-station-list', request=request),
        'journaux': reverse('env-api-journaux', request=request),
        'carte': reverse('env-api-carte', request=request),
    })


@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def public_data(request):
    modules = []
    for code in ('air', 'meteo'):
        contexte = stats.contexte_module(code, '1h')
        if not contexte:
            continue
        modules.append({
            'code': contexte['module'].code,
            'nom': contexte['module'].nom,
            'description': contexte['module'].description,
            'icone': contexte['module'].icone,
            'couleur': contexte['module'].couleur,
            'valeurs': [
                {
                    'code': v['code'],
                    'nom': v['nom'],
                    'unite': v['unite'],
                    'icone': v['icone'],
                    'valeur': v['valeur'],
                    'etat': v['etat'],
                    'capteur': v['capteur'].code,
                    'station': v['capteur'].station.nom if v['capteur'].station_id else None,
                    'source': v['capteur'].get_source_display(),
                }
                for v in contexte['valeurs']
            ],
            'series': [
                {'type': s['type'], 'nom': s['nom'], 'unite': s['unite'], 'points': s['serie']['points']}
                for s in contexte['series']
            ],
        })
    return Response({'modules': modules})


@api_view(['GET'])
def dashboard(request):
    resume = stats.resume_global()
    session = resume['session']
    return Response({
        'global': {
            'nb_stations': resume['nb_stations'],
            'nb_stations_actives': resume['nb_stations_actives'],
            'nb_capteurs': resume['nb_capteurs'],
            'nb_capteurs_actifs': resume['nb_capteurs_actifs'],
            'nb_capteurs_panne': resume['nb_capteurs_panne'],
            'nb_capteurs_hors_ligne': resume['nb_capteurs_hors_ligne'],
            'nb_alertes_critiques': resume['nb_alertes_critiques'],
            'nb_alertes_avertissement': resume['nb_alertes_avertissement'],
            'nb_alertes_nouvelles': resume['nb_alertes_nouvelles'],
            'etat_global': resume['etat_global'],
        },
        'modules': [serialiser_module(m) for m in resume['modules']],
        'session': SessionSerializer(session, context={'request': request}).data if session else None,
        'alertes': AlerteSerializer(resume['dernieres_alertes'], many=True, context={'request': request}).data,
    })


@api_view(['GET'])
def modules(request):
    return Response(ModuleSerializer(ModuleEnvironnemental.objects.prefetch_related('types_capteurs'),
                                     many=True, context={'request': request}).data)


@api_view(['GET'])
def module_detail(request, code):
    periode = stats.periode_valide(request.query_params.get('periode'), '24h')
    contexte = stats.contexte_module(code, periode)
    if not contexte:
        return Response({'erreur': 'Module inconnu'}, status=status.HTTP_404_NOT_FOUND)
    session = contexte['session']
    return Response({
        'module': ModuleSerializer(contexte['module'], context={'request': request}).data,
        'valeurs': [serialiser_valeur(v) for v in contexte['valeurs']],
        'capteurs': CapteurSerializer(contexte['capteurs'], many=True, context={'request': request}).data,
        'series': [
            {'type': s['type'], 'nom': s['nom'], 'unite': s['unite'],
             'capteur_id': s['capteur'].pk, 'serie': s['serie']}
            for s in contexte['series']
        ],
        'alertes': AlerteSerializer(contexte['alertes'], many=True, context={'request': request}).data,
        'scenarios': ScenarioSerializer(contexte['scenarios'], many=True, context={'request': request}).data,
        'session': SessionSerializer(session, context={'request': request}).data if session else None,
    })


@api_view(['GET'])
def serie(request):
    capteur_id = request.query_params.get('capteur')
    capteur = CapteurEnvironnemental.objects.filter(pk=capteur_id).first()
    if not capteur:
        return Response({'erreur': 'Capteur inconnu'}, status=status.HTTP_404_NOT_FOUND)
    periode = stats.periode_valide(request.query_params.get('periode'), '24h')
    return Response(stats.serie_capteur(capteur, periode))


@api_view(['POST'])
def control(request):
    if not getattr(request.user, 'est_admin', False):
        return Response({'erreur': 'Réservé aux administrateurs'}, status=status.HTTP_403_FORBIDDEN)
    action_demandee = request.data.get('action')
    session = session_courante()
    try:
        if action_demandee == 'start':
            code = request.data.get('scenario') or 'normal'
            intervalle = request.data.get('intervalle') or 10
            parametres = request.data.get('parametres') or {}
            session = lancer_scenario(request.user, code, intervalle, parametres)
            message = f'Scénario « {session.scenario.nom} » démarré'
        elif action_demandee == 'pause':
            if not session:
                return Response({'erreur': 'Aucune session active'}, status=400)
            session = pause_session(session, request.user)
            message = 'Simulation en pause'
        elif action_demandee == 'resume':
            if not session:
                return Response({'erreur': 'Aucune session à reprendre'}, status=400)
            session = reprendre_session(session, request.user)
            message = 'Simulation reprise'
        elif action_demandee == 'stop':
            if not session:
                return Response({'erreur': 'Aucune session active'}, status=400)
            session = arreter_session(session, request.user)
            message = 'Simulation arrêtée'
        elif action_demandee == 'restart':
            if not session:
                return Response({'erreur': 'Aucune session à redémarrer'}, status=400)
            scenario = session.scenario
            intervalle = request.data.get('intervalle') or session.intervalle_s
            arreter_session(session, request.user)
            session = demarrer_session(request.user, scenario, intervalle)
            message = 'Simulation redémarrée'
        else:
            return Response({'erreur': 'Action inconnue'}, status=status.HTTP_400_BAD_REQUEST)
    except ValueError as e:
        return Response({'erreur': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return Response({
        'ok': True,
        'message': message,
        'session': SessionSerializer(session, context={'request': request}).data if session else None,
    })


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def ingestion(request):
    cle = request.headers.get('X-API-Key') or request.data.get('cle') or request.query_params.get('cle')
    capteur = (CapteurEnvironnemental.objects.select_related('type_capteur', 'station')
               .filter(cle_api=cle).first()) if cle else None
    if not capteur:
        return Response({'erreur': "Clé d'API manquante ou invalide"}, status=status.HTTP_401_UNAUTHORIZED)
    valeur = request.data.get('valeur', request.data.get('value'))
    source = request.data.get('source')
    if source not in dict(CapteurEnvironnemental.SOURCES):
        source = CapteurEnvironnemental.REEL
    try:
        mesure, creees, _ = enregistrer_mesure(
            capteur, valeur, source=source, meta={'transport': 'http', 'ip': request.META.get('REMOTE_ADDR')},
            message_id=request.data.get('message_id'),
        )
    except MesureDoublon as e:
        return Response({'ok': True, 'doublon': True, 'id_mesure': e.mesure.id_mesure,
                         'message': str(e)}, status=status.HTTP_200_OK)
    except ValueError as e:
        return Response({'erreur': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return Response({
        'ok': True,
        'id_mesure': mesure.id_mesure,
        'message_id': mesure.message_id,
        'capteur': capteur.code,
        'valeur': mesure.valeur,
        'unite': mesure.unite,
        'niveau': capteur.niveau_valeur(),
        'alertes': [a.message for a in creees],
        'frequence_mesure_s': capteur.frequence_mesure_s,
    }, status=status.HTTP_201_CREATED)


class CapteurViewSet(viewsets.ModelViewSet):
    serializer_class = CapteurSerializer

    def get_queryset(self):
        qs = CapteurEnvironnemental.objects.select_related('type_capteur', 'station', 'module')
        if self.request.query_params.get('module'):
            qs = qs.filter(module__code=self.request.query_params['module'])
        if self.request.query_params.get('station'):
            qs = qs.filter(station__code=self.request.query_params['station'])
        if self.request.query_params.get('etat'):
            qs = qs.filter(etat=self.request.query_params['etat'])
        return qs

    def _admin(self):
        if not getattr(self.request.user, 'est_admin', False):
            return Response({'erreur': 'Réservé aux administrateurs'}, status=status.HTTP_403_FORBIDDEN)
        return None

    @action(detail=True, methods=['post'])
    def basculer(self, request, pk=None):
        refus = self._admin()
        if refus:
            return refus
        capteur = self.get_object()
        capteur.etat = (CapteurEnvironnemental.INACTIF if capteur.etat == CapteurEnvironnemental.ACTIF
                        else CapteurEnvironnemental.ACTIF)
        capteur.save(update_fields=['etat'])
        return Response(self.get_serializer(capteur).data)

    @action(detail=True, methods=['post'])
    def mesurer(self, request, pk=None):
        refus = self._admin()
        if refus:
            return refus
        capteur = self.get_object()
        try:
            mesure, creees, _ = enregistrer_mesure(capteur, generer_valeur(capteur, effets('normal')),
                                                    source=CapteurEnvironnemental.SIMULE)
        except ValueError as e:
            return Response({'erreur': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'mesure': MesureSerializer(mesure).data,
                         'alertes': AlerteSerializer(creees, many=True).data})

    @action(detail=True, methods=['get'])
    def mesures(self, request, pk=None):
        capteur = self.get_object()
        limite = min(1000, max(1, int(request.query_params.get('limite', 100))))
        qs = capteur.mesures.order_by('-date_mesure')[:limite]
        return Response(MesureSerializer(qs, many=True).data)


class AlerteViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = AlerteSerializer

    def get_queryset(self):
        qs = AlerteEnvironnementale.objects.select_related('module', 'station', 'capteur')
        if self.request.query_params.get('statut'):
            qs = qs.filter(statut=self.request.query_params['statut'])
        if self.request.query_params.get('niveau'):
            qs = qs.filter(niveau=self.request.query_params['niveau'])
        if self.request.query_params.get('module'):
            qs = qs.filter(module__code=self.request.query_params['module'])
        if self.request.query_params.get('non_lues'):
            qs = qs.filter(statut=AlerteEnvironnementale.NOUVELLE)
        return qs

    @action(detail=True, methods=['post'])
    def acquitter(self, request, pk=None):
        return Response(self.get_serializer(marquer_alerte(
            self.get_object(), AlerteEnvironnementale.ACQUITTEE, utilisateur=request.user)).data)

    @action(detail=True, methods=['post'])
    def lue(self, request, pk=None):
        """Ancien nom de l'action « acquitter », gardé pour compatibilité."""
        return self.acquitter(request, pk)

    @action(detail=True, methods=['post'])
    def resoudre(self, request, pk=None):
        return Response(self.get_serializer(marquer_alerte(
            self.get_object(), AlerteEnvironnementale.RESOLUE, utilisateur=request.user)).data)


class ScenarioViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ScenarioSerializer
    queryset = ScenarioSimulation.objects.filter(actif=True).select_related('module')

    @action(detail=True, methods=['post'])
    def lancer(self, request, pk=None):
        if not getattr(request.user, 'est_admin', False):
            return Response({'erreur': 'Réservé aux administrateurs'}, status=status.HTTP_403_FORBIDDEN)
        scenario = self.get_object()
        session = demarrer_session(request.user, scenario,
                                   intervalle=request.data.get('intervalle') or 10,
                                   parametres=request.data.get('parametres') or {})
        return Response(SessionSerializer(session).data, status=status.HTTP_201_CREATED)


class StationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StationSerializer
    queryset = StationEnvironnementale.objects.select_related('emplacement').prefetch_related('capteurs')


@api_view(['GET'])
def journaux(request):
    try:
        limite = min(1000, max(1, int(request.query_params.get('limite', 200))))
    except ValueError:
        limite = 200
    qs = JournalSysteme.objects.select_related('capteur').order_by('-date', '-id_journal')
    for champ in ('niveau', 'categorie'):
        if request.query_params.get(champ):
            qs = qs.filter(**{champ: request.query_params[champ]})
    return Response(JournalSerializer(qs[:limite], many=True).data)


@api_view(['GET'])
def carte(request):
    return Response(stats.donnees_carte())
