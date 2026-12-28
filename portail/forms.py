from datetime import timedelta

from django import forms
from django.db.models import Q
from django.utils import timezone

from .models import Client, Commande, Formule

INPUT = ("w-full rounded-xl border border-ligne bg-white px-3 py-2.5 text-base "
         "focus:border-or focus:outline-none focus:ring-2 focus:ring-or/30")


class StyledMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.setdefault("class", INPUT)


class DemandeForm(StyledMixin, forms.ModelForm):
    """UC1 : une seule saisie, les champs obligatoires sont ceux dont la cuisine et la RH ont besoin."""

    client_nom = forms.CharField(label="Client", max_length=120,
                                 help_text="Données fictives uniquement (prototype).")
    client_type = forms.ChoiceField(label="Type de client", choices=Client.TYPES)
    client_email = forms.EmailField(label="E-mail du client", required=False)

    class Meta:
        model = Commande
        fields = ["titre", "type_evenement", "date_evenement", "heure_debut", "lieu",
                  "nb_convives", "formule", "nb_vegetariens", "allergies", "notes"]
        labels = {
            "titre": "Intitulé", "type_evenement": "Type d'événement", "date_evenement": "Date",
            "heure_debut": "Heure de début", "lieu": "Lieu", "nb_convives": "Nombre de convives",
            "formule": "Formule", "nb_vegetariens": "Dont végétariens", "allergies": "Allergies",
            "notes": "Remarques",
        }
        widgets = {
            "date_evenement": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "heure_debut": forms.TimeInput(attrs={"type": "time"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["client_nom"].widget.attrs["list"] = "clients-connus"
        self.fields["formule"].queryset = Formule.objects.filter(actif=True)
        self.fields["nb_convives"].widget.attrs["min"] = 1

    def clean_date_evenement(self):
        d = self.cleaned_data["date_evenement"]
        if d < timezone.localdate() + timedelta(days=2):
            raise forms.ValidationError("L'événement doit être au moins à J+2.")
        return d

    def save(self, commit=True):
        client, _ = Client.objects.get_or_create(
            nom=self.cleaned_data["client_nom"],
            defaults={"type": self.cleaned_data["client_type"], "email": self.cleaned_data["client_email"]})
        self.instance.client = client
        return super().save(commit)


class ClientForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Client
        fields = ["nom", "type", "email", "telephone", "adresse", "peppol_id", "notes"]
        labels = {"nom": "Nom", "type": "Type de client", "email": "E-mail", "telephone": "Téléphone",
                  "adresse": "Adresse", "peppol_id": "Identifiant Peppol", "notes": "Notes"}
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def clean_nom(self):
        nom = self.cleaned_data["nom"].strip()
        # Le nom sert de clé avec Odoo : pas de doublon.
        if Client.objects.filter(nom__iexact=nom).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Une fiche porte déjà ce nom.")
        return nom


class ModificationForm(StyledMixin, forms.Form):
    nb_apres = forms.IntegerField(label="Nouveau nombre de convives", min_value=1, max_value=5000)
    motif = forms.CharField(label="Motif (optionnel)", max_length=200, required=False)


class RechercheForm(StyledMixin, forms.Form):
    """COM-02 : retrouver un dossier par référence ou client, filtrer par date et statut."""

    EN_COURS, TOUTES = "", "toutes"
    q = forms.CharField(label="Référence, client ou intitulé", required=False, max_length=80)
    statut = forms.ChoiceField(label="Statut", required=False,
                               choices=[(EN_COURS, "En cours (hors annulées)"), (TOUTES, "Toutes")]
                               + Commande.STATUTS)
    du = forms.DateField(label="Du", required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    au = forms.DateField(label="Au", required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))

    def filtrer(self, qs):
        if not self.is_valid():
            return qs.exclude(statut=Commande.ANNULEE)
        d = self.cleaned_data
        if d["q"]:
            qs = qs.filter(Q(reference__icontains=d["q"]) | Q(client__nom__icontains=d["q"])
                           | Q(titre__icontains=d["q"]))
        if d["statut"] == self.EN_COURS:
            qs = qs.exclude(statut=Commande.ANNULEE)
        elif d["statut"] != self.TOUTES:
            qs = qs.filter(statut=d["statut"])
        if d["du"]:
            qs = qs.filter(date_evenement__gte=d["du"])
        if d["au"]:
            qs = qs.filter(date_evenement__lte=d["au"])
        return qs


class ReportForm(StyledMixin, forms.Form):
    nouvelle_date = forms.DateField(label="Nouvelle date", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    motif = forms.CharField(label="Motif", max_length=150)

    def clean_nouvelle_date(self):
        d = self.cleaned_data["nouvelle_date"]
        if d < timezone.localdate() + timedelta(days=2):
            raise forms.ValidationError("La nouvelle date doit être au moins à J+2.")
        return d


class AnnulationForm(StyledMixin, forms.Form):
    motif = forms.CharField(label="Motif de l'annulation", max_length=150)
