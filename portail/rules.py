"""Règles métier : calcul des besoins et contrôle des modifications.

Fonctions pures (sans base de données) pour pouvoir les tester et les expliquer.
Chaque ligne indique sa source : « terrain » (observée chez le client)
ou « hypothèse » (à valider avec Traiteur Géraldine).
Dans la cible Odoo, ces calculs correspondent aux nomenclatures à formule
(OCA mrp_bom_line_formula_quantity) et aux exceptions de vente (OCA sale_exception).
"""

from dataclasses import dataclass, field
from math import ceil

TERRAIN = "terrain"
HYPOTHESE = "hypothèse"

GARNITURES = [
    "Pain de viande",
    "Jambon du pays & comté",
    "Brie & sirop de Liège",
    "Dés de poulet",
]

DEPARTEMENTS = {
    "cuisine": "Cuisine",
    "magasin": "Magasin",
    "rh": "RH",
    "evenementiel": "Événementiel",
}


@dataclass
class Ligne:
    departement: str
    code: str
    libelle: str
    quantite: int
    unite: str
    source: str


def calculer_besoins(nb_convives, formule, p):
    """Liste des besoins (production, matériel, personnel) pour un nombre de convives.

    ``formule`` et ``p`` (Parametres) sont des objets avec les attributs utilisés ci-dessous.
    """
    n = nb_convives
    lignes = []

    # Cuisine — règle terrain : baguette en 6 morceaux, 4 morceaux par convive (1 par sorte).
    if formule.avec_sandwichs:
        sortes = len(GARNITURES)
        morceaux_par_sorte = n * p.morceaux_par_convive // sortes
        baguettes_par_sorte = ceil(morceaux_par_sorte / p.morceaux_par_baguette)
        for i, garniture in enumerate(GARNITURES):
            lignes.append(Ligne("cuisine", f"baguette_{i}", f"Baguettes · {garniture}",
                                baguettes_par_sorte, "baguettes", TERRAIN))
        lignes.append(Ligne("cuisine", "baguettes_total", "Baguettes à l'ancienne (total achats)",
                            baguettes_par_sorte * sortes, "baguettes", TERRAIN))
    lignes.append(Ligne("cuisine", "commis", "Commis en cuisine",
                        ceil(n / p.convives_par_commis), "personnes", HYPOTHESE))

    # Magasin — vaisselle avec marge de casse (hypothèse).
    marge = 1 + p.marge_materiel_pct / 100
    lignes += [
        Ligne("magasin", "assiettes", "Assiettes (3 par convive)", ceil(n * 3 * marge), "pièces", HYPOTHESE),
        Ligne("magasin", "verres", "Verres (2 par convive)", ceil(n * 2 * marge), "pièces", HYPOTHESE),
        Ligne("magasin", "couverts", "Sets de couverts", ceil(n * marge), "sets", HYPOTHESE),
        Ligne("magasin", "nappes", "Nappes", ceil(n / p.convives_par_table), "pièces", HYPOTHESE),
    ]

    # Événementiel — salle (hypothèse).
    lignes.append(Ligne("evenementiel", "tables", f"Tables de {p.convives_par_table}",
                        ceil(n / p.convives_par_table), "tables", HYPOTHESE))

    # RH — personnel transmis à Shyfter (hypothèse).
    if formule.avec_service:
        lignes += [
            Ligne("rh", "serveur", "Serveurs", ceil(n / p.convives_par_serveur), "personnes", HYPOTHESE),
            Ligne("rh", "maitre_hotel", "Maîtres d'hôtel", ceil(n / p.convives_par_maitre_hotel),
                  "personnes", HYPOTHESE),
        ]
    lignes.append(Ligne("rh", "chauffeur", "Chauffeurs", p.chauffeurs_par_evenement,
                        "personnes", HYPOTHESE))
    return lignes


def besoins_personnel(lignes):
    """Postes à pourvoir : {poste: nombre} (serveur, maitre_hotel, chauffeur, commis)."""
    postes = {}
    for l in lignes:
        if l.code in ("serveur", "maitre_hotel", "chauffeur", "commis"):
            postes[l.code] = l.quantite
    return postes


