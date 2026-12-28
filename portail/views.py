from collections import defaultdict
from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.db.models import Count, F, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import modules as catalogue_modules, rules, services
from .forms import AnnulationForm, ClientForm, DemandeForm, ModificationForm, RechercheForm, ReportForm
from .models import Accord, Client, Commande, JournalIntegration, Mission, Modification, ModuleChoisi
from .roles import ROLES, ROLES_INTERNES, role_courant

ACTIVES = [Commande.CONFIRMEE, Commande.MODIF]


def role_requis(*roles):
    """Chaque écran appartient à un ou plusieurs rôles (on ne mélange pas les rôles)."""

    def deco(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            r = role_courant(request)
            if r is None:
                return redirect("portail:accueil" if settings.PORTAIL_ROLE_LIBRE else "portail:connexion")
            if roles and r not in roles:
                messages.warning(request, f"Cet écran est réservé à : {', '.join(ROLES[x]['label'] for x in roles)}.")
                return redirect("portail:accueil")
            return view(request, *args, **kwargs)

        return wrapper

    return deco


def module_requis(technique):
    """L'écran n'existe que si la direction a gardé le module (écran « Architecture et modules »)."""

    def deco(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not catalogue_modules.actif(technique):
                messages.warning(request, f"Le module « {catalogue_modules.OPTIONNELS[technique]} » est désactivé par la direction.")
                return redirect("portail:accueil")
            return view(request, *args, **kwargs)

        return wrapper

    return deco


def _semaine():
    today = timezone.localdate()
    return today, today + timedelta(days=14)


# --- Rôle et accueil ---------------------------------------------------------------------

def _indicateurs(r):
    """3 chiffres par rôle ; « alerte » quand quelque chose attend."""
    debut, fin = _semaine()
    semaine = Commande.objects.filter(statut__in=ACTIVES, date_evenement__range=(debut, fin))

    def k(valeur, libelle, route, alerte=False):
        return {"v": valeur, "l": libelle, "route": route, "alerte": alerte and bool(valeur)}

    evts = k(semaine.count(), "événements sous 14 jours", "portail:commandes")
    couverts = k(semaine.aggregate(n=Sum("nb_convives"))["n"] or 0, "couverts à préparer", "portail:commandes")
    dept = ROLES[r].get("departement")
    if dept:
        return [k(_accords_en_attente(dept).count(), "accords à donner", "portail:accords", True), evts, couverts]
    if r == "commercial":
        return [k(Commande.objects.filter(statut=Commande.DEMANDE).count(), "demandes sans devis", "portail:commercial_devis", True),
                k(Commande.objects.filter(statut=Commande.DEVIS).count(), "devis chez le client", "portail:commercial_confirmer"),
                k(Modification.objects.filter(statut=Modification.PRETE).count(), "modifications à confirmer", "portail:commercial_confirmer", True)]
    if r == "direction":
        return [k(Modification.objects.filter(statut=Modification.A_ARBITRER).count(), "refus à arbitrer", "portail:arbitrages", True), evts, couverts]
    if r == "facturation":
        return [k(Commande.objects.filter(statut=Commande.CONFIRMEE).count(), "commandes à facturer", "portail:facturation", True),
                k(Commande.objects.filter(statut=Commande.FACTUREE).count(), "factures émises", "portail:facturation")]
    return [evts, couverts]


def accueil(request):
    r = role_courant(request)
    if r is None:
        if not settings.PORTAIL_ROLE_LIBRE:
            return redirect("portail:connexion")
        return render(request, "portail/choix_role.html")
    off = catalogue_modules.desactives()
    actions = [a for a in ROLES[r]["actions"] if catalogue_modules.ecran_actif(a[1], off)]
    ctx = {"actions": actions, "tuiles": catalogue_modules.tuiles_accueil(actions, direction=(r == "direction"))}
    dept = ROLES[r].get("departement")
    if dept:
        ctx["accords"] = _accords_en_attente(dept)[:3]
    if r == "commercial":
        ctx["demandes"] = Commande.objects.filter(statut=Commande.DEMANDE)
        ctx["relances"] = [c for c in Commande.objects.filter(statut=Commande.DEVIS) if c.devis_a_relancer]
        ctx["pretes"] = Modification.objects.filter(statut=Modification.PRETE)
    elif r == "direction":
        ctx["arbitrages"] = Modification.objects.filter(statut=Modification.A_ARBITRER)
    elif r == "rh":
        ctx["non_confirmees"] = Mission.objects.filter(
            statut__in=[Mission.ENVOYEE, Mission.DECLINEE], commande__statut__in=ACTIVES).count()
    ctx["kpis"] = [k for k in _indicateurs(r) if catalogue_modules.ecran_actif(k["route"], off)]
    if r in ("commercial", "direction"):
        ctx["en_retard"] = services.modifications_en_retard()
    debut, fin = _semaine()
    ctx["prochains"] = Commande.objects.filter(statut__in=ACTIVES, date_evenement__range=(debut, fin))[:5]
    return render(request, "portail/accueil.html", ctx)


@require_POST
def choisir_role(request):
    if not settings.PORTAIL_ROLE_LIBRE:
        return redirect("portail:connexion")
    r = request.POST.get("role")
    if r in ROLES:
        request.session["role"] = r
    else:
        request.session.pop("role", None)
    return redirect("portail:accueil")


@require_POST
def connexion_demo(request):
    """Mode démo : se connecter en un clic à l'un des comptes fictifs (coupé hors démo)."""
    cle = request.POST.get("role", "")
    if not settings.PORTAIL_DEMO or cle not in ROLES_INTERNES:
        raise Http404
    compte = get_user_model().objects.filter(username=cle, is_active=True).first()
    if compte is None:
        messages.error(request, "Ce compte de démo n'existe pas : lancer « manage.py seed_demo ».")
        return redirect("portail:connexion")
    login(request, compte, backend="django.contrib.auth.backends.ModelBackend")
    return redirect("portail:accueil")


# --- Commandes (tous les rôles internes) ---------------------------------------------------

@role_requis()
def commandes(request):
    """COM-02 : retrouver un dossier (recherche, statut, période)."""
    form = RechercheForm(request.GET or None)
    qs = form.filtrer(Commande.objects.select_related("client", "formule"))
    if role_courant(request) == "evenementiel":
        qs = qs.filter(statut__in=ACTIVES)
    base = Commande.objects.all()
    if role_courant(request) == "evenementiel":
        base = base.filter(statut__in=ACTIVES)
    nb = dict(base.values_list("statut").annotate(n=Count("id")))
    courant = request.GET.get("statut", "")
    onglets = [{"v": "", "l": "En cours", "n": sum(n for s, n in nb.items() if s != Commande.ANNULEE)}]
    onglets += [{"v": s, "l": l, "n": nb[s]} for s, l in Commande.STATUTS if s in nb]
    return render(request, "portail/commandes.html", {
        "onglets": onglets, "courant": courant,
        "commandes": qs, "form": form, "filtre": any(request.GET.get(k) for k in ("q", "statut", "du", "au"))})


@role_requis()
def commande_detail(request, pk):
    c = get_object_or_404(Commande.objects.select_related("client", "formule"), pk=pk)
    lignes = services.besoins(c)
    par_dept = defaultdict(list)
    for l in lignes:
        par_dept[rules.DEPARTEMENTS[l.departement]].append(l)
    return render(request, "portail/commande_detail.html", {
        "c": c, "par_dept": dict(par_dept), "modif": c.modification_en_cours,
        "couverture": services.couverture_personnel(c) if c.statut in ACTIVES else None,
        "journal": c.journal.all()[:15],
        "url_odoo": _url_odoo(c), "etapes": _etapes(c),
    })


def _etapes(c):
    """Où en est le dossier, de la demande à la facture."""
    if c.statut == Commande.ANNULEE:
        return None
    ici = {Commande.DEMANDE: 0, Commande.DEVIS: 1, Commande.CONFIRMEE: 3, Commande.MODIF: 3, Commande.FACTUREE: 5}[c.statut]
    noms = ["Demande", "Devis", "Confirmée",
            "Modification en cours" if c.statut == Commande.MODIF else "Préparation", "Facture"]
    return [{"n": i + 1, "nom": n, "etat": "fait" if i < ici else "ici" if i == ici else ""} for i, n in enumerate(noms)]


def _url_odoo(commande):
    """Lien vers la commande dans Odoo (None avec la passerelle simulée ou si Odoo ne répond pas)."""
    if not commande.odoo_ref:
        return None
    try:
        return services.get_gateway().url_commande(commande)
    except Exception:  # la fiche doit rester lisible même si Odoo est arrêté
        return None


# --- Fiches clients (module Contacts) -----------------------------------------------------

@role_requis("commercial", "direction", "facturation")
@module_requis("contacts")
def clients(request):
    q = request.GET.get("q", "").strip()
    qs = Client.objects.annotate(n=Count("commandes")).order_by("nom")
    if q:
        qs = qs.filter(Q(nom__icontains=q) | Q(email__icontains=q) | Q(telephone__icontains=q))
    return render(request, "portail/clients.html", {"clients": qs, "q": q,
                                                    "peut_modifier": role_courant(request) != "facturation"})


@role_requis("commercial", "direction", "facturation")
@module_requis("contacts")
def client_fiche(request, pk=None):
    client = get_object_or_404(Client, pk=pk) if pk else Client()
    peut_modifier = role_courant(request) != "facturation"
    if not peut_modifier and (pk is None or request.method == "POST"):
        messages.warning(request, "La facturation consulte les fiches, sans les modifier.")
        return redirect("portail:clients")
    ancien_nom = client.nom if pk else None
    form = ClientForm(request.POST or None, instance=client)
    if request.method == "POST" and form.is_valid():
        client = form.save()
        try:
            services.get_gateway().enregistrer_client(client, ancien_nom)
        except Exception:  # la fiche est gardée dans le portail même si Odoo est arrêté
            messages.warning(request, "Fiche enregistrée dans le portail, mais Odoo ne répond pas.")
        else:
            messages.success(request, f"Fiche de {client.nom} enregistrée.")
        return redirect("portail:client_fiche", pk=client.pk)
    # Après une saisie refusée, l'instance porte les valeurs saisies : on relit la fiche enregistrée.
    fiche = Client.objects.get(pk=pk) if pk else None
    return render(request, "portail/client_fiche.html", {
        "fiche": fiche, "form": form, "peut_modifier": peut_modifier,
        "commandes": fiche.commandes.order_by("-date_evenement") if fiche else []})


# --- Commercial ---------------------------------------------------------------------------

@role_requis("commercial")
def demande_nouvelle(request):
    connu = Client.objects.filter(pk=request.GET.get("client") or None).first()
    initial = {"client_nom": connu.nom, "client_type": connu.type, "client_email": connu.email} if connu else None
    form = DemandeForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        c = services.enregistrer_demande(form.save(commit=False))
        messages.success(request, f"Demande {c.reference} enregistrée. Le devis est prêt dans Odoo ({c.odoo_ref}).")
        return redirect("portail:commande", pk=c.pk)
    return render(request, "portail/demande_form.html", {"form": form, "clients": Client.objects.order_by("nom")})


@role_requis("commercial")
def commercial_devis(request):
    return render(request, "portail/commercial_devis.html", {
        "demandes": Commande.objects.filter(statut=Commande.DEMANDE),
        "envoyes": Commande.objects.filter(statut=Commande.DEVIS),
    })


@role_requis("commercial")
def commercial_confirmer(request):
    return render(request, "portail/commercial_confirmer.html", {
        "devis": Commande.objects.filter(statut=Commande.DEVIS),
        "pretes": Modification.objects.filter(statut=Modification.PRETE).select_related("commande"),
    })


@role_requis("commercial")
@require_POST
def envoyer_devis(request, pk):
    c = get_object_or_404(Commande, pk=pk, statut=Commande.DEMANDE)
    services.envoyer_devis(c)
    messages.success(request, f"Devis {c.reference} envoyé. Relance automatique si pas de réponse sous 24 h.")
    return redirect(request.POST.get("next") or "portail:commercial_devis")


@role_requis("commercial")
@require_POST
def confirmer(request, pk):
    c = get_object_or_404(Commande, pk=pk, statut=Commande.DEVIS)
    services.confirmer_commande(c, par="commercial")
    messages.success(request, f"{c.reference} confirmée. Départements prévenus, besoin en personnel envoyé à Shyfter.")
    return redirect("portail:commande", pk=c.pk)


@role_requis("commercial")
def modifier(request, pk):
    c = get_object_or_404(Commande, pk=pk, statut=Commande.CONFIRMEE)
    form = ModificationForm(request.POST or None, initial={"nb_apres": c.nb_convives})
    if request.method == "POST" and form.is_valid():
        try:
            m = services.demander_modification(c, form.cleaned_data["nb_apres"],
                                               form.cleaned_data["motif"], par="commercial")
        except ValueError as e:
            messages.error(request, str(e))
        else:
            if m.statut == Modification.APPLIQUEE:
                messages.success(request, "Dans les CGV : la nouvelle version est créée, sans accord à demander.")
            else:
                messages.success(request, "Modification enregistrée une seule fois. Les départements concernés "
                                          f"sont sollicités ({m.accords.count()} accords).")
            return redirect("portail:commande", pk=c.pk)
    return render(request, "portail/modifier.html", {"c": c, "form": form})


def apercu_modification(request, pk):
    """Fragment HTMX : recalcul en direct pendant la saisie."""
    c = get_object_or_404(Commande, pk=pk)
    try:
        nb = int(request.GET.get("nb_apres", ""))
    except ValueError:
        nb = None
    ctx = {"c": c, "nb": nb}
    if nb and nb > 0:
        controle, diffs = services.simuler_modification(c, nb)
        ctx.update(controle=controle, diffs=diffs,
                   depts=list(rules.DEPARTEMENTS.values()),
                   montant_apres=services.montant_apres(c, nb, controle)[0])
    return render(request, "portail/_apercu_modification.html", ctx)


@role_requis("commercial")
@require_POST
def appliquer(request, pk):
    m = get_object_or_404(Modification, pk=pk)
    try:
        services.appliquer_modification(m)
    except ValueError as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"Version v{m.commande.version} confirmée : production, matériel, "
                                  "planning et fiches mission sont à jour. Le client est prévenu.")
    return redirect("portail:commande", pk=m.commande_id)


@role_requis("commercial")
def annuler_reporter(request, pk):
    """COM-05 : le report garde l'ancienne date dans l'historique ; l'annulation est distincte."""
    c = get_object_or_404(Commande, pk=pk)
    action = request.POST.get("action")
    report = ReportForm(request.POST if action == "reporter" else None,
                        initial={"nouvelle_date": c.date_evenement})
    annulation = AnnulationForm(request.POST if action == "annuler" else None)
    if request.method == "POST":
        form = report if action == "reporter" else annulation
        if form.is_valid():
            try:
                if action == "reporter":
                    n = services.reporter_commande(c, form.cleaned_data["nouvelle_date"],
                                                   form.cleaned_data["motif"], par="commercial")
                    messages.success(request, f"{c.reference} reportée au {c.date_evenement:%d/%m/%Y}. "
                                              "Départements et client prévenus"
                                              + (f", {n} fiche(s) mission à renvoyer par la RH." if n else "."))
                else:
                    services.annuler_commande(c, form.cleaned_data["motif"], par="commercial")
                    messages.success(request, f"{c.reference} annulée. Odoo, Shyfter, l'équipe et le client sont prévenus.")
            except ValueError as e:
                messages.error(request, str(e))
            else:
                return redirect("portail:commande", pk=c.pk)
    return render(request, "portail/annuler_reporter.html", {
        "c": c, "report": report, "annulation": annulation,
        "possible": c.statut in services.ANNULABLES})


@role_requis("commercial", "direction")
@require_POST
def retirer(request, pk):
    m = get_object_or_404(Modification, pk=pk)
    try:
        services.retirer_modification(m, request.POST.get("motif", ""), par=role_courant(request))
    except ValueError as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"Modification retirée : la commande reste à {m.nb_avant} convives.")
    return redirect("portail:commande", pk=m.commande_id)


