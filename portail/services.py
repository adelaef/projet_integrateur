"""Flux métier : chaque fonction est un cas d'utilisation (UC) du dossier.

Les vues restent minces : elles appellent ces fonctions, qui appliquent les règles,
mettent à jour la base et appellent les systèmes externes via le connecteur.
"""

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from . import rules
from .gateway import get_gateway
from .models import Accord, Commande, CommandeVersion, Mission, Modification, Parametres

ROLES_LABEL = {
    "commercial": "Commercial", "client": "Client", "direction": "Direction",
}


def lien_public(nom_url, token):
    return settings.PUBLIC_BASE_URL.rstrip("/") + reverse(nom_url, args=[token])


def besoins(commande, nb=None):
    return rules.calculer_besoins(nb if nb is not None else commande.nb_convives,
                                  commande.formule, Parametres.get())


def _version(commande, motif, auteur):
    CommandeVersion.objects.create(
        commande=commande, numero=commande.version, nb_convives=commande.nb_convives,
        date_evenement=commande.date_evenement, montant_htva=commande.montant_htva, motif=motif, auteur=auteur)


# UC1 — Enregistrer une demande
@transaction.atomic
def enregistrer_demande(commande):
    commande.statut = Commande.DEMANDE
    commande.save()
    gw = get_gateway()
    commande.odoo_ref = gw.creer_devis(commande)
    commande.save(update_fields=["odoo_ref"])
    gw.tracer(commande, "portail", "Demande enregistrée",
              f"{commande.nb_convives} convives · {commande.formule.nom}")
    return commande


# UC2 — Envoyer le devis
def envoyer_devis(commande):
    commande.statut = Commande.DEVIS
    commande.devis_envoye_le = timezone.now()
    commande.save(update_fields=["statut", "devis_envoye_le"])
    get_gateway().envoyer_devis(commande, lien_public("portail:client_devis", commande.token_client))


# UC3 — Convertir en commande (le « oui » du client, par lien ou encodé par le commercial)
@transaction.atomic
def confirmer_commande(commande, par):
    commande.statut = Commande.CONFIRMEE
    commande.confirme_le = timezone.now()
    commande.save(update_fields=["statut", "confirme_le"])
    _version(commande, "Commande confirmée", ROLES_LABEL.get(par, par))
    gw = get_gateway()
    gw.confirmer_commande(commande)
    gw.tracer(commande, "portail", "Départements prévenus",
              "Cuisine, Magasin, RH et Événementiel voient la commande dans leur écran.")
    # UC4 — le besoin en personnel part vers Shyfter
    transmettre_personnel(commande)


# UC4 — Transmettre le besoin en personnel à Shyfter
def transmettre_personnel(commande):
    postes = rules.besoins_personnel(besoins(commande))
    get_gateway().transmettre_besoin_personnel(commande, postes)
    commande.personnel_transmis_le = timezone.now()
    commande.save(update_fields=["personnel_transmis_le"])
    return postes


# UC6 — Modification tardive (une seule saisie, recalcul, contrôle CGV)
def nb_accepte(commande):
    """Dernier nombre validé par les équipes, sinon celui de la confirmation."""
    accordee = (commande.modifications.filter(statut=Modification.APPLIQUEE, accords__isnull=False)
                .order_by("-cloturee_le").first())
    if accordee:
        return accordee.nb_apres
    premiere = commande.versions.order_by("numero").first()
    return premiere.nb_convives if premiere else commande.nb_convives


def montant_apres(commande, nb, controle):
    """(HTVA, TVAC) de la commande si la modification passe."""
    facturables = max(nb, controle.nb_facturable_min, commande.nb_facturable_min)
    htva = (commande.formule.prix_par_convive * facturables + commande.supplement_htva
            + Decimal(str(controle.supplement_htva))).quantize(Decimal("0.01"))
    return htva, (htva * (1 + Parametres.get().taux_tva_pct / 100)).quantize(Decimal("0.01"))


