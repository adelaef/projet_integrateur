from datetime import timedelta

from django import forms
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
            "date_evenement": forms.DateInput(attrs={"type": "date"}),
            "heure_debut": forms.TimeInput(attrs={"type": "time"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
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


class ModificationForm(StyledMixin, forms.Form):
    nb_apres = forms.IntegerField(label="Nouveau nombre de convives", min_value=1, max_value=5000)
    motif = forms.CharField(label="Motif (optionnel)", max_length=200, required=False)
