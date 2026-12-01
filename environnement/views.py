from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import admin_requis

from .analysis import generer_valeur
from .models import (
    AlerteEnvironnementale,
    CapteurEnvironnemental,
    JournalSysteme,
    ModuleEnvironnemental,
    ScenarioSimulation,
    SessionSimulation,
    StationEnvironnementale,
)
from .scenarios import effets
from .services import (
    arreter_session,
    demarrer_session,
    enregistrer_mesure,
    lancer_scenario,
    marquer_alerte,
    pause_session,
    reprendre_session,
    session_courante,
)
from . import stats


@login_required
def dashboard(request):
    resume = stats.resume_global()
    dashboard_json = {
        'actifs': resume['nb_capteurs_actifs'],
        'hors_ligne': resume['nb_capteurs_hors_ligne'],
        'pannes': resume['nb_capteurs_panne'],
        'modules': [
            {'code': m['module'].code, 'nom': m['module'].nom, 'nb_alertes': m['alertes']}
            for m in resume['modules']
        ],
    }
    return render(request, 'environnement/dashboard.html', {
        'resume': resume,
        'session': session_courante(),
        'dashboard_json': dashboard_json,
    })


def public_dashboard(request):
    """Vue publique (sans authentification) des données Open-Meteo : Air et Météo."""
    modules, graphiques = [], []
    for code in ('air', 'meteo'):
        contexte = stats.contexte_module(code, '1h')
        if not contexte:
            continue
        modules.append(contexte)
        graphiques.append({
            'code': contexte['module'].code,
            'couleur': contexte['module'].couleur,
            'series': [
                {'nom': s['nom'], 'unite': s['unite'], 'points': s['serie']['points']}
                for s in contexte['series']
            ],
        })
    return render(request, 'environnement/public.html', {
        'modules': modules,
        'graphiques_json': graphiques,
        'maj': timezone.now(),
    })


@login_required
def module_detail(request, code):
    periode = stats.periode_valide(request.GET.get('periode'), '24h')
    contexte = stats.contexte_module(code, periode)
    if not contexte:
        messages.error(request, 'Module environnemental inconnu.')
        return redirect('env_dashboard')
    series_json = [
        {'type': s['type'], 'nom': s['nom'], 'unite': s['unite'],
         'capteur_id': s['capteur'].pk, 'serie': s['serie']}
        for s in contexte['series']
    ]
    return render(request, 'environnement/module.html', {
        'contexte': contexte,
        'periodes': {k: v[0] for k, v in stats.PERIODES.items()},
        'series_json': series_json,
    })