# --- Accords par département -------------------------------------------------------------------

def _accords_en_attente(dept):
    return (Accord.objects.filter(departement=dept, decision=Accord.ATTENTE,
                                  modification__statut=Modification.EN_ACCORD)
            .select_related("modification__commande"))


@role_requis("cuisine", "magasin", "rh", "evenementiel")
def accords(request):
    dept = ROLES[role_courant(request)]["departement"]
    items = []
    for a in _accords_en_attente(dept):
        _, diffs = services.simuler_modification(a.modification.commande, a.modification.nb_apres)
        items.append((a, [d for d in diffs if d.departement == dept]))
    return render(request, "portail/accords.html", {"items": items})


@role_requis("cuisine", "magasin", "rh", "evenementiel")
@require_POST
def decider(request, pk):
    dept = ROLES[role_courant(request)]["departement"]
    a = get_object_or_404(Accord, pk=pk, departement=dept)
    accepte = request.POST.get("decision") == "accepte"
    # La vue de poche propose des motifs en un bouton ; l'écran complet, un texte libre.
    commentaire = (request.POST.get("motif_rapide") or request.POST.get("commentaire", "")).strip()
    retour = "portail:poche" if request.POST.get("poche") else "portail:accords"
    if not accepte and not commentaire:
        messages.error(request, "Un refus doit être motivé : la direction devra arbitrer.")
        return redirect(retour)
    try:
        services.decider_accord(a, accepte, commentaire)
    except ValueError as e:
        messages.error(request, str(e))
    else:
        messages.success(request, "Accord enregistré." if accepte else "Refus enregistré, la direction est prévenue.")
    return redirect(retour)


