"""Configuration réservée à l'administrateur (retour PV n°8 : la config vient à la fin, pas dans les écrans métier)."""

from django.contrib import admin

from .models import (Accord, Client, Commande, CommandeVersion, Formule, JournalIntegration, Mission,
                     Modification, Parametres)


@admin.register(Parametres)
class ParametresAdmin(admin.ModelAdmin):
    fieldsets = [
        ("Règle terrain (fiche de production)", {"fields": ["morceaux_par_baguette", "morceaux_par_convive"]}),
        ("Personnel (hypothèses à valider)", {"fields": [
            "convives_par_serveur", "convives_par_maitre_hotel", "convives_par_commis", "seuil_second_chauffeur"]}),
        ("Matériel et salle (hypothèses)", {"fields": ["convives_par_table", "marge_materiel_pct"]}),
        ("CGV et devis (hypothèses)", {"fields": [
            "delai_modif_libre_jours", "delai_modif_direction_jours", "hausse_max_sans_direction_pct",
            "delai_relance_devis_heures", "taux_tva_pct"]}),
    ]

    def has_add_permission(self, request):
        return not Parametres.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Formule)
class FormuleAdmin(admin.ModelAdmin):
    list_display = ["nom", "prix_par_convive", "avec_sandwichs", "avec_service", "actif"]
    list_editable = ["actif"]


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ["nom", "type", "peppol_id"]
    search_fields = ["nom"]


class VersionInline(admin.TabularInline):
    model = CommandeVersion
    extra = 0
    readonly_fields = ["numero", "nb_convives", "montant_htva", "motif", "auteur", "cree_le"]


@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    list_display = ["reference", "titre", "client", "date_evenement", "nb_convives", "statut", "version"]
    list_filter = ["statut", "type_evenement"]
    search_fields = ["reference", "titre"]
    inlines = [VersionInline]


class AccordInline(admin.TabularInline):
    model = Accord
    extra = 0


@admin.register(Modification)
class ModificationAdmin(admin.ModelAdmin):
    list_display = ["commande", "nb_avant", "nb_apres", "statut", "cree_le"]
    list_filter = ["statut"]
    inlines = [AccordInline]


@admin.register(Mission)
class MissionAdmin(admin.ModelAdmin):
    list_display = ["personne", "poste", "commande", "statut"]
    list_filter = ["statut", "poste"]


@admin.register(JournalIntegration)
class JournalAdmin(admin.ModelAdmin):
    list_display = ["cree_le", "systeme", "action", "commande", "ok"]
    list_filter = ["systeme", "ok"]
