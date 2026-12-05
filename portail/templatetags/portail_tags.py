from django import template

register = template.Library()

COULEURS_STATUT = {
    "demande": "bg-ligne text-brun",
    "devis_envoye": "bg-ambreclair text-ambre",
    "confirmee": "bg-vertclair text-vert",
    "en_modification": "bg-ambreclair text-ambre",
    "facturee": "bg-brun text-white",
    "annulee": "bg-rougeclair text-rouge",
    # modifications / accords / missions
    "en_accord": "bg-ambreclair text-ambre",
    "a_arbitrer": "bg-rougeclair text-rouge",
    "prete": "bg-vertclair text-vert",
    "appliquee": "bg-vertclair text-vert",
    "refusee": "bg-rougeclair text-rouge",
    "attente": "bg-ligne text-brun",
    "accepte": "bg-vertclair text-vert",
    "refuse": "bg-rougeclair text-rouge",
    "a_envoyer": "bg-ligne text-brun",
    "envoyee": "bg-ambreclair text-ambre",
    "declinee": "bg-rougeclair text-rouge",
}

NIVEAUX = {
    "ok": "bg-vertclair text-vert",
    "info": "bg-ligne text-brun",
    "attention": "bg-ambreclair text-ambre",
    "bloquant": "bg-rougeclair text-rouge",
}


@register.filter
def couleur_statut(statut):
    return COULEURS_STATUT.get(statut, "bg-ligne text-brun")


@register.filter
def couleur_niveau(niveau):
    return NIVEAUX.get(niveau, "bg-ligne text-brun")


@register.filter
def signe(n):
    return f"+{n}" if n > 0 else str(n)


@register.filter
def euros(v):
    try:
        s = f"{float(v):,.0f}".replace(",", " ")
    except (TypeError, ValueError):
        return v
    return f"{s} €"