@role_requis("cuisine", "magasin", "rh", "evenementiel")
@module_requis("poche")
def poche(request):
    """Module optionnel : les réponses à donner et les prochains événements, en gros."""
    dept = ROLES[role_courant(request)]["departement"]
    demandes = []
    for a in _accords_en_attente(dept):
        _, diffs = services.simuler_modification(a.modification.commande, a.modification.nb_apres)
        demandes.append((a, [d for d in diffs if d.departement == dept and "total" not in d.libelle]))
    evts = [(c, [l for l in services.besoins(c) if l.departement == dept and l.code != "baguettes_total"])
            for c in _evenements_semaine()]
    motifs = ["Pas assez de temps", "Pas assez de personnel", "Pas assez de matériel"]
    return render(request, "portail/poche.html", {"demandes": demandes, "evts": evts, "motifs": motifs})


# --- Direction ---------------------------------------------------------------------------------

@role_requis("direction")
def arbitrages(request):
    return render(request, "portail/arbitrages.html", {
        "modifs": Modification.objects.filter(statut=Modification.A_ARBITRER).select_related("commande")})


@role_requis("direction")
@require_POST
def arbitrer(request, pk):
    m = get_object_or_404(Modification, pk=pk)
    try:
        services.arbitrer(m, request.POST.get("decision") == "accepte", request.POST.get("commentaire", "").strip())
    except ValueError as e:
        messages.error(request, str(e))
    else:
        messages.success(request, "Arbitrage enregistré, le commercial est prévenu.")
    return redirect("portail:arbitrages")


