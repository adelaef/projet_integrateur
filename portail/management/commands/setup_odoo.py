"""Configure l'Odoo 18 local de la démo (données fictives uniquement, contrainte C8).

    docker compose -f docker-compose.odoo.yml up -d
    python manage.py setup_odoo

Crée, s'ils n'existent pas encore :
- un utilisateur par département (cuisine, magasin, rh, evenementiel) et un pour la direction ;
- le circuit d'accord (OCA base_tier_validation / sale_tier_validation) : une étape par département ;
- les règles CGV (OCA sale_exception) : modification à moins de 5 jours, hausse de plus de 30 % ;
- les formules vendues et la recette des baguettes calculée par formule (OCA mrp_bom_line_formula_quantity).

Les seuils (5 jours, 30 %) reprennent les hypothèses des paramètres du portail et doivent rester alignés.
"""

from django.conf import settings
from django.core.management.base import BaseCommand

from portail.gateway.odoo import DEPARTEMENTS_ODOO, OdooGateway

GARNITURES = ["Pain de viande", "Jambon du pays et comté", "Brie et sirop de Liège", "Dés de poulet"]
FORMULES = [
    # nom, prix par convive, avec sandwichs (recette baguettes)
    ("Buffet Tradition", 68.00, True),
    ("Cocktail dînatoire", 42.00, True),
    ("Repas collectivité", 9.50, False),
]

REGLE_DELAI = """
jours = (self.commitment_date.date() - self.date_order.date()).days if self.commitment_date else 99
result = bool(self.x_circuit_accord) and jours < 5
"""

REGLE_HAUSSE = """
avant = self.old_revision_ids.filtered(lambda r: r.revision_number == self.revision_number - 1)
nb_avant = sum(avant.order_line.mapped("product_uom_qty"))
nb_apres = sum(self.order_line.mapped("product_uom_qty"))
result = bool(self.x_circuit_accord) and bool(nb_avant) and nb_apres > nb_avant * 1.3
"""


