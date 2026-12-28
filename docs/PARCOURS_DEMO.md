# Parcours de démonstration : du devis au service

Trois parcours joués sur Odoo 18 le 28/12/2026. Données fictives uniquement (C8).

## Avant de commencer (5 minutes)

1. Lancer **Docker Desktop**, puis :
   `docker compose -f docker-compose.odoo.yml up -d`
2. Remettre des données fraîches (les dates sont calculées à partir du jour) :
   `$env:ERP_GATEWAY="odoo"; .venv\Scripts\python manage.py seed_demo --reset --vitrine`
3. Dans le même terminal : `.venv\Scripts\python manage.py runserver`, puis ouvrir http://localhost:8000/

On change de compte avec la liste en haut à droite. Si Odoo tombe en panne pendant l'oral : `Remove-Item Env:ERP_GATEWAY`, refaire `seed_demo --reset`, relancer le serveur (connecteur simulé, mêmes écrans).

## Parcours 1 · Une réception simple (environ 4 min)

| # | Compte | Action |
|---|--------|--------|
| 1 | Commercial | Nouvelle demande (date dans 7 jours, 60 convives) → **Enregistrer la demande** |
| 2 | Commercial | Devis à envoyer → **Envoyer le devis** |
| 3 | Client | Fiche commande → **Voir le lien envoyé au client** → **J'accepte le devis** |
| 4 | Cuisine, puis Magasin | Ma production de la semaine, Mes achats, Matériel à préparer |
| 5 | RH | Besoins en personnel → **Compléter l'équipe et envoyer les liens** |
| 6 | Extra | Missions non confirmées → **ouvrir** → **Je confirme ma présence** |
| 7 | Facturation | **Générer la facture** |

## Parcours 2 · Modification tardive avec refus (environ 5 min)

Commande fournie : mariage Lambert-Moreau, 120 convives, dans 9 jours.

| # | Compte | Action |
|---|--------|--------|
| 1 | Commercial | Commandes → le mariage → **Modifier la commande** → 150 (supplément hors CGV affiché : 306 € HTVA) |
| 2 | Cuisine | **Ma vue de poche** → **Oui** |
| 3 | Magasin, Événementiel | Accords à donner → **Accepter** |
| 4 | RH | Accords à donner → motif « Pas assez de personnel » → **Refuser** |
| 5 | Direction | Refus à arbitrer → **Accepter la modification** |
| 6 | Commercial | Commandes à confirmer → **Confirmer la version 2 et prévenir le client** |
| 7 | RH | **Compléter l'équipe et envoyer les liens** (de 8 à 10 serveurs) |
| 8 | Facturation | **Générer la facture** |

## Parcours 3 · Petit changement, report, annulation (environ 3 min)

| # | Compte | Action |
|---|--------|--------|
| 1 | Commercial, puis Client | Nouvelle commande de 80 convives, envoyée et acceptée (comme au parcours 1) |
| 2 | Client | Sur son lien : 90 convives → **Envoyer la demande**, le nouveau prix s’affiche → **Confirmer ma demande**. Aucun accord demandé, version 2 créée |
| 3 | Commercial | Fiche commande → **Annuler ou reporter** → nouvelle date et motif |
| 4 | Commercial | Même écran → **Annuler la commande** avec un motif |

## À dire honnêtement au jury

- Shyfter, les SMS / WhatsApp et l'envoi d'e-mails sont **simulés**.
- La **réalisation du service** (le jour J) n'a pas d'étape dans le portail : on passe de « confirmée » à « facturée ».
- La vue de poche est un écran du portail, pas un module Odoo. La direction peut la désactiver dans Applications.
- La page `mvp-traiteur-de-poche/` est une maquette séparée : ses données ne sont pas celles du portail.

## Si le jury demande « et si personne ne répond ? »

Commercial ou Direction : fiche commande → motif → **Retirer la modification**. La commande revient au nombre confirmé, dans le portail et dans Odoo. Après 24 h sans réponse, l'accueil de ces deux rôles la signale.

## Dossiers déjà prêts (avec `--vitrine`) : montrer une étape sans tout rejouer

| Dossier fictif | État | Qui montre quoi |
|---|---|---|
| Repas de midi, semaine 2 | Demande | Commercial : envoyer le devis |
| Anniversaire 50 ans Durant | Devis sans réponse | Commercial : relance, lien client |
| Mariage Lambert-Moreau | Confirmée, 120 | Point de départ du parcours 2 |
| Lancement produit Boréal | Accords en cours | Cuisine : répondre depuis la vue de poche |
| Banquet du cercle sportif | Refus RH | Direction : arbitrer |
| Gala de la fondation Aster | Accords complets | Commercial : confirmer la version 2 |
| Séminaire annuel Lenoir | Facturée | Facturation |
| Baptême de Louise | Annulée | Historique et motif |
