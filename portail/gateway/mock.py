"""Connecteur simulé : rien ne sort du prototype, chaque appel est tracé dans le journal."""

from .base import EQUIPE_FICTIVE, BaseGateway


class MockGateway(BaseGateway):
    nom = "simulé"

    def creer_devis(self, commande):
        ref = f"S{commande.pk:05d}"
        self.tracer(commande, "odoo", "Devis créé (sale.order brouillon)",
                    f"{ref} · {commande.nb_convives} × {commande.formule.nom}")
        return ref

    def envoyer_devis(self, commande, lien):
        self.tracer(commande, "email", "Devis envoyé au client",
                    f"Lien d'acceptation : {lien}")

    def confirmer_commande(self, commande):
        self.tracer(commande, "odoo", "Commande confirmée (action_confirm)",
                    f"{commande.odoo_ref} · ordres de fabrication et achats générés")

    def reviser_commande(self, commande, motif):
        self.tracer(commande, "odoo", f"Nouvelle révision v{commande.version} (OCA sale_order_revision)",
                    f"{commande.nb_convives} convives · {motif}")

    def annuler_commande(self, commande, motif):
        self.tracer(commande, "odoo", "Commande annulée (action_cancel)", f"{commande.odoo_ref} · {motif}")

    def ouvrir_modification(self, commande, modif, departements):
        self.tracer(commande, "odoo", "Révision ouverte (OCA sale_order_revision)",
                    f"{modif.nb_avant} → {modif.nb_apres} convives · accords demandés (OCA tier validation)")
        return None

    def decider_accord(self, accord):
        pass

    def arbitrer(self, modif, accepte, commentaire):
        pass

    def retirer_modification(self, modif, motif):
        self.tracer(modif.commande, "odoo", "Révision ramenée au nombre confirmé", motif)

    def reporter(self, commande, motif):
        self.tracer(commande, "odoo", "Report : nouvelle révision (OCA sale_order_revision)", motif)
        return None

    def changer_date_devis(self, commande, motif):
        self.tracer(commande, "odoo", "Date du devis mise à jour", motif)

    def creer_facture(self, commande):
        ref = f"FAC/{commande.date_evenement.year}/{commande.pk:05d}"
        if commande.client.peppol_id:
            canal = "Peppol"
            self.tracer(commande, "peppol", "Facture envoyée via Peppol (account_peppol)",
                        f"{ref} → {commande.client.peppol_id}")
        else:
            canal = "E-mail (PDF)"
            self.tracer(commande, "email", "Facture envoyée par e-mail", ref)
        return ref, canal

    def transmettre_besoin_personnel(self, commande, postes):
        from ..models import Mission

        noms = dict(Mission.POSTES)
        detail = ", ".join(f"{noms.get(p, p)} : {n}" for p, n in postes.items())
        self.tracer(commande, "shyfter", "Besoin en personnel transmis à Shyfter", detail)

    def personnes_disponibles(self, commande, poste):
        return list(EQUIPE_FICTIVE.get(poste, []))

    def envoyer_lien_mission(self, mission, lien):
        self.tracer(mission.commande, "message", f"Lien de mission envoyé à {mission.personne}",
                    f"SMS / WhatsApp : {lien}")