def simuler_modification(commande, nb_apres):
    p = Parametres.get()
    controle = rules.controler_modification(commande.nb_convives, nb_apres, commande.jours_avant, p,
                                            commande.formule.prix_par_convive, nb_accepte(commande))
    diffs = rules.comparer(besoins(commande), besoins(commande, nb_apres))
    return controle, diffs


@transaction.atomic
def demander_modification(commande, nb_apres, motif, par):
    controle, diffs = simuler_modification(commande, nb_apres)
    if controle.bloquant:
        raise ValueError(controle.controles[0].message)
    modif = Modification.objects.create(
        commande=commande, nb_avant=commande.nb_convives, nb_apres=nb_apres, motif=motif,
        demandee_par=ROLES_LABEL.get(par, par), controles=controle.as_dict())
    depts = [] if controle.libre else list(rules.DEPARTEMENTS)  # les 4 équipes
    for d in depts:
        Accord.objects.create(modification=modif, departement=d)
    commande.statut = Commande.MODIF
    commande.odoo_ref = get_gateway().ouvrir_modification(commande, modif, depts) or commande.odoo_ref
    commande.save(update_fields=["statut", "odoo_ref"])
    accords = ("accords demandés : " + ", ".join(rules.DEPARTEMENTS[d] for d in depts)
               if depts else "dans les CGV, aucun accord requis")
    get_gateway().tracer(commande, "portail", "Modification demandée",
                         f"{modif.nb_avant} → {modif.nb_apres} · {accords}")
    _evaluer(modif)
    if controle.libre:  # dans les CGV : la nouvelle version est créée tout de suite
        appliquer_modification(modif)
    return modif


def _evaluer(modif):
    """Après chaque décision : tout accepté → prête (ou direction) ; un refus → direction."""
    accords = list(modif.accords.all())
    if any(a.decision == Accord.ATTENTE for a in accords):
        return
    if any(a.decision == Accord.REFUSE for a in accords):
        modif.statut = Modification.A_ARBITRER
    else:
        modif.statut = Modification.PRETE
    modif.save(update_fields=["statut"])


EN_COURS = [Modification.EN_ACCORD, Modification.A_ARBITRER, Modification.PRETE]


@transaction.atomic
def retirer_modification(modif, motif, par):
    """Sortie de secours : la commande revient à son état confirmé."""
    if modif.statut not in EN_COURS:
        raise ValueError("Cette modification est déjà close.")
    if not motif.strip():
        raise ValueError("Le motif est obligatoire : il reste dans l'historique.")
    get_gateway().retirer_modification(modif, motif)
    _cloturer(modif, Modification.RETIREE)
    get_gateway().tracer(modif.commande, "portail", f"Modification retirée ({ROLES_LABEL.get(par, par)})", motif)


def modifications_en_retard(heures=24):
    """Accords attendus depuis trop longtemps."""
    limite = timezone.now() - timedelta(hours=heures)
    return Modification.objects.filter(statut=Modification.EN_ACCORD, cree_le__lt=limite).select_related("commande")


# UC7 — Circuit d'accord
@transaction.atomic
def decider_accord(accord, accepte, commentaire=""):
    if accord.modification.statut != Modification.EN_ACCORD:
        raise ValueError("Cette modification n'attend plus d'accord.")
    accord.decision = Accord.ACCEPTE if accepte else Accord.REFUSE
    accord.commentaire = commentaire
    accord.decide_le = timezone.now()
    accord.save()
    get_gateway().decider_accord(accord)
    get_gateway().tracer(accord.modification.commande, "portail",
                         f"{accord.get_departement_display()} : {accord.get_decision_display().lower()}",
                         commentaire)
    _evaluer(accord.modification)


