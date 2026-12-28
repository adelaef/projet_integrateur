"""Interface commune des connecteurs (ce que le portail attend des systèmes externes)."""

from ..models import JournalIntegration

# Équipe fictive renvoyée par la simulation de Shyfter (aucune donnée réelle, C8).
EQUIPE_FICTIVE = {
    "serveur": ["Lina D.", "Tom V.", "Sara M.", "Yanis B.", "Emma L.", "Noah P.", "Inès R.",
                "Hugo C.", "Léa F.", "Adam K.", "Zoé T.", "Rayan G."],
    "maitre_hotel": ["Sophie H.", "Marc E."],
    "chauffeur": ["Karim A.", "Paul W."],
    "commis": ["Nina S.", "Lucas J.", "Maya O."],
}


class BaseGateway:
    nom = "base"

    def tracer(self, commande, systeme, action, detail="", ok=True):
        JournalIntegration.objects.create(
            commande=commande, systeme=systeme, action=action, detail=detail, ok=ok
        )

    # Odoo : ventes
    def creer_devis(self, commande):
        raise NotImplementedError

    def envoyer_devis(self, commande, lien):
        raise NotImplementedError

    def confirmer_commande(self, commande):
        raise NotImplementedError

    def reviser_commande(self, commande, motif):
        raise NotImplementedError

    def annuler_commande(self, commande, motif):
        raise NotImplementedError

    # Modification tardive : révision + circuit d'accord (OCA) ; retournent la nouvelle référence ou None
    def ouvrir_modification(self, commande, modif, departements):
        raise NotImplementedError

    def decider_accord(self, accord):
        raise NotImplementedError

    def arbitrer(self, modif, accepte, commentaire):
        raise NotImplementedError

    def retirer_modification(self, modif, motif):
        raise NotImplementedError

    def reporter(self, commande, motif):
        raise NotImplementedError

    def changer_date_devis(self, commande, motif):
        raise NotImplementedError

    def enregistrer_client(self, client, ancien_nom=None):
        """Crée ou met à jour la fiche dans l'ERP. Sans effet avec le connecteur simulé."""
        return None

    def url_commande(self, commande):
        return None

    def etat_modules(self, noms):
        """État d'installation des modules {nom: 'installed'...} ; None si le connecteur est simulé."""
        return None

    def creer_facture(self, commande):
        raise NotImplementedError

    # Shyfter : personnel
    def transmettre_besoin_personnel(self, commande, postes):
        raise NotImplementedError

    def personnes_disponibles(self, commande, poste):
        raise NotImplementedError

    # Messages : SMS / WhatsApp
    def envoyer_lien_mission(self, mission, lien):
        raise NotImplementedError
