"""Le choix des modules : ce qui vient d'Odoo, de l'OCA, ce qu'on garde, ce que fait le portail.

Page « Architecture et modules » : l'état « installé » est lu en direct dans Odoo quand
le connecteur est branché (ERP_GATEWAY=odoo).
"""

# (nom technique, nom affiché, ce que ça fait pour Traiteur Géraldine, où on le voit dans le portail)
ODOO = [
    ("contacts", "Contacts", "Les fiches clients : coordonnées, identifiant Peppol, historique.", "Fiches clients"),
    ("sale_management", "Ventes", "Devis, bons de commande, envoi au client, confirmation.", "Nouvelle demande, Devis à envoyer, Confirmer"),
    ("account", "Facturation", "Facture générée depuis la commande, suivi des paiements.", "Facturation"),
    ("l10n_be", "Comptabilité belge", "Plan comptable, TVA et formats belges.", "Facturation"),
    ("account_peppol", "Peppol", "Envoi des factures par le réseau Peppol (B2B).", "Facturation (canal d'envoi)"),
    ("mrp", "Fabrication", "Recettes (nomenclatures) et ordres de fabrication des sandwichs.", "Écran Cuisine"),
    ("purchase", "Achats", "Commandes aux fournisseurs selon les besoins calculés.", "Écran Magasin"),
    ("stock", "Inventaire", "Stock, routes « à la commande », mouvements.", "Écran Magasin"),
]

OCA = [
    ("sale_order_revision", "Révisions de commande",
     "Chaque modification crée une version (S00034-01) ; l'ancienne est annulée mais gardée.",
     "Historique des versions (v1, v2, v3)"),
    ("sale_exception", "Règles CGV",
     "Alerte quand une modification est trop tardive (< 5 jours) ou trop forte (> 30 %) ; la direction peut passer outre.",
     "Contrôles CGV, arbitrage de la direction"),
    ("sale_tier_validation", "Circuit d'accord",
     "Une étape d'accord par département (cuisine, magasin, RH, événementiel).",
     "Accords à donner, arbitrage de la direction"),
    ("mrp_bom_line_formula_quantity", "Recettes à formule",
     "Quantité de baguettes calculée par formule : 1 baguette pour 6 convives, arrondi au-dessus.",
     "Besoins de la cuisine"),
]

CONSERVE = [
    ("shyfter", "Shyfter", "Disponibilités et affectation des flexis : on le garde, ça évite de payer des utilisateurs Odoo pour les extras.",
     "Écran RH, fiche mission par lien"),
]

# Modules que la direction peut activer ou désactiver : l'écran correspondant apparaît ou disparaît du portail.
OPTIONNELS = {"contacts": "Fiches clients", "account": "Facturation", "purchase": "Achats", "stock": "Matériel", "mrp": "Production",
              "shyfter": "Personnel (RH)",
              "poche": "Vue de poche"}
# Ces modules suivent un autre : ils n'ont pas d'interrupteur à eux.
SUIT = {"l10n_be": "account", "account_peppol": "account"}
# Écran du portail -> module dont il dépend.
ECRANS = {"portail:clients": "contacts", "portail:facturation": "account", "portail:production": "mrp", "portail:achats": "purchase",
          "portail:materiel": "stock", "portail:rh_besoins": "shyfter", "portail:rh_missions": "shyfter",
          "portail:poche": "poche"}


def desactives():
    """Modules désactivés par la direction (par défaut tout est actif)."""
    from .models import ModuleChoisi

    return set(ModuleChoisi.objects.filter(actif=False).values_list("technique", flat=True))


def actif(technique, off=None):
    technique = SUIT.get(technique, technique)
    return technique not in (desactives() if off is None else off)


def ecran_actif(route, off=None):
    module = ECRANS.get(route)
    return module is None or actif(module, off)

PORTAIL = [
    ("Vue de poche (optionnelle)", "Un seul écran à gros boutons pour le terrain, sur les mêmes données que le reste.", "Cuisine, magasin, RH, événementiel"),
    ("Accueil par rôle", "2 à 4 actions par métier, sans passer par un menu de modules.", "Tous les rôles"),
    ("Liens uniques (client, extra)", "Pas de compte à créer : un lien avec un jeton suffit pour valider un devis ou lire sa mission.", "Client, externe"),
    ("Fiche mission sur téléphone", "L'extra voit son horaire, son lieu et sa tenue ; tout changement lui est renvoyé.", "Externe"),
    ("Journal des échanges", "Trace de chaque appel à Odoo, Shyfter et aux messages.", "Pied de page"),
]


def catalogue(etats):
    """Ajoute l'état d'installation (None = inconnu : connecteur simulé ou Odoo injoignable)."""
    off = desactives()

    def avec_etat(lignes):
        return [{"technique": t, "nom": n, "role": r, "ecran": e, "etat": (etats or {}).get(t),
                 "interrupteur": t in OPTIONNELS, "suit": OPTIONNELS.get(SUIT.get(t, "")),
                 "actif": actif(t, off)} for t, n, r, e in lignes]

    conserve = [{"technique": t, "nom": n, "role": r, "ecran": e, "interrupteur": t in OPTIONNELS,
                 "actif": actif(t, off)} for t, n, r, e in CONSERVE]
    return {"odoo": avec_etat(ODOO), "oca": avec_etat(OCA), "conserve": conserve}


