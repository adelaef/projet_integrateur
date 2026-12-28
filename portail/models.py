"""Modèle de données du portail.

Le portail garde ce qui sert au parcours métier (demande, accords, missions, historique).
Dans la cible, la commande, la facture et les stocks vivent dans Odoo : le champ
``odoo_ref`` relie chaque commande à son bon de commande Odoo (sale.order).
Toutes les données de démonstration sont fictives (contrainte C8 du cadrage).
"""

import uuid
from datetime import date
from decimal import Decimal

from django.db import models
from django.utils import timezone


class Parametres(models.Model):
    """Paramètres des règles métier, modifiables par l'administrateur (Django admin).

    Une seule ligne. Les règles marquées « hypothèse » doivent être validées
    avec Traiteur Géraldine avant toute mise en production.
    """

    # Règle terrain (fiche de production réelle) : baguette coupée en 6, 4 morceaux par convive.
    morceaux_par_baguette = models.PositiveSmallIntegerField(default=6)
    morceaux_par_convive = models.PositiveSmallIntegerField(default=4)
    # Hypothèses à valider
    convives_par_serveur = models.PositiveSmallIntegerField(default=15)
    convives_par_maitre_hotel = models.PositiveSmallIntegerField(default=100)
    convives_par_commis = models.PositiveSmallIntegerField(default=60)
    chauffeurs_par_evenement = models.PositiveSmallIntegerField(default=2)
    surfacturation_hors_cgv_pct = models.PositiveSmallIntegerField(default=15)
    convives_par_table = models.PositiveSmallIntegerField(default=10)
    marge_materiel_pct = models.PositiveSmallIntegerField(default=10)
    taux_tva_pct = models.DecimalField(max_digits=4, decimal_places=1, default=Decimal("12.0"))
    tolerance_modif_convives = models.PositiveSmallIntegerField(
        default=15, help_text="Écart (± personnes) accepté sans accord des départements."
    )
    delai_modif_libre_jours = models.PositiveSmallIntegerField(
        default=8, help_text="Jusqu'à ce nombre de jours avant l'événement, un petit écart est libre."
    )
    delai_relance_devis_heures = models.PositiveSmallIntegerField(default=24)

    class Meta:
        verbose_name = "paramètres des règles"
        verbose_name_plural = "paramètres des règles"

    def __str__(self):
        return "Paramètres des règles métier"

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Formule(models.Model):
    nom = models.CharField(max_length=80)
    prix_par_convive = models.DecimalField(max_digits=7, decimal_places=2)
    description = models.CharField(max_length=200, blank=True)
    avec_sandwichs = models.BooleanField(
        default=True, help_text="Applique la règle des baguettes (4 sortes, 4 morceaux par convive)."
    )
    avec_service = models.BooleanField(default=True, help_text="Personnel de salle sur place.")
    actif = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.nom} ({self.prix_par_convive} €/pers.)"


class Client(models.Model):
    PARTICULIER, ENTREPRISE, COLLECTIVITE = "particulier", "entreprise", "collectivite"
    TYPES = [(PARTICULIER, "Particulier"), (ENTREPRISE, "Entreprise"), (COLLECTIVITE, "Collectivité")]

    nom = models.CharField(max_length=120)
    type = models.CharField(max_length=20, choices=TYPES, default=PARTICULIER)
    email = models.EmailField(blank=True)
    telephone = models.CharField(max_length=30, blank=True)
    peppol_id = models.CharField(
        max_length=40, blank=True, help_text="Identifiant Peppol (B2B uniquement), ex. 0208:0123456789"
    )
    adresse = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True, help_text="Préférences, contact sur place… Pas de donnée sensible.")

    def __str__(self):
        return self.nom