@role_requis("direction")
def direction(request):
    debut, fin = _semaine()
    semaine = Commande.objects.filter(statut__in=ACTIVES + [Commande.FACTUREE], date_evenement__range=(debut, fin))
    agg = semaine.aggregate(couverts=Sum("nb_convives"), n=Count("id"))
    ca = sum((c.montant_htva for c in semaine), start=0)
    return render(request, "portail/direction.html", {
        "semaine": semaine, "couverts": agg["couverts"] or 0, "nb_evt": agg["n"], "ca": ca,
        "modifs_en_cours": Modification.objects.filter(statut__in=[Modification.EN_ACCORD, Modification.PRETE]).count(),
        "arbitrages": Modification.objects.filter(statut=Modification.A_ARBITRER).count(),
        "devis_attente": Commande.objects.filter(statut=Commande.DEVIS).count(),
        "missions_ko": Mission.objects.filter(statut__in=[Mission.ENVOYEE, Mission.DECLINEE],
                                              commande__statut__in=ACTIVES).count(),
        "debut": debut, "fin": fin,
    })


# --- Cuisine et magasin -----------------------------------------------------------------------

def _evenements_semaine():
    debut, fin = _semaine()
    return Commande.objects.filter(statut__in=ACTIVES, date_evenement__range=(debut, fin)).select_related("formule")


