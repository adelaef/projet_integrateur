"""Connecteurs vers les systèmes externes.

Le portail ne parle jamais directement à Odoo, Shyfter ou au fournisseur SMS :
il passe par ce point d'entrée. ``ERP_GATEWAY=mock`` (défaut) simule les appels
et les trace dans le journal ; ``ERP_GATEWAY=odoo`` utilise un Odoo 18 réel.
"""

from django.conf import settings

from .mock import MockGateway


def get_gateway():
    if settings.ERP_GATEWAY == "odoo":
        from .odoo import OdooGateway

        return OdooGateway()
    return MockGateway()
