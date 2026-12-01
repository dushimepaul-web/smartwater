from django.urls import include, path

from . import views

urlpatterns = [
    path('', views.dashboard, name='env_dashboard'),
    path('public/', views.public_dashboard, name='env_public'),
    path('modules/<slug:code>/', views.module_detail, name='env_module'),
    path('controle/', views.controle, name='env_controle'),
    path('scenarios/', views.scenarios, name='env_scenarios'),
    path('capteurs/', views.capteurs, name='env_capteurs'),
    path('alertes/', views.alertes, name='env_alertes'),
    path('carte/', views.carte, name='env_carte'),
    path('journaux/', views.journaux, name='env_journaux'),
    path('api/', include('environnement.api_urls')),
]