@dataclass
class LigneDiff:
    departement: str
    libelle: str
    avant: int
    apres: int
    unite: str
    source: str

    @property
    def delta(self):
        return self.apres - self.avant


def comparer(lignes_avant, lignes_apres):
    """Différences entre deux calculs, uniquement les lignes qui changent."""
    avant = {l.code: l for l in lignes_avant}
    diffs = []
    for l in lignes_apres:
        a = avant.get(l.code)
        q_avant = a.quantite if a else 0
        if q_avant != l.quantite:
            diffs.append(LigneDiff(l.departement, l.libelle, q_avant, l.quantite, l.unite, l.source))
    return diffs


def departements_impactes(diffs):
    ordre = list(DEPARTEMENTS)
    return sorted({d.departement for d in diffs}, key=ordre.index)


@dataclass
class Controle:
    niveau: str  # "ok", "info", "attention", "bloquant"
    message: str


@dataclass
class ResultatControle:
    jours_avant: int
    controles: list = field(default_factory=list)
    libre: bool = False  # dans les CGV : aucun accord à demander
    bloquant: bool = False
    nb_facturable_min: int = 0
    supplement_htva: float = 0

    def as_dict(self):
        return {
            "jours_avant": self.jours_avant,
            "libre": self.libre,
            "bloquant": self.bloquant,
            "nb_facturable_min": self.nb_facturable_min,
            "supplement_htva": self.supplement_htva,
            "controles": [{"niveau": c.niveau, "message": c.message} for c in self.controles],
        }


def controler_modification(nb_avant, nb_apres, jours_avant, p, prix_par_convive=0, nb_reference=None):
    """Contrôle d'une modification du nombre de convives selon les CGV (hypothèses à valider)."""
    r = ResultatControle(jours_avant=jours_avant)
    # Tolérance comptée depuis le nombre accepté, pas depuis la dernière version : pas de cumul.
    reference = nb_avant if nb_reference is None else nb_reference
    delta = nb_apres - nb_avant

    if jours_avant < 0:
        r.bloquant = True
        r.controles.append(Controle("bloquant", "L'événement est passé : modification impossible."))
        return r
    if delta == 0:
        r.bloquant = True
        r.controles.append(Controle("bloquant", "Le nombre de convives est identique."))
        return r

    r.libre = abs(nb_apres - reference) <= p.tolerance_modif_convives and jours_avant >= p.delai_modif_libre_jours
    regle = f"± {p.tolerance_modif_convives} personnes jusqu'à J-{p.delai_modif_libre_jours}"
    if r.libre:
        r.controles.append(Controle("ok", f"J-{jours_avant} : dans les CGV ({regle}), aucun accord requis."))
    else:
        r.controles.append(Controle(
            "attention", f"J-{jours_avant} : hors CGV ({regle}, à partir des {reference} personnes acceptées), "
                         "accord des 4 équipes requis."))

    if delta > 0:
        hausse_pct = round(delta * 100 / nb_avant) if nb_avant else 100
        r.controles.append(Controle("info", f"Hausse de {hausse_pct} %."))
        if not r.libre:
            ajoutes = max(nb_apres - reference, 0)
            r.supplement_htva = round(ajoutes * float(prix_par_convive) * p.surfacturation_hors_cgv_pct / 100, 2)
            if r.supplement_htva:
                r.controles.append(Controle(
                    "attention", f"Hors CGV : supplément de {p.surfacturation_hors_cgv_pct} % sur les "
                                 f"{ajoutes} couverts ajoutés ({r.supplement_htva:.2f} € HTVA)."))
    else:
        if jours_avant < p.delai_modif_libre_jours:
            r.nb_facturable_min = nb_avant
            r.controles.append(Controle(
                "attention", f"Baisse tardive : {nb_avant} couverts restent facturables (CGV)."))
        else:
            r.controles.append(Controle("info", f"Baisse de {-delta} couverts."))
    return r
