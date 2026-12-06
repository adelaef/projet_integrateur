# Modèle de données du portail (schéma entité-association)

Généré à partir de [`portail/models.py`](../portail/models.py) (état au dernier commit). Données fictives uniquement (contrainte C8).

## Principe

Le portail ne garde **que ce qui lui est propre** : le dossier de l'événement, ses versions, les demandes de modification et leurs accords, les missions envoyées par lien, le journal des échanges. Tout ce qui est « gestion d'entreprise » reste dans **Odoo** (la référence `odoo_ref` relie les deux) : clients comptables, produits, recettes, ordres de fabrication, achats, stock, factures. Le personnel reste dans **Shyfter**.

## Schéma

```mermaid
erDiagram
    CLIENT ||--o{ COMMANDE : "passe"
    FORMULE ||--o{ COMMANDE : "est vendue dans"
    COMMANDE ||--o{ COMMANDE_VERSION : "a pour historique"
    COMMANDE ||--o{ MODIFICATION : "fait l'objet de"
    MODIFICATION ||--o{ ACCORD : "demande"
    COMMANDE ||--o{ MISSION : "mobilise"
    COMMANDE ||--o{ JOURNAL_INTEGRATION : "trace"

    CLIENT {
        int id PK
        string nom
        string type "particulier, entreprise, collectivite"
        string email
        string telephone
        string peppol_id "facture electronique B2B"
    }
    FORMULE {
        int id PK
        string nom
        decimal prix_par_convive
        bool avec_sandwichs "declenche la recette des baguettes"
        bool avec_service "personnel de salle"
        bool actif
    }
    COMMANDE {
        int id PK
        string reference UK "CMD-2026-0001"
        int client_id FK
        int formule_id FK
        string titre
        string type_evenement
        date date_evenement
        time heure_debut
        string lieu
        int nb_convives
        int nb_facturable_min
        int nb_vegetariens
        string allergies
        string statut "demande, devis_envoye, confirmee, en_modification, facturee, annulee"
        int version
        string odoo_ref "sale.order dans Odoo"
        string facture_ref
        string facture_canal "Peppol ou e-mail"
        uuid token_client UK "lien du client"
        datetime cree_le
        datetime devis_envoye_le
        datetime confirme_le
    }
    COMMANDE_VERSION {
        int id PK
        int commande_id FK
        int numero "v1, v2, v3"
        int nb_convives
        date date_evenement
        decimal montant_htva
        string motif
        string auteur
        datetime cree_le
    }
    MODIFICATION {
        int id PK
        int commande_id FK
        int nb_avant
        int nb_apres
        string motif
        string demandee_par
        string statut "en_accord, a_arbitrer, prete, appliquee, refusee"
        json controles "regles CGV evaluees"
        bool direction_requise
        string decision_direction
        datetime cree_le
        datetime cloturee_le
    }
    ACCORD {
        int id PK
        int modification_id FK
        string departement "cuisine, magasin, rh, evenementiel"
        string decision "attente, accepte, refuse"
        string commentaire
        datetime decide_le
    }
    MISSION {
        int id PK
        int commande_id FK
        string personne "nom fictif, source reelle : Shyfter"
        string poste "serveur, maitre_hotel, chauffeur, commis"
        uuid token UK "lien de la mission"
        string statut "a_envoyer, envoyee, confirmee, declinee"
        int version_vue
        datetime envoyee_le
        datetime repondu_le
    }
    JOURNAL_INTEGRATION {
        int id PK
        int commande_id FK "facultatif"
        string systeme "odoo, shyfter, message, peppol, email, portail"
        string action
        string detail
        bool ok
        datetime cree_le
    }
    PARAMETRES {
        int id PK "une seule ligne"
        int morceaux_par_baguette
        int morceaux_par_convive
        int convives_par_serveur "hypothese"
        int convives_par_maitre_hotel "hypothese"
        int convives_par_commis "hypothese"
        int seuil_second_chauffeur "hypothese"
        int convives_par_table "hypothese"
        int marge_materiel_pct "hypothese"
        int delai_modif_libre_jours "modification libre au-dela de 10 jours"
        int delai_modif_direction_jours "direction arbitre sous 5 jours"
        int hausse_max_sans_direction_pct "30 pour cent"
        int delai_relance_devis_heures
        decimal taux_tva_pct
    }
    MODULE_CHOISI {
        int id PK
        string technique UK "ex. account, purchase"
        bool actif
        string modifie_par
        datetime modifie_le
    }
```

`PARAMETRES` et `MODULE_CHOISI` ne sont reliés à aucune autre table : ce sont des réglages (règles métier modifiables par l'administrateur, modules activés par la direction).

## Ce qui n'est pas dans cette base (et où c'est)

| Donnée | Où | Lien avec le portail |
|---|---|---|
| Devis, bon de commande, révisions (S00034, S00034-01…) | Odoo (Ventes + OCA `sale_order_revision`) | `COMMANDE.odoo_ref` |
| Accords par département côté Odoo | Odoo (OCA `sale_tier_validation`) | un accord du portail = une étape d'accord Odoo |
| Règles CGV (< 5 jours, > 30 %) | Odoo (OCA `sale_exception`) et `portail/rules.py` | `MODIFICATION.controles` |
| Recettes, ordres de fabrication, achats, stock | Odoo (Fabrication, Achats, Inventaire + OCA `mrp_bom_line_formula_quantity`) | quantités calculées affichées aux écrans Cuisine et Magasin |
| Factures, envoi Peppol | Odoo (Facturation, Peppol) | `COMMANDE.facture_ref`, `facture_canal` |
| Disponibilités et dossier du personnel | Shyfter (conservé) | `MISSION.personne` (nom fictif dans le prototype) |
| Comptes de connexion et groupes de rôles | Django (`auth_user`, `auth_group`) | un groupe par rôle (`commercial`, `cuisine`…) |

## Règles d'intégrité à citer

- Une commande a une référence unique et un jeton client unique : le lien envoyé au client ne se devine pas.
- Un client ou une formule ne peut pas être supprimé tant qu'une commande l'utilise (suppression protégée).
- Supprimer une commande supprime aussi ses versions, modifications, accords, missions et ses lignes de journal. Dans l'usage normal une commande n'est pas supprimée mais **annulée** (statut `annulee`) : son historique reste consultable.
- Chaque modification de convives crée une nouvelle version : l'ancienne reste consultable (traçabilité, voir `COMMANDE_VERSION`).
- Une mission porte son propre jeton : l'extra ne voit que sa mission, jamais les autres commandes.
