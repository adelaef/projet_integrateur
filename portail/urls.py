from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "portail"

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("connexion/", auth_views.LoginView.as_view(template_name="portail/connexion.html", redirect_authenticated_user=True), name="connexion"),
    path("connexion/demo/", views.connexion_demo, name="connexion_demo"),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="deconnexion"),
    path("role/", views.choisir_role, name="choisir_role"),
    path("commandes/", views.commandes, name="commandes"),
    path("commandes/<int:pk>/", views.commande_detail, name="commande"),
    path("commandes/<int:pk>/modifier/", views.modifier, name="modifier"),
    path("commandes/<int:pk>/apercu/", views.apercu_modification, name="apercu"),
    path("commandes/<int:pk>/envoyer-devis/", views.envoyer_devis, name="envoyer_devis"),
    path("commandes/<int:pk>/confirmer/", views.confirmer, name="confirmer"),
    path("commandes/<int:pk>/affecter/", views.rh_affecter, name="rh_affecter"),
    path("commandes/<int:pk>/annuler-reporter/", views.annuler_reporter, name="annuler_reporter"),
    path("commandes/<int:pk>/facturer/", views.facturer, name="facturer"),
    path("architecture/", views.modules, name="modules"),
    path("clients/", views.clients, name="clients"),
    path("clients/nouveau/", views.client_fiche, name="client_nouveau"),
    path("clients/<int:pk>/", views.client_fiche, name="client_fiche"),
    path("demande/", views.demande_nouvelle, name="demande_nouvelle"),
    path("commercial/devis/", views.commercial_devis, name="commercial_devis"),
    path("commercial/a-confirmer/", views.commercial_confirmer, name="commercial_confirmer"),
    path("modifications/<int:pk>/appliquer/", views.appliquer, name="appliquer"),
    path("modifications/<int:pk>/arbitrer/", views.arbitrer, name="arbitrer"),
    path("modifications/<int:pk>/retirer/", views.retirer, name="retirer"),
    path("poche/", views.poche, name="poche"),
    path("accords/", views.accords, name="accords"),
    path("accords/<int:pk>/", views.decider, name="decider"),
    path("direction/", views.direction, name="direction"),
    path("direction/arbitrages/", views.arbitrages, name="arbitrages"),
    path("cuisine/production/", views.production, name="production"),
    path("cuisine/achats/", views.achats, name="achats"),
    path("magasin/materiel/", views.materiel, name="materiel"),
    path("rh/besoins/", views.rh_besoins, name="rh_besoins"),
    path("rh/missions/", views.rh_missions, name="rh_missions"),
    path("facturation/", views.facturation, name="facturation"),
    path("journal/", views.journal, name="journal"),
    path("demo/client/", views.demo_client, name="demo_client"),
    path("demo/externe/", views.demo_externe, name="demo_externe"),
    # Liens publics signés (sans compte)
    path("c/<uuid:token>/", views.client_devis, name="client_devis"),
    path("m/<uuid:token>/", views.mission, name="mission"),
]
