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
        "gateway_nom": "Odoo 18" if settings.ERP_GATEWAY == "odoo" else "simulé",
    }