@transaction.atomic
def arbitrer(modif, accepte, commentaire=""):
    if modif.statut != Modification.A_ARBITRER:
        raise ValueError("Cette modification n'est pas à arbitrer.")
    modif.decision_direction = commentaire or ("Acceptée par la direction" if accepte else "Refusée")
    get_gateway().arbitrer(modif, accepte, commentaire)
    if accepte:
        modif.statut = Modification.PRETE
        modif.save(update_fields=["statut", "decision_direction"])
    else:
        _cloturer(modif, Modification.REFUSEE)
    get_gateway().tracer(modif.commande, "portail",
                         "Direction : " + ("accepte" if accepte else "refuse"), modif.decision_direction)


def _cloturer(modif, statut):
    modif.statut = statut
    modif.cloturee_le = timezone.now()
    modif.save()
    commande = modif.commande
    commande.statut = Commande.CONFIRMEE
    commande.save(update_fields=["statut"])


@transaction.atomic
def appliquer_modification(modif):
    """Le commercial confirme : nouvelle version, propagation partout, client prévenu."""
    if modif.statut != Modification.PRETE:
        raise ValueError("La modification n'est pas prête.")
    commande = modif.commande
    commande.nb_convives = modif.nb_apres
    commande.nb_facturable_min = max(commande.nb_facturable_min,
                                     modif.controles.get("nb_facturable_min", 0))
    commande.supplement_htva += Decimal(str(modif.controles.get("supplement_htva", 0)))
    commande.version += 1
    commande.save()
    motif = f"{modif.nb_avant} → {modif.nb_apres} convives" + (f" · {modif.motif}" if modif.motif else "")
    _version(commande, motif, modif.demandee_par)
    _cloturer(modif, Modification.APPLIQUEE)
    gw = get_gateway()
    gw.reviser_commande(commande, motif)
    gw.tracer(commande, "portail", "Production, matériel et salle recalculés", motif)
    transmettre_personnel(commande)
    gw.tracer(commande, "email", "Client prévenu de la nouvelle version", f"Devis v{commande.version}")


# UC8 — Affecter et diffuser les fiches mission
@transaction.atomic
def affecter_equipe(commande):
    """Complète l'équipe avec des personnes disponibles (fournies par Shyfter)."""
    gw = get_gateway()
    postes = rules.besoins_personnel(besoins(commande))
    creees = 0
    for poste, nb in postes.items():
        deja = commande.missions.filter(poste=poste).exclude(statut=Mission.DECLINEE)
        pris = set(commande.missions.filter(poste=poste).values_list("personne", flat=True))
        manque = nb - deja.count()
        libres = [p for p in gw.personnes_disponibles(commande, poste) if p not in pris]
        for personne in libres[:max(manque, 0)]:
            Mission.objects.create(commande=commande, personne=personne, poste=poste)
            creees += 1
    return creees


def envoyer_liens(commande):
    gw = get_gateway()
    n = 0
    for m in commande.missions.filter(statut=Mission.A_ENVOYER):
        gw.envoyer_lien_mission(m, lien_public("portail:mission", m.token))
        m.statut = Mission.ENVOYEE
        m.envoyee_le = timezone.now()
        m.save(update_fields=["statut", "envoyee_le"])
        n += 1
    return n


def couverture_personnel(commande):
    """Par poste : besoin, confirmés, en attente, manquants."""
    postes = rules.besoins_personnel(besoins(commande))
    lignes = []
    for poste, nb in postes.items():
        ms = commande.missions.filter(poste=poste)
        confirmes = ms.filter(statut=Mission.CONFIRMEE).count()
        attente = ms.filter(statut__in=[Mission.A_ENVOYER, Mission.ENVOYEE]).count()
        lignes.append({
            "poste": dict(Mission.POSTES)[poste], "besoin": nb, "confirmes": confirmes,
            "attente": attente, "manquants": max(nb - confirmes - attente, 0),
        })
    return lignes


