"""Tests des flux de bout en bout (scénario de la démo : mariage 120 → 150 à J-9)."""

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from portail import services
from portail.models import Accord, Commande, JournalIntegration, Mission, Modification


class ScenarioTest(TestCase):
    def setUp(self):
        call_command("seed_demo", verbosity=0)
        self.mariage = Commande.objects.get(titre="Mariage Lambert-Moreau")

    def _role(self, role):
        self.client.post(reverse("portail:choisir_role"), {"role": role})

    def test_seed(self):
        self.assertEqual(self.mariage.statut, Commande.CONFIRMEE)
        self.assertEqual(self.mariage.versions.count(), 1)
        self.assertTrue(JournalIntegration.objects.filter(systeme="shyfter", commande=self.mariage).exists())

    def test_modification_tous_acceptent(self):
        modif = services.demander_modification(self.mariage, 150, "Invités en plus", par="commercial")
        self.assertEqual(modif.accords.count(), 4)
        self.assertEqual(Commande.objects.get(pk=self.mariage.pk).statut, Commande.MODIF)
        for a in modif.accords.all():
            services.decider_accord(a, True)
        modif.refresh_from_db()
        self.assertEqual(modif.statut, Modification.PRETE)
        services.appliquer_modification(modif)
        c = Commande.objects.get(pk=self.mariage.pk)
        self.assertEqual((c.nb_convives, c.version, c.statut), (150, 2, Commande.CONFIRMEE))
        self.assertEqual(c.versions.count(), 2)
        self.assertTrue(c.journal.filter(action__contains="révision v2").exists())

    def test_refus_puis_arbitrage(self):
        modif = services.demander_modification(self.mariage, 150, "", par="commercial")
        accords = list(modif.accords.all())
        services.decider_accord(accords[0], False, "Pas assez de personnel")
        for a in accords[1:]:
            services.decider_accord(a, True)
        modif.refresh_from_db()
        self.assertEqual(modif.statut, Modification.A_ARBITRER)
        services.arbitrer(modif, True, "Renfort accordé")
        modif.refresh_from_db()
        self.assertEqual(modif.statut, Modification.PRETE)

    def test_direction_refuse(self):
        modif = services.demander_modification(self.mariage, 150, "", par="commercial")
        for a in modif.accords.all():
            services.decider_accord(a, a.departement != "rh", "complet")
        modif.refresh_from_db()
        services.arbitrer(modif, False)
        c = Commande.objects.get(pk=self.mariage.pk)
        self.assertEqual((c.nb_convives, c.statut), (120, Commande.CONFIRMEE))

    def test_missions_mises_a_jour(self):
        modif = services.demander_modification(self.mariage, 150, "", par="commercial")
        for a in modif.accords.all():
            services.decider_accord(a, True)
        services.appliquer_modification(Modification.objects.get(pk=modif.pk))
        confirmee = Mission.objects.filter(commande=self.mariage, statut=Mission.CONFIRMEE).first()
        self.assertTrue(confirmee.a_relire)
        # 150 convives → 6 serveurs : un poste de plus à pourvoir
        self.assertGreater(services.affecter_equipe(Commande.objects.get(pk=self.mariage.pk)), 0)

    def test_ecrans_par_role_en_moins_de_3_clics(self):
        """Chaque action rapide de l'accueil répond (1 clic depuis l'accueil)."""
        from portail.roles import ROLES
        for role, info in ROLES.items():
            self._role(role)
            self.assertEqual(self.client.get(reverse("portail:accueil")).status_code, 200, role)
            for label, url in info["actions"]:
                self.assertEqual(self.client.get(reverse(url)).status_code, 200, f"{role} / {label}")

    def test_roles_separes(self):
        self._role("cuisine")
        r = self.client.get(reverse("portail:facturation"))
        self.assertRedirects(r, reverse("portail:accueil"))

    def test_parcours_http_accord_cuisine(self):
        modif = services.demander_modification(self.mariage, 150, "", par="commercial")
        self._role("cuisine")
        a = modif.accords.get(departement="cuisine")
        self.client.post(reverse("portail:decider", args=[a.pk]), {"decision": "accepte"})
        self.assertEqual(Accord.objects.get(pk=a.pk).decision, Accord.ACCEPTE)
        # refus sans motif refusé
        a2 = modif.accords.get(departement="magasin")
        self._role("magasin")
        self.client.post(reverse("portail:decider", args=[a2.pk]), {"decision": "refuse"})
        self.assertEqual(Accord.objects.get(pk=a2.pk).decision, Accord.ATTENTE)

    def test_lien_mission_externe_sans_compte(self):
        m = self.mariage.missions.filter(statut=Mission.ENVOYEE).first()
        r = self.client.post(reverse("portail:mission", args=[m.token]), {"action": "oui"}, HTTP_HX_REQUEST="true")
        self.assertContains(r, "Présence confirmée")
        self.assertEqual(Mission.objects.get(pk=m.pk).statut, Mission.CONFIRMEE)

    def test_client_accepte_par_lien(self):
        devis = Commande.objects.get(statut=Commande.DEVIS)
        self.client.post(reverse("portail:client_devis", args=[devis.token_client]), {"action": "accepter"})
        self.assertEqual(Commande.objects.get(pk=devis.pk).statut, Commande.CONFIRMEE)

    def test_facturation_peppol(self):
        soiree = Commande.objects.get(titre="Soirée clients Exemplia")
        ref, canal = services.facturer(soiree)
        self.assertEqual(canal, "Peppol")
        self.assertEqual(Commande.objects.get(pk=soiree.pk).statut, Commande.FACTUREE)

    def test_apercu_htmx(self):
        self._role("commercial")
        r = self.client.get(reverse("portail:apercu", args=[self.mariage.pk]), {"nb_apres": 150})
        self.assertContains(r, "120 → 150")
        self.assertContains(r, "Baguettes")
