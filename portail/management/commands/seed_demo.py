"""Données de démonstration, toutes fictives (contrainte C8 : aucune donnée réelle du client).

    python manage.py seed_demo          # ajoute les données si la base est vide
    python manage.py seed_demo --reset  # efface tout et recommence (avant une démo)
"""

import os
from datetime import time, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.utils import timezone

from portail import services
from portail.roles import ROLES_INTERNES
from portail.models import Client, Commande, Formule, JournalIntegration, Parametres


class Command(BaseCommand):
    help = "Charge le scénario de démonstration (mariage fictif de 120 convives à J-9)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true")
        parser.add_argument("--vitrine", action="store_true", help="Ajoute un dossier à chaque étape du parcours.")

    def _comptes(self):
        # Un compte par rôle (le groupe porte la clé du rôle). En ligne (DEBUG=0), le mot de passe vient de
        # DJANGO_DEMO_PASSWORD ; en local il vaut « demo-<identifiant> ».
        User = get_user_model()
        mdp_demo = os.environ.get("DJANGO_DEMO_PASSWORD")
        for cle in ROLES_INTERNES:
            groupe, _ = Group.objects.get_or_create(name=cle)
            compte, _ = User.objects.get_or_create(username=cle, defaults={"email": f"{cle}@example.org"})
            compte.groups.set([groupe])
            mdp_compte = mdp_demo or (f"demo-{cle}" if settings.DEBUG else None)
            if mdp_compte:
                compte.set_password(mdp_compte)
            else:
                compte.set_unusable_password()
            compte.save()

    def _vitrine(self, cmd, buffet, cocktail):
        """Des dossiers fictifs arrêtés à chaque étape, pour que chaque rôle ait quelque chose à faire."""
        def client(nom, type_):
            return Client.objects.create(nom=f"{nom} (fictif)", type=type_, email="contact@example.org")

        def confirmee(nom, type_, titre, type_evt, jours, nb, formule, lieu, equipe=True):
            c = cmd(client(nom, type_), formule, titre, type_evt, jours, nb, f"{lieu} (fictif)")
            services.envoyer_devis(c)
            services.confirmer_commande(c, par="client")
            if equipe:
                services.affecter_equipe(c)
                services.envoyer_liens(c)
                for m in c.missions.all()[1:]:
                    services.repondre_mission(m, True)
            return c

        def modification(c, nb, motif, decisions):
            modif = services.demander_modification(c, nb, motif, par="commercial")
            for a in modif.accords.all():
                if a.departement in decisions:
                    ok = decisions[a.departement]
                    services.decider_accord(a, ok, "" if ok else "Pas assez de personnel ce jour-là")
            return modif

        P, E, A = Client.PARTICULIER, Client.ENTREPRISE, Client.COLLECTIVITE
        modification(confirmee("Atelier Boréal SRL", E, "Lancement produit Boréal", "entreprise", 11, 90, cocktail,
                               "Halle des Forges, Charleroi"), 130, "Partenaires invités en plus",
                     {"magasin": True})
        modification(confirmee("Cercle sportif du Val", A, "Banquet du cercle sportif", "collectivite", 14, 110,
                               buffet, "Salle du Val, Wavre"), 150, "Deux équipes en plus",
                     {"cuisine": True, "magasin": True, "evenementiel": True, "rh": False})
        tout = dict.fromkeys(("cuisine", "magasin", "rh", "evenementiel"), True)
        modification(confirmee("Fondation Aster", A, "Gala de la fondation Aster", "entreprise", 18, 140, buffet,
                               "Orangerie Aster, Louvain-la-Neuve"), 170, "Liste d'invités définitive", tout)
        services.facturer(confirmee("Cabinet Lenoir et associés", E, "Séminaire annuel Lenoir", "entreprise", -4,
                                    60, cocktail, "Moulin Lenoir, Nivelles"))
        services.annuler_commande(confirmee("Famille Petit", P, "Baptême de Louise", "prive", 25, 40, cocktail,
                                            "Maison de village, Éghezée", equipe=False),
                                  "Cérémonie reportée par la famille", par="commercial")

    def handle(self, *args, reset=False, vitrine=False, **opts):
        if reset:
            JournalIntegration.objects.all().delete()
            Commande.objects.all().delete()
            Client.objects.all().delete()
            Formule.objects.all().delete()
        elif Commande.objects.exists():
            self.stdout.write("Données déjà présentes (utilise --reset pour recommencer).")
            self._comptes()
            return

        Parametres.get()
        today = timezone.localdate()
        buffet = Formule.objects.create(nom="Buffet Tradition", prix_par_convive=Decimal("68.00"),
                                        description="Sandwichs baguette, buffet chaud, desserts")
        cocktail = Formule.objects.create(nom="Cocktail dînatoire", prix_par_convive=Decimal("42.00"),
                                          description="Pièces cocktail et sandwichs baguette")
        Formule.objects.create(nom="Repas collectivité", prix_par_convive=Decimal("9.50"), avec_sandwichs=False,
                               avec_service=False, description="Livraison de repas, sans service")

        maries = Client.objects.create(nom="Famille Lambert-Moreau (fictif)", type=Client.PARTICULIER,
                                       email="maries@example.org")
        societe = Client.objects.create(nom="Société Exemplia SA (fictif)", type=Client.ENTREPRISE,
                                        email="events@example.com", peppol_id="0208:0123456789")
        ecole = Client.objects.create(nom="École communale des Tilleuls (fictif)", type=Client.COLLECTIVITE)
        prive = Client.objects.create(nom="M. et Mme Durant (fictif)", type=Client.PARTICULIER)

        def cmd(client, formule, titre, type_evt, jours, nb, lieu, **kw):
            c = Commande(client=client, formule=formule, titre=titre, type_evenement=type_evt,
                         date_evenement=today + timedelta(days=jours), heure_debut=time(15, 30),
                         lieu=lieu, nb_convives=nb, **kw)
            return services.enregistrer_demande(c)

        # Scénario principal : mariage confirmé, 120 convives, à J-9 → passera à 150.
        mariage = cmd(maries, buffet, "Mariage Lambert-Moreau", "mariage", 9, 120,
                      "Domaine des Tilleuls (fictif), Namur", nb_vegetariens=12,
                      allergies="2 sans gluten (tables 3 et 6)")
        services.envoyer_devis(mariage)
        services.confirmer_commande(mariage, par="client")
        services.affecter_equipe(mariage)
        services.envoyer_liens(mariage)
        for i, m in enumerate(mariage.missions.all()):
            if i % 3 != 2:
                services.repondre_mission(m, True)

        # Événement d'entreprise confirmé (client B2B Peppol)
        soiree = cmd(societe, cocktail, "Soirée clients Exemplia", "entreprise", 5, 80,
                     "Salle Panorama (fictif), Liège")
        services.envoyer_devis(soiree)
        services.confirmer_commande(soiree, par="commercial")

        # Devis envoyé il y a 2 jours, sans réponse → relance
        anniv = cmd(prive, cocktail, "Anniversaire 50 ans Durant", "prive", 21, 45,
                    "Salle Saint-Roch (fictif), Gembloux")
        services.envoyer_devis(anniv)
        Commande.objects.filter(pk=anniv.pk).update(devis_envoye_le=timezone.now() - timedelta(days=2))

        # Nouvelle demande à transformer en devis
        cmd(ecole, Formule.objects.get(nom="Repas collectivité"), "Repas de midi, semaine 2",
            "collectivite", 12, 180, "École communale des Tilleuls (fictif)")

        if vitrine:
            self._vitrine(cmd, buffet, cocktail)

        for n, fiche in enumerate(Client.objects.order_by("pk"), start=1):
            fiche.telephone = f"0400 00 00 {n:02d}"
            fiche.email = fiche.email or "contact@example.org"
            fiche.adresse = f"Rue de l'Exemple {n}, 5000 Namur (fictif)"
            fiche.save()
            services.get_gateway().enregistrer_client(fiche)

        self._comptes()

        # En ligne (DEBUG=0), le mot de passe admin vient de DJANGO_ADMIN_PASSWORD, jamais d'une valeur connue.
        mdp = os.environ.get("DJANGO_ADMIN_PASSWORD") or ("admin-demo" if settings.DEBUG else None)
        if mdp:
            admin, _ = get_user_model().objects.get_or_create(
                username="admin", defaults={"email": "admin@example.org", "is_staff": True, "is_superuser": True})
            admin.set_password(mdp)
            admin.save()
        else:
            self.stdout.write(self.style.WARNING("DJANGO_ADMIN_PASSWORD absent : pas de compte admin créé."))
        self.stdout.write(self.style.SUCCESS(
            f"Scénario chargé : {mariage.reference} (120 convives, J-9)."
            + (" Admin : admin / admin-demo. Comptes : commercial, cuisine… / demo-<identifiant>."
               if mdp == "admin-demo" else "")))