@role_requis("cuisine")
@module_requis("mrp")
def production(request):
    evts = [(c, [l for l in services.besoins(c) if l.departement == "cuisine"]) for c in _evenements_semaine()]
    return render(request, "portail/production.html", {"evts": evts})


@role_requis("cuisine")
@module_requis("purchase")
def achats(request):
    total = defaultdict(int)
    for c in _evenements_semaine():
        for l in services.besoins(c):
            if l.code.startswith("baguette_"):
                total[l.libelle.replace("Baguettes · ", "")] += l.quantite
    return render(request, "portail/achats.html", {"total": dict(total), "somme": sum(total.values()),
                                                     "evts": _evenements_semaine()})


@role_requis("magasin")
@module_requis("stock")
def materiel(request):
    evts = [(c, [l for l in services.besoins(c) if l.departement == "magasin"]) for c in _evenements_semaine()]
    return render(request, "portail/materiel.html", {"evts": evts})


# --- RH ----------------------------------------------------------------------------------------

@role_requis("rh")
@module_requis("shyfter")
def rh_besoins(request):
    evts = [(c, services.couverture_personnel(c))
            for c in Commande.objects.filter(statut__in=ACTIVES, date_evenement__gte=timezone.localdate())]
    return render(request, "portail/rh_besoins.html", {"evts": evts})


