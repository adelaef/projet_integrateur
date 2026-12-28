"""Tests des flux de bout en bout (scénario de la démo : mariage 120 → 150 à J-9)."""

from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from portail import services
from portail.models import Accord, Commande, JournalIntegration, Mission, Modification


@override_settings(PORTAIL_ROLE_LIBRE=True)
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

    def test_petite_modification_sans_accord(self):
        jour = self.mariage.date_evenement  # J-9, +10 personnes : dans les CGV
        modif = services.demander_modification(self.mariage, 130, "", par="commercial")
        c = Commande.objects.get(pk=self.mariage.pk)
        self.assertEqual(modif.accords.count(), 0)
        self.assertEqual(modif.statut, Modification.APPLIQUEE)
        self.assertEqual((c.nb_convives, c.version, c.statut, c.date_evenement),
                         (130, 2, Commande.CONFIRMEE, jour))

    def test_la_tolerance_ne_se_cumule_pas(self):
        services.demander_modification(self.mariage, 135, "", par="client")
        c = Commande.objects.get(pk=self.mariage.pk)
        controle, _ = services.simuler_modification(c, 150)
        self.assertFalse(controle.libre)
        self.assertEqual(controle.supplement_htva, 306.0)  # 30 couverts au-delà des 120 acceptés

    def test_retrait_debloque_la_commande(self):
        modif = services.demander_modification(self.mariage, 150, "", par="commercial")
        services.retirer_modification(modif, "Le client renonce", par="commercial")
        c = Commande.objects.get(pk=self.mariage.pk)
        self.assertEqual((c.statut, c.nb_convives, modif.statut), (Commande.CONFIRMEE, 120, Modification.RETIREE))
        services.annuler_commande(c, "Essai", par="commercial")

    def test_le_client_voit_le_prix_avant_d_envoyer(self):
        url = reverse("portail:client_devis", args=[self.mariage.token_client])
        r = self.client.post(url, {"action": "modifier", "nb_apres": 150})
        self.assertContains(r, "Dont un supplément")
        self.assertFalse(self.mariage.modifications.exists())
        self.client.post(url, {"action": "modifier", "nb_apres": 150, "confirme": "1"})
        self.assertTrue(self.mariage.modifications.exists())

    def test_lien_expire_apres_l_evenement(self):
        url = reverse("portail:client_devis", args=[self.mariage.token_client])
        with self.settings(LIEN_VALIDITE_JOURS=-30):
            self.assertEqual(self.client.get(url).status_code, 410)

    def test_fiche_client(self):
        self.client.post(reverse("portail:choisir_role"), {"role": "commercial"})
        r = self.client.post(reverse("portail:client_nouveau"), {"nom": "Client Test (fictif)", "type": "entreprise"})
        self.assertEqual(r.status_code, 302)
        self.assertContains(self.client.get(reverse("portail:clients"), {"q": "Client Test"}), "Client Test (fictif)")
        self.assertContains(self.client.get(r.url), "Nouvelle demande pour ce client")
        doublon = self.client.post(reverse("portail:client_nouveau"), {"nom": "client test (fictif)", "type": "entreprise"})
        self.assertContains(doublon, "porte déjà ce nom")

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
        # 150 convives → 10 serveurs : des postes en plus à pourvoir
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

    def test_vue_de_poche_repond_sur_les_memes_donnees(self):
        modif = services.demander_modification(self.mariage, 150, "", par="commercial")
        self.client.post(reverse("portail:choisir_role"), {"role": "cuisine"})
        self.assertContains(self.client.get(reverse("portail:poche")), "Pouvez-vous suivre ?")
        a = modif.accords.get(departement="cuisine")
        r = self.client.post(reverse("portail:decider", args=[a.pk]), {"poche": "1", "motif_rapide": "Pas assez de temps"})
        self.assertRedirects(r, reverse("portail:poche"))
        a.refresh_from_db()
        self.assertEqual((a.decision, a.commentaire), (Accord.REFUSE, "Pas assez de temps"))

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