# --- Lanceur d'applications (grille d'icônes, comme l'écran d'accueil d'Odoo) --------------------------
# (technique, nom affiché, fichier d'icône dans portail/static/portail/apps/, écran du portail associé)
LANCEUR = [
    ("Apps Odoo", [
        ("contacts", "Contacts", "contacts.svg", "portail:clients"),
        ("sale_management", "Ventes", "sale_management.svg", "portail:commandes"),
        ("account", "Facturation", "account.svg", "portail:facturation"),
        ("purchase", "Achats", "purchase.svg", "portail:achats"),
        ("stock", "Inventaire", "stock.svg", "portail:materiel"),
        ("mrp", "Fabrication", "mrp.svg", "portail:production"),
    ]),
    ("Modules OCA", [
        ("sale_order_revision", "Révisions", "sale_order_revision.png", "portail:commandes"),
        ("sale_exception", "Règles CGV", "sale_exception.png", "portail:arbitrages"),
        ("sale_tier_validation", "Accords", "sale_tier_validation.png", "portail:accords"),
        ("mrp_bom_line_formula_quantity", "Recettes à formule", "mrp_bom_line_formula_quantity.png", "portail:production"),
    ]),
    ("Conservé", [
        ("shyfter", "Shyfter", "shyfter.png", "portail:rh_besoins"),
    ]),
    ("Notre code", [
        ("portail", "Portail métier", "portail.svg", "portail:accueil"),
        ("poche", "Vue de poche", "poche.svg", "portail:poche"),
    ]),
]
# Icônes qui ont déjà leur propre fond arrondi : elles remplissent toute la tuile.
PLEIN = {"shyfter"}
# Ce que contient une app, en une ligne sous l'icône.
DETAIL = {
    "account": "avec comptabilité belge et Peppol",
    "sale_management": "devis, commandes",
    "contacts": "fiches clients",
    "stock": "stock, routes à la commande",
    "mrp": "recettes, ordres de fabrication",
    "purchase": "commandes fournisseurs",
    "sale_order_revision": "une version par modification",
    "sale_exception": "modification hors ± 15 personnes ou après J-8",
    "sale_tier_validation": "un accord par département",
    "mrp_bom_line_formula_quantity": "1 baguette pour 6 convives",
    "shyfter": "personnel flexible",
    "portail": "un écran par rôle",
    "poche": "écran simplifié pour le terrain",
}


def lanceur(etats, routes_accessibles):
    """Groupes de tuiles : icône, état (installé, actif) et lien vers l'écran si le rôle y a accès."""
    off = desactives()
    groupes = []
    for titre, tuiles in LANCEUR:
        out = []
        for technique, nom, icone, route in tuiles:
            out.append({
                "technique": technique, "nom": nom, "icone": f"portail/apps/{icone}",
                "detail": DETAIL.get(technique, ""), "route": route if route in routes_accessibles else None,
                "etat": (etats or {}).get(technique), "interrupteur": technique in OPTIONNELS,
                "actif": actif(technique, off), "plein": technique in PLEIN,
            })
        groupes.append({"titre": titre, "tuiles": out})
    return groupes


# --- Accueil = lanceur d'applications : une tuile par écran auquel le rôle a accès -------------------
# route -> (icône, nom de l'app affiché sous le libellé)
ICONE_ECRAN = {
    "portail:demande_nouvelle": ("sale_management.svg", "Ventes"),
    "portail:commercial_devis": ("sale_management.svg", "Ventes"),
    "portail:commercial_confirmer": ("sale_management.svg", "Ventes"),
    "portail:commandes": ("sale_management.svg", "Ventes"),
    "portail:facturation": ("account.svg", "Facturation"),
    "portail:clients": ("contacts.svg", "Contacts"),
    "portail:achats": ("purchase.svg", "Achats"),
    "portail:materiel": ("stock.svg", "Inventaire"),
    "portail:production": ("mrp.svg", "Fabrication"),
    "portail:accords": ("sale_tier_validation.png", "Accords (OCA)"),
    "portail:arbitrages": ("sale_exception.png", "Règles CGV (OCA)"),
    "portail:direction": ("dashboard.svg", "Tableau de bord"),
    "portail:rh_besoins": ("shyfter.png", "Shyfter"),
    "portail:rh_missions": ("shyfter.png", "Shyfter"),
    "portail:modules": ("apps.svg", "Apps"),
    "portail:poche": ("poche.svg", "Vue de poche"),
}
PLEIN_FICHIERS = {"shyfter.png"}


def tuiles_accueil(actions, direction=False):
    """Tuiles de l'accueil pour les actions d'un rôle (déjà filtrées par modules actifs)."""
    liste = list(actions)
    if direction:
        liste.append(("Applications", "portail:modules"))
    out = []
    for label, route in liste:
        icone, app = ICONE_ECRAN.get(route, ("portail.svg", "Portail"))
        out.append({"label": label, "route": route, "icone": f"portail/apps/{icone}", "app": app,
                    "plein": icone in PLEIN_FICHIERS})
    return out