@role_requis("rh")
@module_requis("shyfter")
@require_POST
def rh_affecter(request, pk):
    c = get_object_or_404(Commande, pk=pk, statut__in=ACTIVES)
    n = services.affecter_equipe(c)
    envoyes = services.envoyer_liens(c)
    messages.success(request, f"{n} personne(s) affectée(s) depuis Shyfter, {envoyes} lien(s) envoyé(s) par SMS / WhatsApp.")
    return redirect(request.POST.get("next") or "portail:rh_besoins")


@role_requis("rh")
@module_requis("shyfter")
def rh_missions(request):
    ms = (Mission.objects.filter(commande__statut__in=ACTIVES)
          .filter(Q(statut__in=[Mission.ENVOYEE, Mission.DECLINEE, Mission.A_ENVOYER]) |
                  Q(statut=Mission.CONFIRMEE, version_vue__lt=F("commande__version")))
          .select_related("commande"))
    return render(request, "portail/rh_missions.html", {"missions": ms})


# --- Facturation ------------------------------------------------------------------------------

@role_requis("facturation")
@module_requis("account")
def facturation(request):
    return render(request, "portail/facturation.html", {
        "a_facturer": Commande.objects.filter(statut=Commande.CONFIRMEE).select_related("client"),
        "facturees": Commande.objects.filter(statut=Commande.FACTUREE).select_related("client")[:10],
    })


@role_requis("facturation")
@module_requis("account")
@require_POST
def facturer(request, pk):
    c = get_object_or_404(Commande, pk=pk)
    try:
        ref, canal = services.facturer(c)
    except ValueError as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"Facture {ref} créée dans Odoo et envoyée ({canal}).")
    return redirect("portail:facturation")


# --- Journal d'intégration --------------------------------------------------------------------

@role_requis()
def journal(request):
    return render(request, "portail/journal.html",
                  {"journal": JournalIntegration.objects.select_related("commande")[:100]})


# --- Liens publics (client et externe, sans compte) -------------------------------------------

def _lien_expire(commande):
    return timezone.localdate() > commande.date_evenement + timedelta(days=settings.LIEN_VALIDITE_JOURS)


def client_devis(request, token):
    c = get_object_or_404(Commande, token_client=token)
    if _lien_expire(c):
        return render(request, "portail/lien_expire.html", status=410)
    form = ModificationForm(initial={"nb_apres": c.nb_convives})
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "accepter" and c.statut == Commande.DEVIS:
            services.confirmer_commande(c, par="client")
            messages.success(request, "Merci ! Votre commande est confirmée.")
        elif action == "modifier" and c.statut == Commande.CONFIRMEE:
            form = ModificationForm(request.POST)
            if form.is_valid():
                nb = form.cleaned_data["nb_apres"]
                controle, _ = services.simuler_modification(c, nb)
                if not controle.bloquant and not request.POST.get("confirme"):
                    htva, tvac = services.montant_apres(c, nb, controle)
                    return render(request, "portail/public_confirmer.html", {
                        "c": c, "nb": nb, "motif": form.cleaned_data["motif"], "controle": controle,
                        "htva": htva, "tvac": tvac})
                try:
                    m = services.demander_modification(c, form.cleaned_data["nb_apres"],
                                                       form.cleaned_data["motif"], par="client")
                    messages.success(request, "Votre commande est mise à jour."
                                     if m.statut == Modification.APPLIQUEE
                                     else "Demande reçue : nous vous confirmons la nouvelle version rapidement.")
                except ValueError as e:
                    messages.error(request, str(e))
        return redirect("portail:client_devis", token=token)
    return render(request, "portail/public_devis.html", {"c": c, "form": form})


