"""Connecteur Odoo 18 (JSON-RPC, API externe du plan Custom ou Community).

Squelette du sprint 2 : les appels de vente sont réels, Shyfter et les SMS restent
simulés tant que les clés d'API ne sont pas fournies. À tester sur un Odoo 18
Community local (voir docker-compose.odoo.yml), jamais avec des données réelles.
"""

import json
import urllib.request

from django.conf import settings

from .mock import MockGateway


class OdooError(Exception):
    pass


class OdooGateway(MockGateway):
    nom = "Odoo 18"

    def __init__(self):
        self.url = settings.ODOO_URL.rstrip("/") + "/jsonrpc"
        self.db = settings.ODOO_DB
        self._uid = None

    def _call(self, service, method, *args):
        payload = {"jsonrpc": "2.0", "method": "call", "id": 1,
                   "params": {"service": service, "method": method, "args": args}}
        req = urllib.request.Request(self.url, json.dumps(payload).encode(),
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.load(resp)
        if data.get("error"):
            raise OdooError(data["error"].get("data", {}).get("message", data["error"]))
        return data["result"]

    @property
    def uid(self):
        if self._uid is None:
            self._uid = self._call("common", "login", self.db, settings.ODOO_USER, settings.ODOO_API_KEY)
            if not self._uid:
                raise OdooError("Authentification Odoo refusée")
        return self._uid

    def execute(self, model, method, *args, **kwargs):
        return self._call("object", "execute_kw", self.db, self.uid, settings.ODOO_API_KEY,
                          model, method, list(args), kwargs)

    def _partner_id(self, client):
        ids = self.execute("res.partner", "search", [["name", "=", client.nom]], limit=1)
        if ids:
            return ids[0]
        return self.execute("res.partner", "create", {
            "name": client.nom, "email": client.email or False,
            "is_company": client.type != "particulier"})

    def _product_id(self, formule):
        ids = self.execute("product.product", "search", [["name", "=", formule.nom]], limit=1)
        if ids:
            return ids[0]
        return self.execute("product.product", "create", {
            "name": formule.nom, "list_price": float(formule.prix_par_convive), "type": "consu"})

    def creer_devis(self, commande):
        order_id = self.execute("sale.order", "create", {
            "partner_id": self._partner_id(commande.client),
            "commitment_date": commande.date_evenement.isoformat() + " 12:00:00",
            "order_line": [(0, 0, {"product_id": self._product_id(commande.formule),
                                   "product_uom_qty": commande.nb_convives})],
        })
        name = self.execute("sale.order", "read", [order_id], fields=["name"])[0]["name"]
        self.tracer(commande, "odoo", "Devis créé dans Odoo", f"{name} (id {order_id})")
        return name

    def _order_id(self, commande):
        ids = self.execute("sale.order", "search", [["name", "=", commande.odoo_ref]], limit=1)
        if not ids:
            raise OdooError(f"Commande Odoo {commande.odoo_ref} introuvable")
        return ids[0]

    def confirmer_commande(self, commande):
        self.execute("sale.order", "action_confirm", [self._order_id(commande)])
        self.tracer(commande, "odoo", "Commande confirmée dans Odoo", commande.odoo_ref)

    def reviser_commande(self, commande, motif):
        order_id = self._order_id(commande)
        line_ids = self.execute("sale.order.line", "search", [["order_id", "=", order_id]], limit=1)
        if line_ids:
            self.execute("sale.order.line", "write", line_ids, {"product_uom_qty": commande.nb_convives})
        self.tracer(commande, "odoo", f"Quantité mise à jour dans Odoo (v{commande.version})", motif)

    def annuler_commande(self, commande, motif):
        # Pas encore testé contre un vrai Odoo 18 (sprint 2) : le contexte évite l'assistant d'e-mail.
        self.execute("sale.order", "action_cancel", [self._order_id(commande)],
                     context={"disable_cancel_warning": True})
        self.tracer(commande, "odoo", "Commande annulée dans Odoo", f"{commande.odoo_ref} · {motif}")

    def creer_facture(self, commande):
        # Les méthodes privées (_create_invoices) sont fermées au RPC : on passe par l'assistant standard.
        order_id = self._order_id(commande)
        wizard_id = self.execute("sale.advance.payment.inv", "create", {
            "advance_payment_method": "delivered", "sale_order_ids": [(6, 0, [order_id])]})
        self.execute("sale.advance.payment.inv", "create_invoices", [wizard_id],
                     context={"active_model": "sale.order", "active_ids": [order_id]})
        return super().creer_facture(commande)
