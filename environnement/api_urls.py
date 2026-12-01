from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api_views

router = DefaultRouter()
router.include_root_view = False
router.register('capteurs', api_views.CapteurViewSet, basename='env-api-capteur')
router.register('alertes', api_views.AlerteViewSet, basename='env-api-alerte')
router.register('scenarios', api_views.ScenarioViewSet, basename='env-api-scenario')
router.register('stations', api_views.StationViewSet, basename='env-api-station')

urlpatterns = [
    path('', api_views.racine, name='env-api-racine'),
    path('public/', api_views.public_data, name='env-api-public'),
    path('dashboard/', api_views.dashboard, name='env-api-dashboard'),
    path('modules/', api_views.modules, name='env-api-modules'),
    path('modules/<slug:code>/', api_views.module_detail, name='env-api-module'),
    path('series/', api_views.serie, name='env-api-serie'),
    path('control/', api_views.control, name='env-api-control'),
    path('mesures/', api_views.ingestion, name='env-api-ingestion'),
    path('journaux/', api_views.journaux, name='env-api-journaux'),
    path('carte/', api_views.carte, name='env-api-carte'),
    path('', include(router.urls)),
]
