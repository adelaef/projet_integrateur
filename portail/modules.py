"""Le choix des modules : ce qui vient d'Odoo, de l'OCA, ce qu'on garde, ce que fait le portail.

Page « Architecture et modules » : l'état « installé » est lu en direct dans Odoo quand
le connecteur est branché (ERP_GATEWAY=odoo).
"""

# (nom technique, nom affiché, ce que ça fait pour Traiteur Géraldine, où on le voit dans le portail)
ODOO = [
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
OPTIONNELS = {"account": "Facturation", "purchase": "Achats", "stock": "Matériel", "mrp": "Production",
              "shyfter": "Personnel (RH)"}
# Ces modules suivent un autre : ils n'ont pas d'interrupteur à eux.
SUIT = {"l10n_be": "account", "account_peppol": "account"}
# Écran du portail -> module dont il dépend.
ECRANS = {"portail:facturation": "account", "portail:production": "mrp", "portail:achats": "purchase",
          "portail:materiel": "stock", "portail:rh_besoins": "shyfter", "portail:rh_missions": "shyfter"}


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