@override_settings(PORTAIL_ROLE_LIBRE=True)
class RetrouverAnnulerReporterTest(TestCase):
    """COM-02 (retrouver un dossier) et COM-05 (annuler ou reporter)."""

    def setUp(self):
        call_command("seed_demo", verbosity=0)
        self.mariage = Commande.objects.get(titre="Mariage Lambert-Moreau")
        self.client.post(reverse("portail:choisir_role"), {"role": "commercial"})

    def _liste(self, **params):
        return list(self.client.get(reverse("portail:commandes"), params).context["commandes"])

    def test_recherche_par_client_reference_et_statut(self):
        self.assertEqual(self._liste(q="lambert"), [self.mariage])
        self.assertEqual(self._liste(q=self.mariage.reference), [self.mariage])
        self.assertEqual({c.statut for c in self._liste(statut=Commande.DEVIS)}, {Commande.DEVIS})

    def test_filtre_par_periode(self):
        d = self.mariage.date_evenement
        self.assertEqual(self._liste(du=d.isoformat(), au=d.isoformat()), [self.mariage])

    def test_report_garde_l_ancienne_date(self):
        ancienne = self.mariage.date_evenement
        nouvelle = ancienne + timedelta(days=14)
        n = services.reporter_commande(self.mariage, nouvelle, "Salle indisponible", par="commercial")
        c = Commande.objects.get(pk=self.mariage.pk)
        self.assertEqual((c.date_evenement, c.version, c.statut), (nouvelle, 2, Commande.CONFIRMEE))
        self.assertEqual(c.versions.get(numero=1).date_evenement, ancienne)
        self.assertIn(f"{ancienne:%d/%m/%Y}", c.versions.get(numero=2).motif)
        # Les présences données pour l'ancienne date sont à reconfirmer
        self.assertGreater(n, 0)
        self.assertFalse(c.missions.filter(statut__in=[Mission.ENVOYEE, Mission.CONFIRMEE]).exists())

    def test_annulation_distincte_et_motivee(self):
        with self.assertRaises(ValueError):
            services.annuler_commande(self.mariage, "  ", par="commercial")
        services.annuler_commande(self.mariage, "Mariage reporté sine die", par="commercial")
        c = Commande.objects.get(pk=self.mariage.pk)
        self.assertEqual(c.statut, Commande.ANNULEE)
        self.assertNotIn(c, self._liste())
        self.assertIn(c, self._liste(statut=Commande.ANNULEE))
        self.assertTrue(c.journal.filter(systeme="shyfter", action__contains="annulé").exists())
        m = c.missions.filter(statut=Mission.CONFIRMEE).first()
        self.assertContains(self.client.get(reverse("portail:mission", args=[m.token])), "Événement annulé")

    def test_pas_pendant_une_modification(self):
        services.demander_modification(self.mariage, 150, "", par="commercial")
        with self.assertRaises(ValueError):
            services.reporter_commande(Commande.objects.get(pk=self.mariage.pk),
                                       self.mariage.date_evenement + timedelta(days=7), "x", par="commercial")

    def test_parcours_http_report(self):
        url = reverse("portail:annuler_reporter", args=[self.mariage.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        nouvelle = self.mariage.date_evenement + timedelta(days=7)
        r = self.client.post(url, {"action": "reporter", "nouvelle_date": nouvelle.isoformat(), "motif": "Météo"})
        self.assertRedirects(r, reverse("portail:commande", args=[self.mariage.pk]))
        self.assertEqual(Commande.objects.get(pk=self.mariage.pk).date_evenement, nouvelle)

    def test_reserve_au_commercial(self):
        self.client.post(reverse("portail:choisir_role"), {"role": "cuisine"})
        r = self.client.get(reverse("portail:annuler_reporter", args=[self.mariage.pk]))
        self.assertRedirects(r, reverse("portail:accueil"))


@override_settings(PORTAIL_ROLE_LIBRE=True)
class PageModulesTest(TestCase):
    def test_page_architecture_liste_les_modules_choisis(self):
        self.client.post(reverse("portail:choisir_role"), {"role": "commercial"})
        r = self.client.get(reverse("portail:modules"))
        self.assertEqual(r.status_code, 200)
        for technique in ("sale_management", "mrp", "sale_order_revision", "sale_tier_validation", "Shyfter"):
            self.assertContains(r, technique)

    def test_sans_role_renvoie_a_l_accueil(self):
        self.assertRedirects(self.client.get(reverse("portail:modules")), reverse("portail:accueil"))


class ConnexionEtModulesTest(TestCase):
    """Connexion avec rôle issu du groupe, et choix des modules par la direction."""

    def setUp(self):
        call_command("seed_demo", verbosity=0)

    def _connecter(self, compte):
        # les mots de passe de démo ne valent que si DEBUG est actif : on force la session
        from django.contrib.auth import get_user_model
        self.client.force_login(get_user_model().objects.get(username=compte))

    def test_sans_compte_on_est_renvoye_a_la_connexion(self):
        self.assertRedirects(self.client.get(reverse("portail:accueil")), reverse("portail:connexion"))
        self.assertRedirects(self.client.get(reverse("portail:commandes")), reverse("portail:connexion"))

    def test_le_menu_de_role_est_inactif_sans_mode_libre(self):
        r = self.client.post(reverse("portail:choisir_role"), {"role": "direction"})
        self.assertRedirects(r, reverse("portail:connexion"))

    def test_le_role_vient_du_groupe_du_compte(self):
        self._connecter("cuisine")
        r = self.client.get(reverse("portail:accueil"))
        self.assertEqual(r.context["role"], "cuisine")
        # un compte cuisine ne peut pas ouvrir l'écran de la direction
        self.assertRedirects(self.client.get(reverse("portail:arbitrages")), reverse("portail:accueil"))

    def test_mot_de_passe_de_demo_en_local(self):
        with override_settings(DEBUG=True):
            call_command("seed_demo", verbosity=0)
        self.assertTrue(self.client.login(username="commercial", password="demo-commercial"))

    def test_seule_la_direction_change_les_modules(self):
        self._connecter("cuisine")
        self.client.post(reverse("portail:modules"), {"technique": "account", "actif": "0"})
        from portail.models import ModuleChoisi
        self.assertFalse(ModuleChoisi.objects.exists())
        self._connecter("direction")
        self.client.post(reverse("portail:modules"), {"technique": "account", "actif": "0"})
        self.assertFalse(ModuleChoisi.objects.get(technique="account").actif)

    def test_module_indispensable_non_desactivable(self):
        self._connecter("direction")
        self.client.post(reverse("portail:modules"), {"technique": "sale_tier_validation", "actif": "0"})
        from portail.models import ModuleChoisi
        self.assertFalse(ModuleChoisi.objects.exists())

    def test_module_desactive_masque_l_ecran(self):
        self._connecter("direction")
        self.client.post(reverse("portail:modules"), {"technique": "account", "actif": "0"})
        self._connecter("facturation")
        accueil = self.client.get(reverse("portail:accueil"))
        self.assertNotContains(accueil, reverse("portail:facturation"))
        self.assertRedirects(self.client.get(reverse("portail:facturation")), reverse("portail:accueil"))
        self._connecter("direction")
        self.client.post(reverse("portail:modules"), {"technique": "account", "actif": "1"})
        self._connecter("facturation")
        self.assertEqual(self.client.get(reverse("portail:facturation")).status_code, 200)


class ConnexionDemoTest(TestCase):
    """Mode démo : connexion en un clic à un compte fictif, coupé hors démo."""

    def setUp(self):
        call_command("seed_demo", verbosity=0)

    @override_settings(PORTAIL_DEMO=True)
    def test_un_clic_connecte_au_compte_choisi(self):
        r = self.client.post(reverse("portail:connexion_demo"), {"role": "magasin"})
        self.assertRedirects(r, reverse("portail:accueil"))
        self.assertEqual(self.client.get(reverse("portail:accueil")).context["role"], "magasin")
        # changer de compte en plein scénario
        self.client.post(reverse("portail:connexion_demo"), {"role": "direction"})
        self.assertEqual(self.client.get(reverse("portail:accueil")).context["role"], "direction")

    @override_settings(PORTAIL_DEMO=True)
    def test_l_ecran_de_connexion_propose_les_comptes(self):
        r = self.client.get(reverse("portail:connexion"))
        for libelle in ("Commercial", "Cuisine", "Direction", "Facturation"):
            self.assertContains(r, libelle)

    @override_settings(PORTAIL_DEMO=False)
    def test_hors_demo_la_connexion_en_un_clic_est_refusee(self):
        r = self.client.post(reverse("portail:connexion_demo"), {"role": "direction"})
        self.assertEqual(r.status_code, 404)
        self.assertRedirects(self.client.get(reverse("portail:accueil")), reverse("portail:connexion"))

    @override_settings(PORTAIL_DEMO=True)
    def test_seuls_les_roles_internes_se_connectent(self):
        self.assertEqual(self.client.post(reverse("portail:connexion_demo"), {"role": "admin"}).status_code, 404)