def mission(request, token):
    m = get_object_or_404(Mission.objects.select_related("commande"), token=token)
    if _lien_expire(m.commande):
        return render(request, "portail/lien_expire.html", status=410)
    if request.method == "POST":
        action = request.POST.get("action")
        if action in ("oui", "non"):
            services.repondre_mission(m, action == "oui")
        elif action == "lu":
            m.version_vue = m.commande.version
            m.save(update_fields=["version_vue"])
        m.refresh_from_db()
        if request.headers.get("HX-Request"):
            return render(request, "portail/_mission_reponse.html", {"m": m})
        return redirect("portail:mission", token=token)
    derniere = m.commande.versions.filter(numero__lte=m.version_vue).first() if m.version_vue else None
    return render(request, "portail/public_mission.html", {"m": m, "c": m.commande, "avant": derniere})


@role_requis("client")
def demo_client(request):
    return render(request, "portail/demo_liens.html", {
        "titre": "Liens reçus par les clients",
        "intro": "En vrai, le client reçoit ce lien par e-mail. Il n'a ni compte ni mot de passe.",
        "liens": [(c, "portail:client_devis", c.token_client)
                  for c in Commande.objects.exclude(statut__in=[Commande.DEMANDE, Commande.ANNULEE])],
    })


@role_requis("externe")
def demo_externe(request):
    return render(request, "portail/demo_liens.html", {
        "titre": "Liens reçus par les externes",
        "intro": "En vrai, l'externe reçoit ce lien par SMS ou WhatsApp. Il n'a ni compte ni application.",
        "liens": [(m, "portail:mission", m.token)
                  for m in Mission.objects.exclude(statut=Mission.A_ENVOYER).select_related("commande")],
    })


@role_requis()
def modules(request):
    """Le choix des modules : tout le monde le voit, la direction l'active ou le désactive."""
    peut_modifier = role_courant(request) == "direction"
    if request.method == "POST":
        technique = request.POST.get("technique", "")
        if not peut_modifier:
            messages.warning(request, "Seule la direction peut activer ou désactiver un module.")
        elif technique not in catalogue_modules.OPTIONNELS:
            messages.error(request, "Ce module est indispensable au scénario : il ne se désactive pas.")
        else:
            actif = request.POST.get("actif") == "1"
            ModuleChoisi.objects.update_or_create(
                technique=technique, defaults={"actif": actif, "modifie_par": request.user.get_username()})
            messages.success(request, f"Module « {catalogue_modules.OPTIONNELS[technique]} » "
                                      f"{'activé' if actif else 'désactivé'} : l'écran correspondant "
                                      f"{'réapparaît' if actif else 'disparaît'} du portail.")
        return redirect("portail:modules")
    noms = [m[0] for m in catalogue_modules.ODOO + catalogue_modules.OCA]
    try:
        etats = services.get_gateway().etat_modules(noms)
    except Exception:  # la page doit rester lisible même si Odoo est arrêté
        etats = None
    cat = catalogue_modules.catalogue(etats)
    routes = {a[1] for a in ROLES[role_courant(request)]["actions"]}
    return render(request, "portail/modules.html", {
        "groupes": catalogue_modules.lanceur(etats, routes),
        "odoo": cat["odoo"], "oca": cat["oca"], "conserve": cat["conserve"],
        "portail": catalogue_modules.PORTAIL, "etat_connu": etats is not None,
        "peut_modifier": peut_modifier, "url_odoo": settings.ODOO_PUBLIC_URL,
    })