class Commande(models.Model):
    DEMANDE, DEVIS, CONFIRMEE, MODIF, FACTUREE, ANNULEE = (
        "demande", "devis_envoye", "confirmee", "en_modification", "facturee", "annulee",
    )
    STATUTS = [
        (DEMANDE, "Demande"),
        (DEVIS, "Devis envoyé"),
        (CONFIRMEE, "Confirmée"),
        (MODIF, "Modification en cours"),
        (FACTUREE, "Facturée"),
        (ANNULEE, "Annulée"),
    ]
    TYPES_EVT = [
        ("mariage", "Mariage"),
        ("entreprise", "Événement d'entreprise"),
        ("collectivite", "Collectivité"),
        ("prive", "Fête privée"),
    ]

    reference = models.CharField(max_length=20, unique=True, blank=True)
    titre = models.CharField(max_length=120)
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="commandes")
    formule = models.ForeignKey(Formule, on_delete=models.PROTECT)
    type_evenement = models.CharField(max_length=20, choices=TYPES_EVT, default="mariage")
    date_evenement = models.DateField()
    heure_debut = models.TimeField(null=True, blank=True)
    lieu = models.CharField(max_length=120)
    nb_convives = models.PositiveIntegerField()
    supplement_htva = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"))
    nb_facturable_min = models.PositiveIntegerField(
        default=0, help_text="Minimum facturable après une baisse tardive (CGV, hypothèse)."
    )
    nb_vegetariens = models.PositiveIntegerField(default=0)
    allergies = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    statut = models.CharField(max_length=20, choices=STATUTS, default=DEMANDE)
    version = models.PositiveIntegerField(default=1)
    odoo_ref = models.CharField(max_length=30, blank=True, help_text="Référence du sale.order dans Odoo")
    facture_ref = models.CharField(max_length=30, blank=True)
    facture_canal = models.CharField(max_length=30, blank=True)
    token_client = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    cree_le = models.DateTimeField(auto_now_add=True)
    devis_envoye_le = models.DateTimeField(null=True, blank=True)
    confirme_le = models.DateTimeField(null=True, blank=True)
    personnel_transmis_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["date_evenement"]

    def __str__(self):
        return f"{self.reference} · {self.titre}"

    def save(self, *args, **kwargs):
        if not self.reference:
            annee = (self.date_evenement or date.today()).year
            dernier = Commande.objects.filter(reference__startswith=f"CMD-{annee}-").count()
            self.reference = f"CMD-{annee}-{dernier + 1:04d}"
        super().save(*args, **kwargs)

    @property
    def jours_avant(self):
        return (self.date_evenement - timezone.localdate()).days

    @property
    def nb_facturable(self):
        return max(self.nb_convives, self.nb_facturable_min)

    @property
    def montant_htva(self):
        return (Decimal(str(self.formule.prix_par_convive)) * self.nb_facturable
                + self.supplement_htva).quantize(Decimal("0.01"))

    @property
    def montant_tvac(self):
        taux = Parametres.get().taux_tva_pct
        return (self.montant_htva * (1 + taux / 100)).quantize(Decimal("0.01"))

    @property
    def modification_en_cours(self):
        return self.modifications.filter(
            statut__in=[Modification.EN_ACCORD, Modification.A_ARBITRER, Modification.PRETE]
        ).first()

    @property
    def devis_a_relancer(self):
        if self.statut != self.DEVIS or not self.devis_envoye_le:
            return False
        delai = Parametres.get().delai_relance_devis_heures
        return (timezone.now() - self.devis_envoye_le).total_seconds() > delai * 3600


class CommandeVersion(models.Model):
    """Historique : chaque changement validé crée une nouvelle version (OCA sale_order_revision)."""

    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name="versions")
    numero = models.PositiveIntegerField()
    nb_convives = models.PositiveIntegerField()
    date_evenement = models.DateField(null=True, blank=True)
    montant_htva = models.DecimalField(max_digits=10, decimal_places=2)
    motif = models.CharField(max_length=200)
    auteur = models.CharField(max_length=40)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-numero"]
        unique_together = [("commande", "numero")]


