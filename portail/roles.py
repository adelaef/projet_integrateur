"""Rôles du portail et leurs actions rapides (≤ 3 clics, retour PV n°8).

Le rôle vient du compte de la personne : un groupe Django par rôle (le groupe porte la clé du rôle).
Le compte administrateur (superuser) agit comme la direction. Externes et clients n'ont pas
de compte, ils reçoivent un lien signé. Mode démo sans compte : PORTAIL_ROLE_LIBRE=1 (menu de rôles).
"""

ROLES = {
    "commercial": {
        "label": "Commercial",
        "actions": [
            ("Nouvelle demande", "portail:demande_nouvelle"),
            ("Devis à envoyer", "portail:commercial_devis"),
            ("Commandes à confirmer", "portail:commercial_confirmer"),
            ("Modifier une commande", "portail:commandes"),
            ("Fiches clients", "portail:clients"),
        ],
    },
    "cuisine": {
        "label": "Cuisine",
        "departement": "cuisine",
        "actions": [
            ("Ma production de la semaine", "portail:production"),
            ("Mes achats", "portail:achats"),
            ("Accords à donner", "portail:accords"),
            ("Ma vue de poche", "portail:poche"),
        ],
    },
    "magasin": {
        "label": "Magasin",
        "departement": "magasin",
        "actions": [
            ("Matériel à préparer", "portail:materiel"),
            ("Accords à donner", "portail:accords"),
            ("Ma vue de poche", "portail:poche"),
        ],
    },
    "rh": {
        "label": "RH",
        "departement": "rh",
        "actions": [
            ("Besoins en personnel", "portail:rh_besoins"),
            ("Missions non confirmées", "portail:rh_missions"),
            ("Accords à donner", "portail:accords"),
            ("Ma vue de poche", "portail:poche"),
        ],
    },
    "evenementiel": {
        "label": "Événementiel",
        "departement": "evenementiel",
        "actions": [
            ("Mes événements", "portail:commandes"),
            ("Accords à donner", "portail:accords"),
            ("Ma vue de poche", "portail:poche"),
        ],
    },
    "facturation": {
        "label": "Facturation",
        "actions": [("Commandes à facturer", "portail:facturation"), ("Fiches clients", "portail:clients")],
    },
    "direction": {
        "label": "Direction",
        "actions": [
            ("Activité de la semaine", "portail:direction"),
            ("Refus à arbitrer", "portail:arbitrages"),
            ("Fiches clients", "portail:clients"),
        ],
    },
    "client": {
        "label": "Client (lien reçu)",
        "actions": [("Mon devis", "portail:demo_client")],
    },
    "externe": {
        "label": "Externe (lien reçu)",
        "actions": [("Ma mission", "portail:demo_externe")],
    },
}

ROLES_INTERNES = [k for k in ROLES if k not in ("client", "externe")]


def role_du_compte(user):
    """Rôle d'un utilisateur connecté d'après ses groupes (None s'il n'en a aucun)."""
    if not user.is_authenticated:
        return None
    noms = set(user.groups.values_list("name", flat=True))
    for cle in ROLES_INTERNES:
        if cle in noms:
            return cle
    return "direction" if user.is_superuser else None


def role_courant(request):
    from django.conf import settings

    role = role_du_compte(request.user)
    if role is None and settings.PORTAIL_ROLE_LIBRE:
        role = request.session.get("role")
    return role if role in ROLES else None
