"""Tests des règles métier (sans base de données)."""

from types import SimpleNamespace

from django.test import SimpleTestCase

from portail import rules

P = SimpleNamespace(
    morceaux_par_baguette=6, morceaux_par_convive=4, convives_par_serveur=25,
    convives_par_maitre_hotel=100, convives_par_commis=60, seuil_second_chauffeur=200,
    convives_par_table=10, marge_materiel_pct=10, delai_modif_libre_jours=10,
    delai_modif_direction_jours=5, hausse_max_sans_direction_pct=30,
)
BUFFET = SimpleNamespace(avec_sandwichs=True, avec_service=True)


def q(lignes, code):
    return next(l.quantite for l in lignes if l.code == code)


class BaguettesTest(SimpleTestCase):
    def test_regle_terrain_30_couverts(self):
        """Fiche de production réelle : 30 couverts = 120 morceaux = 20 baguettes, 5 par sorte."""
        lignes = rules.calculer_besoins(30, BUFFET, P)
        self.assertEqual(q(lignes, "baguettes_total"), 20)
        self.assertEqual(q(lignes, "baguette_0"), 5)

    def test_mariage_120_puis_150(self):
        self.assertEqual(q(rules.calculer_besoins(120, BUFFET, P), "baguettes_total"), 80)
        self.assertEqual(q(rules.calculer_besoins(150, BUFFET, P), "baguettes_total"), 100)

    def test_arrondi_superieur(self):
        # 31 convives : 31 morceaux par sorte → 6 baguettes par sorte (on ne coupe pas de baguette en plus)
        self.assertEqual(q(rules.calculer_besoins(31, BUFFET, P), "baguette_0"), 6)

    def test_sans_sandwichs(self):
        lignes = rules.calculer_besoins(100, SimpleNamespace(avec_sandwichs=False, avec_service=False), P)
        self.assertFalse(any(l.code.startswith("baguette") for l in lignes))
        self.assertFalse(any(l.code == "serveur" for l in lignes))


class PersonnelTest(SimpleTestCase):
    def test_serveurs_et_chauffeurs(self):
        postes = rules.besoins_personnel(rules.calculer_besoins(120, BUFFET, P))
        self.assertEqual(postes, {"commis": 2, "serveur": 5, "maitre_hotel": 2, "chauffeur": 1})
        self.assertEqual(rules.besoins_personnel(rules.calculer_besoins(210, BUFFET, P))["chauffeur"], 2)


class ComparaisonTest(SimpleTestCase):
    def test_departements_impactes(self):
        diffs = rules.comparer(rules.calculer_besoins(120, BUFFET, P), rules.calculer_besoins(150, BUFFET, P))
        self.assertEqual(rules.departements_impactes(diffs), ["cuisine", "magasin", "rh", "evenementiel"])
        serveurs = next(d for d in diffs if d.libelle == "Serveurs")
        self.assertEqual((serveurs.avant, serveurs.apres, serveurs.delta), (5, 6, 1))


class ControleCGVTest(SimpleTestCase):
    def test_dans_les_delais(self):
        r = rules.controler_modification(120, 150, 15, P)
        self.assertFalse(r.direction_requise)
        self.assertEqual(r.controles[0].niveau, "ok")

    def test_tardive_sans_direction(self):
        r = rules.controler_modification(120, 150, 9, P)  # +25 % à J-9
        self.assertFalse(r.direction_requise)
        self.assertEqual(r.controles[0].niveau, "attention")

    def test_tres_tardive_direction(self):
        self.assertTrue(rules.controler_modification(120, 130, 3, P).direction_requise)

    def test_hausse_forte_direction(self):
        self.assertTrue(rules.controler_modification(100, 140, 20, P).direction_requise)

    def test_baisse_tardive_reste_facturable(self):
        r = rules.controler_modification(120, 100, 7, P)
        self.assertEqual(r.nb_facturable_min, 120)

    def test_bloquants(self):
        self.assertTrue(rules.controler_modification(120, 150, -1, P).bloquant)
        self.assertTrue(rules.controler_modification(120, 120, 9, P).bloquant)