class Modification(models.Model):
    EN_ACCORD, A_ARBITRER, PRETE, APPLIQUEE, REFUSEE, RETIREE = (
        "en_accord", "a_arbitrer", "prete", "appliquee", "refusee", "retiree",
    )
    STATUTS = [
        (EN_ACCORD, "En attente des accords"),
        (A_ARBITRER, "À arbitrer par la direction"),
        (PRETE, "Prête à confirmer"),
        (APPLIQUEE, "Appliquée"),
        (REFUSEE, "Refusée"),
        (RETIREE, "Retirée"),
    ]

    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name="modifications")
    nb_avant = models.PositiveIntegerField()
    nb_apres = models.PositiveIntegerField()
    motif = models.CharField(max_length=200, blank=True)
    demandee_par = models.CharField(max_length=40)
    statut = models.CharField(max_length=20, choices=STATUTS, default=EN_ACCORD)
    controles = models.JSONField(default=dict)
    decision_direction = models.CharField(max_length=200, blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)
    cloturee_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-cree_le"]

    def __str__(self):
        return f"{self.commande.reference} : {self.nb_avant} → {self.nb_apres}"

    @property
    def refus(self):
        return self.accords.filter(decision=Accord.REFUSE)


class Accord(models.Model):
    DEPARTEMENTS = [
        ("cuisine", "Cuisine"),
        ("magasin", "Magasin"),
        ("rh", "RH"),
        ("evenementiel", "Événementiel"),
    ]
    ATTENTE, ACCEPTE, REFUSE = "attente", "accepte", "refuse"
    DECISIONS = [(ATTENTE, "En attente"), (ACCEPTE, "Accepté"), (REFUSE, "Refusé")]

    modification = models.ForeignKey(Modification, on_delete=models.CASCADE, related_name="accords")
    departement = models.CharField(max_length=20, choices=DEPARTEMENTS)
    decision = models.CharField(max_length=10, choices=DECISIONS, default=ATTENTE)
    commentaire = models.CharField(max_length=200, blank=True)
    decide_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [("modification", "departement")]
        ordering = ["departement"]


class Mission(models.Model):
    POSTES = [
        ("serveur", "Service en salle"),
        ("maitre_hotel", "Maître d'hôtel"),
        ("chauffeur", "Chauffeur"),
        ("commis", "Commis de cuisine"),
    ]
    A_ENVOYER, ENVOYEE, CONFIRMEE, DECLINEE = "a_envoyer", "envoyee", "confirmee", "declinee"
    STATUTS = [
        (A_ENVOYER, "À envoyer"),
        (ENVOYEE, "Lien envoyé"),
        (CONFIRMEE, "Confirmée"),
        (DECLINEE, "Ne peut pas venir"),
    ]

    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name="missions")
    personne = models.CharField(max_length=80, help_text="Nom fictif, la source réelle reste Shyfter")
    poste = models.CharField(max_length=20, choices=POSTES)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    statut = models.CharField(max_length=20, choices=STATUTS, default=A_ENVOYER)
    version_vue = models.PositiveIntegerField(default=0)
    envoyee_le = models.DateTimeField(null=True, blank=True)
    repondu_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["poste", "personne"]

    def __str__(self):
        return f"{self.personne} · {self.get_poste_display()}"

    @property
    def a_relire(self):
        return self.statut == self.CONFIRMEE and self.version_vue < self.commande.version


class JournalIntegration(models.Model):
    """Trace de chaque échange avec un système externe (Odoo, Shyfter, SMS/WhatsApp, Peppol)."""

    SYSTEMES = [
        ("odoo", "Odoo"),
        ("shyfter", "Shyfter"),
        ("message", "SMS / WhatsApp"),
        ("peppol", "Peppol"),
        ("email", "E-mail"),
        ("portail", "Portail"),
    ]

    commande = models.ForeignKey(
        Commande, on_delete=models.CASCADE, related_name="journal", null=True, blank=True
    )
    systeme = models.CharField(max_length=20, choices=SYSTEMES)
    action = models.CharField(max_length=120)
    detail = models.TextField(blank=True)
    ok = models.BooleanField(default=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-cree_le", "-id"]
        verbose_name = "journal d'intégration"


class ModuleChoisi(models.Model):
    """Module activé ou non pour le client (choix de la direction, écran « Architecture et modules »)."""

    technique = models.CharField(max_length=60, unique=True)
    actif = models.BooleanField(default=True)
    modifie_par = models.CharField(max_length=150, blank=True)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "module choisi"
        verbose_name_plural = "modules choisis"

    def __str__(self):
        return f"{self.technique} : {'actif' if self.actif else 'désactivé'}"