# UC9 — L'externe répond
def repondre_mission(mission, present):
    mission.statut = Mission.CONFIRMEE if present else Mission.DECLINEE
    mission.repondu_le = timezone.now()
    mission.version_vue = mission.commande.version
    mission.save(update_fields=["statut", "repondu_le", "version_vue"])
    get_gateway().tracer(mission.commande, "portail",
                         f"{mission.personne} : " + ("confirme" if present else "ne peut pas venir"))


# UC10 — Facturation
def facturer(commande):
    if commande.statut != Commande.CONFIRMEE:
        raise ValueError("Seule une commande confirmée peut être facturée.")
    ref, canal = get_gateway().creer_facture(commande)
    commande.facture_ref, commande.facture_canal = ref, canal
    commande.statut = Commande.FACTUREE
    commande.save(update_fields=["facture_ref", "facture_canal", "statut"])
    return ref, canal


# COM-05 — Annuler ou reporter (une modification en cours doit d'abord être close)
ANNULABLES = [Commande.DEMANDE, Commande.DEVIS, Commande.CONFIRMEE]


def _verifier(commande, motif):
    if commande.statut not in ANNULABLES:
        raise ValueError("Seule une demande, un devis ou une commande confirmée sans modification en cours "
                         "peut être annulée ou reportée.")
    if not motif.strip():
        raise ValueError("Le motif est obligatoire : il reste dans l'historique.")


@transaction.atomic
def annuler_commande(commande, motif, par):
    _verifier(commande, motif)
    etait_confirmee = commande.statut == Commande.CONFIRMEE
    commande.statut = Commande.ANNULEE
    if etait_confirmee:
        commande.version += 1
    commande.save(update_fields=["statut", "version"])
    gw = get_gateway()
    gw.annuler_commande(commande, motif)
    if etait_confirmee:
        _version(commande, f"Annulée · {motif}", ROLES_LABEL.get(par, par))
        gw.tracer(commande, "shyfter", "Besoin en personnel annulé dans Shyfter", motif)
        for m in commande.missions.exclude(statut__in=[Mission.A_ENVOYER, Mission.DECLINEE]):
            gw.tracer(commande, "message", f"Annulation envoyée à {m.personne}", "SMS / WhatsApp")
        gw.tracer(commande, "portail", "Départements prévenus de l'annulation",
                  "Cuisine, Magasin, RH et Événementiel ne voient plus l'événement.")
    gw.tracer(commande, "email", "Client prévenu de l'annulation", motif)


@transaction.atomic
def reporter_commande(commande, nouvelle_date, motif, par):
    _verifier(commande, motif)
    ancienne = commande.date_evenement
    if nouvelle_date == ancienne:
        raise ValueError("La nouvelle date est identique à l'ancienne.")
    commande.date_evenement = nouvelle_date
    texte = f"Report du {ancienne:%d/%m/%Y} au {nouvelle_date:%d/%m/%Y} · {motif}"
    gw = get_gateway()
    if commande.statut != Commande.CONFIRMEE:
        commande.save(update_fields=["date_evenement"])
        gw.changer_date_devis(commande, texte)
        return 0
    commande.version += 1
    commande.save(update_fields=["date_evenement", "version"])
    _version(commande, texte, ROLES_LABEL.get(par, par))
    ref = gw.reporter(commande, texte)
    if ref:
        commande.odoo_ref = ref
        commande.save(update_fields=["odoo_ref"])
    # Les présences données pour l'ancienne date ne valent plus : la RH renvoie les fiches mission.
    a_renvoyer = commande.missions.filter(statut__in=[Mission.ENVOYEE, Mission.CONFIRMEE]).update(
        statut=Mission.A_ENVOYER, repondu_le=None)
    transmettre_personnel(commande)
    gw.tracer(commande, "portail", "Préparatifs à réexaminer pour la nouvelle date",
              f"Cuisine, Magasin, RH et Événementiel prévenus · {a_renvoyer} fiche(s) mission à renvoyer")
    gw.tracer(commande, "email", "Client prévenu du report", f"Devis v{commande.version}")
    return a_renvoyer