@admin_requis
def controle(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        session = session_courante()
        try:
            if action == 'start':
                code = request.POST.get('scenario') or 'normal'
                intervalle = request.POST.get('intervalle') or 10
                session = lancer_scenario(request.user, code, intervalle)
                messages.success(request, f'Scénario « {session.scenario.nom} » démarré.')
            elif action == 'pause' and session:
                pause_session(session, request.user)
                messages.info(request, 'Simulation mise en pause.')
            elif action == 'resume' and session:
                reprendre_session(session, request.user)
                messages.success(request, 'Simulation reprise.')
            elif action == 'stop' and session:
                arreter_session(session, request.user)
                messages.warning(request, 'Simulation arrêtée.')
            elif action == 'restart' and session:
                scenario = session.scenario
                intervalle = session.intervalle_s
                arreter_session(session, request.user)
                demarrer_session(request.user, scenario, intervalle)
                messages.success(request, 'Simulation redémarrée.')
            else:
                messages.error(request, 'Action inconnue ou aucune session active.')
        except ValueError as e:
            messages.error(request, str(e))
        return redirect('env_controle')
    return render(request, 'environnement/controle.html', {
        'session': session_courante(),
        'scenarios': ScenarioSimulation.objects.filter(actif=True),
        'capteurs': CapteurEnvironnemental.objects.select_related('module', 'station', 'type_capteur'),
        'journaux': JournalSysteme.objects.select_related('capteur')[:30],
    })


@login_required
def scenarios(request):
    if request.method == 'POST':
        if not request.user.est_admin:
            messages.error(request, 'Seul un administrateur peut lancer un scénario.')
            return redirect('env_scenarios')
        code = request.POST.get('scenario')
        intervalle = request.POST.get('intervalle') or 10
        try:
            session = lancer_scenario(request.user, code, intervalle)
            messages.success(request, f'Scénario « {session.scenario.nom} » démarré.')
            return redirect('env_controle')
        except ValueError as e:
            messages.error(request, str(e))
    liste = ScenarioSimulation.objects.filter(actif=True).select_related('module')
    return render(request, 'environnement/scenarios.html', {
        'scenarios': liste,
        'session': session_courante(),
    })


@login_required
def capteurs(request):
    if request.method == 'POST':
        if not request.user.est_admin:
            messages.error(request, 'Seul un administrateur peut modifier un capteur.')
            return redirect('env_capteurs')
        capteur = get_object_or_404(CapteurEnvironnemental, pk=request.POST.get('capteur'))
        action = request.POST.get('action')
        if action == 'basculer':
            capteur.etat = (CapteurEnvironnemental.INACTIF
                            if capteur.etat == CapteurEnvironnemental.ACTIF
                            else CapteurEnvironnemental.ACTIF)
            capteur.save(update_fields=['etat'])
            messages.success(request, f'Capteur « {capteur.nom} » : état {capteur.get_etat_display()}.')
        elif action == 'mesurer':
            try:
                mesure, _, _ = enregistrer_mesure(capteur, generer_valeur(capteur, effets('normal')),
                                                  source=CapteurEnvironnemental.SIMULE)
                messages.success(request, f'Mesure générée : {mesure.valeur} {mesure.unite}.')
            except ValueError as e:
                messages.error(request, str(e))
        return redirect('env_capteurs')
    qs = CapteurEnvironnemental.objects.select_related('module', 'station', 'type_capteur')
    module = request.GET.get('module')
    if module:
        qs = qs.filter(module__code=module)
    etat = request.GET.get('etat')
    if etat:
        qs = qs.filter(etat=etat)
    page = Paginator(qs, 30).get_page(request.GET.get('page'))
    return render(request, 'environnement/capteurs.html', {
        'page': page,
        'module_filtre': module or '',
        'etat_filtre': etat or '',
        'modules': ModuleEnvironnemental.objects.all(),
    })


@login_required
def alertes(request):
    if request.method == 'POST':
        alerte = get_object_or_404(AlerteEnvironnementale, pk=request.POST.get('alerte'))
        statut = request.POST.get('statut')
        try:
            marquer_alerte(alerte, statut, utilisateur=request.user)
            messages.success(request, 'Alerte mise à jour.')
        except ValueError as e:
            messages.error(request, str(e))
        return redirect('env_alertes')
    qs = AlerteEnvironnementale.objects.select_related('module', 'station', 'capteur')
    statut = request.GET.get('statut', '')
    niveau = request.GET.get('niveau', '')
    module = request.GET.get('module', '')
    if statut:
        qs = qs.filter(statut=statut)
    if niveau:
        qs = qs.filter(niveau=niveau)
    if module:
        qs = qs.filter(module__code=module)
    page = Paginator(qs, 25).get_page(request.GET.get('page'))
    actives = AlerteEnvironnementale.objects.filter(
        statut__in=[AlerteEnvironnementale.NOUVELLE, AlerteEnvironnementale.LUE])
    return render(request, 'environnement/alertes.html', {
        'page': page,
        'statut_filtre': statut,
        'niveau_filtre': niveau,
        'module_filtre': module,
        'modules': ModuleEnvironnemental.objects.all(),
        'nb_critiques': actives.filter(niveau=AlerteEnvironnementale.CRITIQUE).count(),
        'nb_nouvelles': actives.filter(statut=AlerteEnvironnementale.NOUVELLE).count(),
        'nb_avertissements': actives.filter(niveau=AlerteEnvironnementale.AVERTISSEMENT).count(),
    })


@login_required
def carte(request):
    return render(request, 'environnement/carte.html', {
        'stations': StationEnvironnementale.objects.count(),
        'donnees_carte': stats.donnees_carte(),
    })


@admin_requis
def journaux(request):
    qs = JournalSysteme.objects.select_related('capteur', 'utilisateur', 'session').order_by('-date', '-id_journal')
    niveau = request.GET.get('niveau', '')
    categorie = request.GET.get('categorie', '')
    if niveau:
        qs = qs.filter(niveau=niveau)
    if categorie:
        qs = qs.filter(categorie=categorie)
    page = Paginator(qs, 40).get_page(request.GET.get('page'))
    return render(request, 'environnement/journaux.html', {
        'page': page,
        'niveau_filtre': niveau,
        'categorie_filtre': categorie,
        'categories': JournalSysteme.objects.values_list('categorie', flat=True).distinct().order_by('categorie'),
    })
