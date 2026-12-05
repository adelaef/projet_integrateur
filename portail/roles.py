"""Rôles du portail et leurs actions rapides (≤ 3 clics, retour PV n°8).

Prototype : le rôle se choisit dans le sélecteur. En production, il viendrait
du compte de la personne (Django auth / groupes) ; externes et clients n'ont pas
de compte, ils reçoivent un lien signé.
"""

ROLES = {
    "commercial": {
        "label": "Commercial",
        "actions": [
            ("Nouvelle demande", "portail:demande_nouvelle"),
            ("Devis à envoyer", "portail:commercial_devis"),
            ("Commandes à confirmer", "portail:commercial_confirmer"),
            ("Modifier une commande", "portail:commandes"),
        ],
    },
    "cuisine": {
        "label": "Cuisine",
        "departement": "cuisine",
        "actions": [
            ("Ma production de la semaine", "portail:production"),
            ("Mes achats", "portail:achats"),
            ("Accords à donner", "portail:accords"),
        ],
    },
    "magasin": {
        "label": "Magasin",
        "departement": "magasin",
        "actions": [
            ("Matériel à préparer", "portail:materiel"),
            ("Accords à donner", "portail:accords"),
        ],
    },
    "rh": {
        "label": "RH",
        "departement": "rh",
        "actions": [
            ("Besoins en personnel", "portail:rh_besoins"),
            ("Missions non confirmées", "portail:rh_missions"),
            ("Accords à donner", "portail:accords"),
        ],
    },
    "evenementiel": {
        "label": "Événementiel",
        "departement": "evenementiel",
        "actions": [
            ("Mes événements", "portail:commandes"),
            ("Accords à donner", "portail:accords"),
        ],
    },
    "facturation": {
        "label": "Facturation",
        "actions": [("Commandes à facturer", "portail:facturation")],
    },
    "direction": {
        "label": "Direction",
        "actions": [
            ("Activité de la semaine", "portail:direction"),
            ("Refus à arbitrer", "portail:arbitrages"),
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


def role_courant(request):
    role = request.session.get("role")
    return role if role in ROLES else None
