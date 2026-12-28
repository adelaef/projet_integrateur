from django.conf import settings

from . import modules
from .models import Accord, Commande, Mission, Modification
from .roles import ROLES, ROLES_INTERNES, role_courant


def a_faire(role):
    """Nombre d'éléments en attente pour le badge du rôle."""
    dept = ROLES.get(role, {}).get("departement")
    n = 0
    if dept:
        n += Accord.objects.filter(departement=dept, decision=Accord.ATTENTE,
                                   modification__statut=Modification.EN_ACCORD).count()
    if role == "commercial":
        n += Commande.objects.filter(statut=Commande.DEMANDE).count()
        n += Modification.objects.filter(statut=Modification.PRETE).count()
    elif role == "direction":
        n += Modification.objects.filter(statut=Modification.A_ARBITRER).count()
    elif role == "rh":
        n += Mission.objects.filter(statut__in=[Mission.A_ENVOYER, Mission.DECLINEE],
                                    commande__statut__in=[Commande.CONFIRMEE, Commande.MODIF]).count()
    elif role == "facturation" and modules.actif("account"):
        n += Commande.objects.filter(statut=Commande.CONFIRMEE).count()
    return n


ICONES = {
    "portail:accueil": "accueil", "portail:demande_nouvelle": "plus", "portail:commercial_devis": "envoi",
    "portail:commercial_confirmer": "coche", "portail:commandes": "liste", "portail:production": "toque",
    "portail:achats": "panier", "portail:accords": "accord", "portail:poche": "mobile", "portail:materiel": "carton",
    "portail:rh_besoins": "equipe", "portail:rh_missions": "message", "portail:facturation": "facture",
    "portail:direction": "graphe", "portail:arbitrages": "balance", "portail:modules": "grille",
    "portail:journal": "horloge", "portail:clients": "fiche",
}
COURTS = {"Ma production de la semaine": "Production", "Nouvelle demande": "Demande", "Devis à envoyer": "Devis",
          "Commandes à confirmer": "Confirmer", "Modifier une commande": "Commandes", "Accords à donner": "Accords",
          "Matériel à préparer": "Matériel", "Besoins en personnel": "Personnel", "Missions non confirmées": "Missions",
          "Activité de la semaine": "Activité", "Refus à arbitrer": "Arbitrages", "Commandes à facturer": "Factures",
          "Ma vue de poche": "Poche", "Mes événements": "Événements", "Mes achats": "Achats",
          "Fiches clients": "Clients"}


def compteurs(role):
    """Pastilles du menu : ce qui attend une action, écran par écran."""
    dept = ROLES[role].get("departement")
    n = {}
    if dept:
        n["portail:accords"] = Accord.objects.filter(departement=dept, decision=Accord.ATTENTE,
                                                     modification__statut=Modification.EN_ACCORD).count()
    if role == "commercial":
        n["portail:commercial_devis"] = Commande.objects.filter(statut=Commande.DEMANDE).count()
        n["portail:commercial_confirmer"] = Modification.objects.filter(statut=Modification.PRETE).count()
    elif role == "direction":
        n["portail:arbitrages"] = Modification.objects.filter(statut=Modification.A_ARBITRER).count()
    elif role == "facturation":
        n["portail:facturation"] = Commande.objects.filter(statut=Commande.CONFIRMEE).count()
    return n


def navigation(request, role):
    off = modules.desactives()
    courant = request.resolver_match.view_name if request.resolver_match else ""
    badges = compteurs(role)

    def item(label, route):
        return {"label": label, "court": COURTS.get(label, label), "route": route, "n": badges.get(route, 0),
                "icone": ICONES.get(route, "liste"), "actif": route == courant}

    metier = [item(l, r) for l, r in ROLES[role]["actions"] if modules.ecran_actif(r, off)]
    routes = {i["route"] for i in metier}
    general = [item(l, r) for l, r in (("Commandes", "portail:commandes"), ("Applications", "portail:modules"),
                                       ("Journal", "portail:journal")) if r not in routes]
    # Barre du bas (mobile) : accueil, ce qui attend d'abord, puis les commandes.
    prioritaires = sorted(metier, key=lambda i: not i["n"])[:3]
    bas = [item("Accueil", "portail:accueil")] + prioritaires
    return {"metier": metier, "general": general, "bas": bas, "accueil": item("Accueil", "portail:accueil")}


def role(request):
    r = role_courant(request)
    return {
        "role": r,
        "role_info": ROLES.get(r),
        "roles": ROLES,
        "a_faire": a_faire(r) if r else 0,
        "role_libre": settings.PORTAIL_ROLE_LIBRE,
        "demo": settings.PORTAIL_DEMO,
        "roles_demo": {k: ROLES[k] for k in ROLES_INTERNES},
        "nav": navigation(request, r) if r and r not in ("client", "externe") else None,
        "gateway_nom": "Odoo 18" if settings.ERP_GATEWAY == "odoo" else "simulé",
    }
