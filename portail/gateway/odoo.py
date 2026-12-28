"""Connecteur Odoo 18 (JSON-RPC, API externe du plan Custom ou Community).

Chaque étape du parcours écrit dans Odoo et utilise les modules OCA :
- versions : ``sale_order_revision`` (S00005 → S00005-01, l'ancienne version reste consultable) ;
- circuit d'accord : ``base_tier_validation`` + ``sale_tier_validation`` (une étape par département,
  validée par le compte Odoo du département) ;
- contrôle CGV : ``sale_exception`` (règle « modification hors CGV : ± 15 personnes, jusqu'à J-8 ») ;
- recette des baguettes : ``mrp_bom_line_formula_quantity`` (calculée à la confirmation).

Shyfter et les SMS restent simulés tant que les clés d'API ne sont pas fournies.
Configuration de l'Odoo de démo : ``python manage.py setup_odoo``. Données fictives uniquement (C8).
"""

import json
import urllib.request

from django.conf import settings

from .mock import MockGateway

# login Odoo → libellé, pour chaque département qui donne son accord
DEPARTEMENTS_ODOO = {"cuisine": "Cuisine", "magasin": "Magasin", "rh": "RH", "evenementiel": "Événementiel"}


class OdooError(Exception):
    pass


class OdooGateway(MockGateway):
    nom = "Odoo 18"
    _uids = {}

    def __init__(self):
        self.url = settings.ODOO_URL.rstrip("/") + "/jsonrpc"
        self.db = settings.ODOO_DB

    # --- Transport --------------------------------------------------------------------------

    def _call(self, service, method, *args):
        payload = {"jsonrpc": "2.0", "method": "call", "id": 1,
                   "params": {"service": service, "method": method, "args": args}}
        req = urllib.request.Request(self.url, json.dumps(payload).encode(),
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.load(resp)
        if data.get("error"):
            raise OdooError(data["error"].get("data", {}).get("message", data["error"]))
        return data.get("result")

    def _identifiants(self, login=None):
        """Compte technique du portail par défaut ; compte du département pour un accord."""
        if login is None:
            return settings.ODOO_USER, settings.ODOO_API_KEY
        return login, settings.ODOO_DEMO_PASSWORD_PREFIX + login

    def _uid_de(self, login=None):
        user, mdp = self._identifiants(login)
        cle = (self.db, user)
        if cle not in self._uids:
            uid = self._call("common", "login", self.db, user, mdp)
            if not uid:
                raise OdooError(f"Authentification Odoo refusée pour {user}")
            self._uids[cle] = uid
        return self._uids[cle]

    @property
    def uid(self):
        return self._uid_de()

    def execute(self, model, method, *args, **kwargs):
        return self.execute_as(None, model, method, *args, **kwargs)

    def execute_as(self, login, model, method, *args, **kwargs):
        return self._call("object", "execute_kw", self.db, self._uid_de(login), self._identifiants(login)[1],
                          model, method, list(args), kwargs)

    # --- Outils -------------------------------------------------------------------------------

    def _partner_id(self, client):
        ids = self.execute("res.partner", "search", [["name", "=", client.nom]], limit=1)
        if ids:
            return ids[0]
        return self.execute("res.partner", "create", {
            "name": client.nom, "email": client.email or False,
            "is_company": client.type != "particulier"})

    def enregistrer_client(self, client, ancien_nom=None):
        vals = {"name": client.nom, "email": client.email or False, "phone": client.telephone or False,
                "street": client.adresse or False, "comment": client.notes or False,
                "is_company": client.type != "particulier"}
        ids = self.execute("res.partner", "search", [["name", "=", ancien_nom or client.nom]], limit=1)
        if ids:
            self.execute("res.partner", "write", ids, vals)
            return ids[0]
        return self.execute("res.partner", "create", vals)

    def _product_id(self, formule):
        ids = self.execute("product.product", "search", [["name", "=", formule.nom]], limit=1)
        if ids:
            return ids[0]
        return self.execute("product.product", "create", {
            "name": formule.nom, "list_price": float(formule.prix_par_convive), "type": "service",
            "invoice_policy": "order"})

    def _order_id(self, commande):
        ids = self.execute("sale.order", "search", [["name", "=", commande.odoo_ref]], limit=1)
        if not ids:
            raise OdooError(f"Commande Odoo {commande.odoo_ref} introuvable")
        return ids[0]

    def _nom(self, order_id):
        return self.execute("sale.order", "read", [order_id], fields=["name"])[0]["name"]

    def _ecrire_ligne(self, order_id, **vals):
        lignes = self.execute("sale.order.line", "search", [["order_id", "=", order_id],
                                                            ["display_type", "=", False]], limit=1)
        if lignes:
            self.execute("sale.order.line", "write", lignes, vals)

    def _ligne_supplement(self, order_id, montant):
        """Surfacturation hors CGV : une ligne de service à part, reprise sur la facture."""
        nom = "Supplément modification hors CGV"
        ids = self.execute("product.product", "search", [["name", "=", nom]], limit=1)
        produit = ids[0] if ids else self.execute("product.product", "create", {
            "name": nom, "type": "service", "invoice_policy": "order"})
        lignes = self.execute("sale.order.line", "search", [["order_id", "=", order_id],
                                                            ["product_id", "=", produit]])
        vals = {"price_unit": montant, "product_uom_qty": 1 if montant else 0}
        if lignes:
            self.execute("sale.order.line", "write", lignes, vals)
        elif montant:
            self.execute("sale.order.line", "create", {"order_id": order_id, "product_id": produit,
                                                        "sequence": 100, **vals})

    def _nouvelle_revision(self, commande):
        """OCA sale_order_revision : la version confirmée est annulée et archivée, une copie
        S0000X-0N est créée en brouillon. Retourne l'id de la nouvelle révision."""
        ancien = self._order_id(commande)
        self._annuler(commande, ancien)
        self.execute("sale.order", "create_revision", [ancien])
        rev = self.execute("sale.order", "read", [ancien], fields=["current_revision_id"],
                           context={"active_test": False})[0]["current_revision_id"][0]
        self.execute("sale.order", "write", [rev], {"x_circuit_accord": False})  # pas hérité de l'ancienne
        return rev

    def _annuler(self, commande, order_id):
        """Annule la commande et ses ordres de fabrication (Odoo ne le fait pas seul pour les
        fabrications lancées à la commande) : seule la version en vigueur reste en production."""
        self.execute("sale.order", "action_cancel", [order_id], context={"disable_cancel_warning": True})
        fabrications = self.execute("mrp.production", "search", [["origin", "=", commande.odoo_ref],
                                                                 ["state", "not in", ["done", "cancel"]]])
        if fabrications:
            self.execute("mrp.production", "action_cancel", fabrications)

    def _confirmer(self, order_id):
        try:
            self.execute("sale.order", "action_confirm", [order_id])
        except OdooError as e:
            raise OdooError(f"Odoo refuse la confirmation : {e}") from e

    def _noter(self, order_id, texte, login=None):
        self.execute_as(login, "sale.order", "message_post", [order_id], body=texte)

    # --- Parcours -----------------------------------------------------------------------------

    def creer_devis(self, commande):
        order_id = self.execute("sale.order", "create", {
            "partner_id": self._partner_id(commande.client),
            "client_order_ref": commande.reference or False,
            "commitment_date": commande.date_evenement.isoformat() + " 12:00:00",
            "order_line": [(0, 0, {"product_id": self._product_id(commande.formule),
                                   "product_uom_qty": commande.nb_convives})],
        })
        name = self._nom(order_id)
        self.tracer(commande, "odoo", "Devis créé dans Odoo (Ventes)", f"{name} · {commande.nb_convives} convives")
        return name

    def envoyer_devis(self, commande, lien):
        self.execute("sale.order", "action_quotation_sent", [self._order_id(commande)])
        super().envoyer_devis(commande, lien)

    def confirmer_commande(self, commande):
        self._confirmer(self._order_id(commande))
        self.tracer(commande, "odoo", "Commande confirmée dans Odoo",
                    f"{commande.odoo_ref} · ordres de fabrication (recette des baguettes) générés")

    def ouvrir_modification(self, commande, modif, departements):
        """Nouvelle révision avec le nouveau nombre, soumise au circuit d'accord (OCA)."""
        rev = self._nouvelle_revision(commande)
        self._ecrire_ligne(rev, product_uom_qty=modif.nb_apres)
        if not departements:  # dans les CGV : pas de circuit, confirmée juste après
            name = self._nom(rev)
            self.tracer(commande, "odoo", "Révision ouverte (OCA sale_order_revision)",
                        f"{name} · {modif.nb_avant} → {modif.nb_apres} convives · sans accord")
            return name
        self.execute("sale.order", "write", [rev], {"x_circuit_accord": True})
        self._ligne_supplement(rev, float(commande.supplement_htva) + modif.controles.get("supplement_htva", 0))
        self.execute("sale.order", "request_validation", [rev])
        for login, nom in DEPARTEMENTS_ODOO.items():
            if login not in departements:
                self.execute_as(login, "sale.order", "validate_tier", [rev])
                self._noter(rev, f"{nom} : non concerné par cette modification (calcul du portail).", login)
        name = self._nom(rev)
        self.tracer(commande, "odoo", "Révision ouverte (OCA sale_order_revision)",
                    f"{name} · {modif.nb_avant} → {modif.nb_apres} convives · accords demandés (OCA tier validation)")
        return name

    def decider_accord(self, accord):
        commande, login = accord.modification.commande, accord.departement
        order_id = self._order_id(commande)
        accepte = accord.decision == accord.ACCEPTE
        self.execute_as(login, "sale.order", "validate_tier" if accepte else "reject_tier", [order_id])
        if accord.commentaire:
            self._noter(order_id, f"{accord.get_departement_display()} : {accord.commentaire}", login)
        self.tracer(commande, "odoo", f"Accord {accord.get_departement_display().lower()} "
                                      + ("validé" if accepte else "refusé") + " dans Odoo", commande.odoo_ref)

    def _revenir_au_nombre_confirme(self, modif):
        order_id = self._order_id(modif.commande)
        self._ecrire_ligne(order_id, product_uom_qty=modif.nb_avant)
        self._ligne_supplement(order_id, float(modif.commande.supplement_htva))

    def _valider_par_la_direction(self, order_id, relancer):
        if relancer:
            self.execute_as("direction", "sale.order", "restart_validation", [order_id])
            self.execute_as("direction", "sale.order", "request_validation", [order_id])
        self.execute_as("direction", "sale.order", "validate_tier", [order_id])
        self.execute("sale.order", "write", [order_id], {"ignore_exception": True})

    def arbitrer(self, modif, accepte, commentaire):
        """La direction tranche : elle fait partie de chaque groupe d'accord et peut passer outre
        une règle CGV (OCA sale_exception, case « ignorer l'exception »)."""
        commande = modif.commande
        order_id = self._order_id(commande)
        if not accepte:
            self._revenir_au_nombre_confirme(modif)
        refus = self.execute("sale.order", "read", [order_id], fields=["rejected"])[0]["rejected"]
        self._valider_par_la_direction(order_id, refus or not accepte)
        decision = "accepte" if accepte else f"refuse : retour à {modif.nb_avant} convives"
        self._noter(order_id, f"Arbitrage de la direction : {decision}. {commentaire}".strip(), "direction")
        if not accepte:
            self._confirmer(order_id)
        self.tracer(commande, "odoo", f"Arbitrage de la direction enregistré dans Odoo ({decision})", commande.odoo_ref)

    def retirer_modification(self, modif, motif):
        commande = modif.commande
        order_id = self._order_id(commande)
        self._revenir_au_nombre_confirme(modif)
        self._valider_par_la_direction(order_id, relancer=True)
        self._noter(order_id, f"Modification retirée, retour à {modif.nb_avant} convives : {motif}")
        self._confirmer(order_id)
        self.tracer(commande, "odoo", "Révision ramenée au nombre confirmé", f"{commande.odoo_ref} · {motif}")

    def reviser_commande(self, commande, motif):
        """Le commercial confirme la révision validée : Odoo recalcule production et achats."""
        order_id = self._order_id(commande)
        # Accords obtenus : l'alerte « hors CGV » (sale_exception) est levée pour confirmer.
        self.execute("sale.order", "write", [order_id], {"ignore_exception": True})
        self._confirmer(order_id)
        self.tracer(commande, "odoo", f"Révision v{commande.version} confirmée dans Odoo",
                    f"{commande.odoo_ref} · {commande.nb_convives} convives · {motif}")

    def reporter(self, commande, motif):
        """Report d'une commande confirmée : nouvelle révision à la nouvelle date, confirmée."""
        rev = self._nouvelle_revision(commande)
        self.execute("sale.order", "write", [rev], {
            "commitment_date": commande.date_evenement.isoformat() + " 12:00:00"})
        self._noter(rev, motif)
        self._confirmer(rev)
        name = self._nom(rev)
        self.tracer(commande, "odoo", "Report : nouvelle révision confirmée (OCA sale_order_revision)",
                    f"{name} · {motif}")
        return name

    def changer_date_devis(self, commande, motif):
        order_id = self._order_id(commande)
        self.execute("sale.order", "write", [order_id], {
            "commitment_date": commande.date_evenement.isoformat() + " 12:00:00"})
        self._noter(order_id, motif)
        self.tracer(commande, "odoo", "Date du devis mise à jour dans Odoo", motif)

    def annuler_commande(self, commande, motif):
        order_id = self._order_id(commande)
        self._annuler(commande, order_id)
        self._noter(order_id, f"Annulée : {motif}")
        self.tracer(commande, "odoo", "Commande annulée dans Odoo", f"{commande.odoo_ref} · {motif}")

    def creer_facture(self, commande):
        # Les méthodes privées (_create_invoices) sont fermées au RPC : on passe par l'assistant standard.
        order_id = self._order_id(commande)
        ctx = {"active_model": "sale.order", "active_ids": [order_id], "active_id": order_id}
        wizard_id = self.execute("sale.advance.payment.inv", "create", {
            "advance_payment_method": "delivered", "sale_order_ids": [(6, 0, [order_id])]}, context=ctx)
        self.execute("sale.advance.payment.inv", "create_invoices", [wizard_id], context=ctx)
        factures = self.execute("sale.order", "read", [order_id], fields=["invoice_ids"])[0]["invoice_ids"]
        if not factures:
            raise OdooError("Odoo n'a créé aucune facture.")
        self.execute("account.move", "action_post", factures[-1:])
        ref = self.execute("account.move", "read", factures[-1:], fields=["name"])[0]["name"]
        canal = "Peppol" if commande.client.peppol_id else "E-mail (PDF)"
        self.tracer(commande, "odoo", "Facture validée dans Odoo (Facturation)",
                    f"{ref} · envoi {canal}" + (" (compte Peppol non activé dans la démo)" if canal == "Peppol" else ""))
        return ref, canal

    def etat_modules(self, noms):
        lignes = self.execute("ir.module.module", "search_read", [["name", "in", list(noms)]], fields=["name", "state"])
        return {l["name"]: l["state"] for l in lignes}

    # --- Lien vers l'écran Odoo ---------------------------------------------------------------

    def url_commande(self, commande):
        try:
            order_id = self._order_id(commande)
        except OdooError:
            return None
        return f"{settings.ODOO_PUBLIC_URL.rstrip('/')}/odoo/sales/{order_id}"