class Command(BaseCommand):
    help = "Configure l'Odoo local de la démo (utilisateurs, accords, règles CGV, recettes)."

    def handle(self, *args, **opts):
        gw = OdooGateway()
        x = gw.execute
        self.x = x

        def un(model, domaine, valeurs, ctx=None):
            ids = x(model, "search", domaine, limit=1, context={"active_test": False})
            if ids:
                return ids[0]
            return x(model, "create", valeurs, **({"context": ctx} if ctx else {}))

        def ref(xmlid):
            module, name = xmlid.split(".")
            return x("ir.model.data", "search_read", [["module", "=", module], ["name", "=", name]],
                     fields=["res_id"], limit=1)[0]["res_id"]

        # Société et langue (fictif)
        x("res.company", "write", [1], {"name": "Traiteur Géraldine (démo fictive)"})
        gestion_exceptions = ref("base_exception.group_exception_rule_manager")
        x("res.users", "write", [gw.uid], {"name": "Portail (compte technique)", "lang": "fr_BE",
                                            "tz": "Europe/Brussels", "email": "portail@example.org",
                                            "groups_id": [(4, gestion_exceptions)]})

        # Champ qui marque une révision soumise au circuit d'accord (une modification de convives)
        modele_vente = x("ir.model", "search", [["model", "=", "sale.order"]])[0]
        un("ir.model.fields", [["model", "=", "sale.order"], ["name", "=", "x_circuit_accord"]], {
            "model_id": modele_vente, "name": "x_circuit_accord", "ttype": "boolean",
            "field_description": "Soumise au circuit d'accord", "copied": False})

        # Utilisateurs : un par département + direction (mots de passe de démo locaux)
        vendeur = ref("sales_team.group_sale_salesman_all_leads")
        users = {}
        for login, nom in list(DEPARTEMENTS_ODOO.items()) + [("direction", "Direction")]:
            uid = un("res.users", [["login", "=", login]], {
                "name": nom, "login": login, "lang": "fr_BE", "tz": "Europe/Brussels",
                "groups_id": [(4, vendeur)]}, ctx={"no_reset_password": True})
            if login == "direction":  # la direction peut passer outre une règle CGV
                x("res.users", "write", [uid], {"groups_id": [(4, gestion_exceptions)]})
            x("res.users", "write", [uid], {"password": settings.ODOO_DEMO_PASSWORD_PREFIX + login,
                                            "email": f"{login}@example.org"})
            users[login] = uid

        # Circuit d'accord (OCA) : une étape par département ; la direction est dans chaque groupe
        # pour pouvoir trancher après un refus.
        for login, nom in DEPARTEMENTS_ODOO.items():
            groupe = un("res.groups", [["name", "=", f"Accord {nom.lower()}"]], {"name": f"Accord {nom.lower()}"})
            x("res.groups", "write", [groupe], {"users": [(6, 0, [users[login], users["direction"]])]})
            un("tier.definition", [["name", "=", f"Accord {nom.lower()}"]], {
                "name": f"Accord {nom.lower()}", "model_id": modele_vente, "review_type": "group",
                "reviewer_group_id": groupe, "definition_domain": "[('x_circuit_accord', '=', True)]",
                "has_comment": False, "approve_sequence": False})

        # La direction doit pouvoir cocher « ignorer l'exception » sur une commande en cours d'accord
        # (et la confirmation doit lancer la fabrication ; une annulation ou un report doit
        # pouvoir archiver une version validée au profit de la suivante)
        champ = x("ir.model.fields", "search", [["model", "=", "sale.order"],
                                                ["name", "in", ["ignore_exception", "procurement_group_id", "state",
                                                                       "active", "current_revision_id"]]])
        exc = un("tier.validation.exception", [["name", "=", "Arbitrage de la direction"]], {
            "name": "Arbitrage de la direction", "model_id": modele_vente, "field_ids": [(6, 0, champ)],
            "allowed_to_write_under_validation": True, "allowed_to_write_after_validation": True})
        x("tier.validation.exception", "write", [exc], {"field_ids": [(6, 0, champ)]})

        # Règles CGV (OCA sale_exception) : non bloquantes, la direction peut passer outre
        for nom, code, desc in [
            ("Modification à moins de 5 jours", REGLE_DELAI, "CGV (hypothèse) : la direction arbitre."),
            ("Hausse de plus de 30 %", REGLE_HAUSSE, "CGV (hypothèse) : la direction arbitre."),
        ]:
            un("exception.rule", [["name", "=", nom]], {
                "name": nom, "description": desc, "model": "sale.order",
                "exception_type": "by_py_code", "code": code.strip(), "is_blocking": False})

        # Formules et recette des baguettes (règle terrain : 1 baguette coupée en 6, 1 morceau
        # de chaque sorte par convive → une baguette par sorte pour 6 convives, arrondi au-dessus).
        x("stock.route", "write", [ref("stock.route_warehouse0_mto")], {"active": True})
        routes = [ref("stock.route_warehouse0_mto"), ref("mrp.route_warehouse0_manufacture")]
        baguettes = [un("product.product", [["name", "=", f"Baguette · {g}"]], {
            "name": f"Baguette · {g}", "type": "consu", "purchase_ok": True, "sale_ok": False,
            "standard_price": 1.2}) for g in GARNITURES]
        for nom, prix, sandwichs in FORMULES:
            vals = {"name": nom, "list_price": prix, "invoice_policy": "order", "sale_ok": True}
            vals.update({"type": "consu", "route_ids": [(6, 0, routes)]} if sandwichs else {"type": "service"})
            produit = un("product.product", [["name", "=", nom]], vals)
            if not sandwichs:
                continue
            tmpl = x("product.product", "read", [produit], fields=["product_tmpl_id"])[0]["product_tmpl_id"][0]
            un("mrp.bom", [["product_tmpl_id", "=", tmpl]], {
                "product_tmpl_id": tmpl, "product_qty": 1, "type": "normal",
                "bom_line_ids": [(0, 0, {"product_id": b, "product_qty": 1,
                                         "quantity_formula": "quantity = math.ceil(product_uom_qty / 6)"})
                                 for b in baguettes]})

        self.stdout.write(self.style.SUCCESS(
            "Odoo configuré : 5 utilisateurs, 4 étapes d'accord, 2 règles CGV, 3 formules, recette des baguettes."))
