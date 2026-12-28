# Plan de tests, protocole de jeu de rôle et critères Go / No-Go

Prototype du portail Traiteur Géraldine branché sur Odoo 18 + modules OCA. **Données fictives uniquement (C8)** : aucun test n'utilise de donnée réelle du client, y compris pour les personnes qui testent.

> **État des résultats.** Les colonnes « Résultat » des séances de jeu de rôle et d'acceptation sont **vides** : elles se remplissent pendant les séances. Seuls les tests automatiques ont déjà un résultat (44 réussis au dernier commit). Les seuils chiffrés des critères Go/No-Go sont **proposés par le groupe**, à valider avec le client.

## 1. Objectif et principes

Vérifier que la solution fait ce que les user stories demandent **et** que des personnes du métier s'en servent sans aide. Les tests se font dans un environnement **séparé de la production** : Odoo local de test (base `traiteur`, données fictives), remise à zéro avant chaque séance avec `manage.py seed_demo --reset`.

| Niveau | Quoi | Qui | Où | Quand |
|---|---|---|---|---|
| 1. Tests unitaires et fonctionnels | Règles métier, écrans, droits par rôle | Équipe projet (automatique) | Machine de développement | À chaque modification |
| 2. Test de bout en bout | Parcours complet avec Odoo | Équipe projet | Portail branché sur Odoo local | Avant chaque démo |
| 3. Jeu de rôle | Chaque membre tient un rôle du scénario | 6 membres du groupe | Portail + Odoo, démo | Avant l'oral |
| 4. Test avec une personne peu à l'aise avec le numérique | Fiche mission sur téléphone | 1 à 2 personnes extérieures au groupe | Téléphone personnel | Avant l'oral |
| 5. Acceptation par le client | Scénarios réels par rôle | Représentants de Traiteur Géraldine | Environnement de test | Avant toute mise en production |

## 2. Niveau 1 : tests automatiques (existants)

49 tests, tous réussis à la dernière exécution (`python manage.py test portail`). Ils tournent sur la passerelle **simulée** (Odoo et Shyfter ne sont pas appelés).

| Famille | Nombre | Ce que ça vérifie |
|---|---|---|
| Règles métier (`test_rules.py`) | 11 | Quantités de baguettes (règle de terrain, arrondi au-dessus), besoins en personnel, départements concernés, règles CGV (écart de ± 15 personnes, J-8), baisse tardive facturable |
| Parcours et écrans (`test_flux.py`, scénario principal) | 18 | Tolérance non cumulable, retrait d’une modification, prix montré au client, lien expiré, vue de poche, petite modification sans accord, modification 120 → 150, accords, refus puis arbitrage, mise à jour des missions, un écran par rôle atteignable en un clic, rôles séparés, lien client, lien extra sans compte, facture Peppol, aperçu dynamique |
| Retrouver, annuler, reporter | 7 | Recherche par client, référence, statut, période ; report avec ancienne date conservée ; annulation motivée |
| Connexion et droits | 7 | Redirection sans compte, rôle issu du groupe, seule la direction change les modules, écran masqué si module désactivé |
| Mode démo | 4 | Connexion en un clic, refus hors démo, seuls les rôles internes |
| Page « Architecture et modules » | 2 | Liste des modules, accès réservé aux connectés |

**Ce que ces tests ne couvrent pas :** les appels réels à Odoo (vérifiés à la main par script et dans le navigateur, **pas automatisés**), Shyfter et les SMS (simulés), l'affichage sur différents téléphones.

## 3. Niveau 2 : test de bout en bout avec Odoo

À refaire avant chaque démo, base remise à zéro. Critère de réussite : **aucune erreur** et les références Odoo cohérentes à chaque étape.

| # | Étape (rôle) | Résultat attendu dans le portail | Résultat attendu dans Odoo | Résultat |
|---|---|---|---|---|
| E1 | Commercial : modifier le mariage de 120 à 150 convives | Quatre accords demandés, référence S…-01 | Version -01 en brouillon avec le circuit d'accord | |
| E2 | Cuisine, Magasin, Événementiel : accepter | Accords enregistrés | Étapes d'accord validées | |
| E3 | RH : refuser avec motif | Refus visible, passe à l'arbitrage | Refus enregistré | |
| E4 | Direction : accepter avec un motif | Arbitrage enregistré, commercial prévenu | Circuit validé après le refus | |
| E5 | Commercial : confirmer la version 2 | 150 convives, 25 baguettes par sorte | Version -01 confirmée, fabrication de 150, ancienne version annulée | |
| E6 | Commercial : reporter au 21/12 | Version 3, nouvelle date | Version -02 confirmée, date d'engagement mise à jour | |
| E7 | Commercial : annuler une autre commande | Bandeau « annulée » | Commande et fabrication annulées | |
| E8 | Facturation : facturer | Référence de facture, canal | Facture comptabilisée | |

## 4. Niveau 3 : protocole de jeu de rôle (6 membres)

**But :** détecter les blocages que les tests automatiques ne voient pas (vocabulaire, clics, ordre des écrans).
**Préparation :** `seed_demo --reset`, Docker et Odoo lancés, écran de connexion démo ouvert, un chronomètre.
**Déroulé (≈ 30 minutes) :** chaque membre prend un rôle ; l'animateur lit la consigne, **sans montrer où cliquer**. Un observateur note.

| Rôle joué | Consigne donnée | Ce qu'on observe |
|---|---|---|
| Commercial | « Le client Lambert-Moreau passe de 120 à 150 convives. Faites la modification. » | Trouve la commande ? Comprend l'aperçu de l'impact ? |
| Cuisine | « Vous avez une demande d'accord. Acceptez-la. » | Lit les quantités de baguettes ? Hésite sur accepter ou refuser ? |
| Magasin | Idem pour le matériel | Idem |
| RH | « Il manque du personnel. Refusez en expliquant pourquoi. » | Comprend l'obligation de motiver ? |
| Direction | « Un département a refusé. Tranchez. » | Comprend ce qui est en jeu (CGV, refus) ? |
| Commercial (retour) | « Confirmez la nouvelle version. » | Comprend ce que « confirmer v2 » déclenche ? |

**Grille de relevé (par personne et par tâche) :**

| Tâche | Réussie sans aide (oui/non) | Nombre de clics | Durée | Hésitation ou erreur observée | Anomalie à enregistrer |
|---|---|---|---|---|---|
| | | | | | |

## 5. Niveau 4 : test avec une personne peu à l'aise avec le numérique

**Pourquoi :** les extras (personnel de salle, chauffeurs) utilisent la fiche mission sur **téléphone**, sans compte. C'est le point le plus exposé du projet.
**Qui :** 1 à 2 personnes extérieures au groupe, peu habituées aux outils numériques, **sans formation préalable**. Elles ne voient que des données fictives.
**Matériel :** leur propre téléphone ; le lien de la fiche mission reçu par message.

| # | Tâche | Critère de réussite |
|---|---|---|
| M1 | Ouvrir le lien reçu | La page s'affiche sans explication |
| M2 | Dire à quelle heure et où se passe l'événement | Réponse correcte en moins de 30 secondes |
| M3 | Confirmer sa présence | Bouton trouvé et utilisé sans aide |
| M4 | Décliner une autre mission | Idem, et la personne comprend que RH est prévenu |
| M5 | Après une modification (nouvelle date), repérer ce qui a changé | Remarque le bandeau « mis à jour » sans qu'on le montre |

**À noter aussi :** taille des boutons au doigt, lisibilité au soleil ou en pleine lumière, vocabulaire non compris, besoin de demander de l'aide.

## 6. Niveau 5 : acceptation par le client

Scénarios par rôle, joués par les futurs utilisateurs de Traiteur Géraldine (commercial, cuisine, magasin, RH, événementiel, facturation, direction), sur l'environnement de test. Les seuils des règles CGV (5 jours, 30 %) et le périmètre de chaque rôle sont **validés à cette occasion** : ce sont aujourd'hui des hypothèses.

## 7. Critères de passage en production (Go / No-Go)

Le passage en production n'est autorisé que si **tous** les critères suivants sont remplis.

| # | Critère | Seuil proposé | Statut actuel |
|---|---|---|---|
| G1 | Tests automatiques | 100 % réussis | ✅ 49/49 |
| G2 | Bout en bout avec Odoo (E1 à E8) | 8/8 sans erreur, rejoué sur base propre | ⏳ vérifié à la main, à refaire sur base remise à zéro avant l'oral |
| G3 | Aucune anomalie bloquante ouverte | 0 anomalie de gravité « bloquante » | ⏳ registre à tenir |
| G4 | Jeu de rôle | Chaque tâche réussie sans aide par au moins 5 membres sur 6 | ⏳ à faire |
| G5 | Fiche mission sur téléphone | Tâches M1 à M4 réussies sans aide par chaque testeur | ⏳ à faire |
| G6 | Règles métier validées par le client | Seuils CGV, quantités hors baguettes, périmètre des rôles confirmés | ❌ hypothèses à ce jour |
| G7 | Connecteurs réels | Shyfter et messagerie branchés avec les clés du client | ❌ simulés à ce jour |
| G8 | Données de base | Produits, recettes, clients, comptes fournis par le client | ❌ données fictives à ce jour |
| G9 | Utilisateurs clés formés | Formation faite pour chaque rôle | ❌ à faire (voir gestion du changement) |
| G10 | Accord formel de la direction | Décision signée | ❌ à faire |

**Lecture honnête pour l'oral :** à ce jour le prototype remplit G1 et en grande partie G2 ; G6 à G10 relèvent du client et d'une phase de mise en œuvre qui ne fait pas partie de ce projet. **Décision :** Go uniquement si G1 à G10 sont remplis ; un seul « No-Go » suffit à repousser. La décision est prise par la direction, avec le responsable des opérations du client.

## 8. Registre des anomalies (modèle)

| N° | Date | Découverte par | Écran / rôle | Description | Gravité (bloquante, majeure, mineure) | Traitement | État |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

**Gravité :** *bloquante* = empêche un parcours complet ; *majeure* = contournement possible mais pénible ; *mineure* = cosmétique ou vocabulaire.

## 9. Livrables de la phase de tests

1. Configuration validée : Odoo (apps et modules OCA) et réglages du portail, à l'état testé.
2. Ce plan de tests.
3. Le registre des anomalies rempli.
4. Un **procès-verbal d'acceptation** par les utilisateurs clés.
5. La **décision de mise en production** signée par la direction.

### Modèle de procès-verbal d'acceptation (fictif)

> Date : ____ · Environnement : test (données fictives)
> Scénarios joués : ____ · Participants (rôle) : ____
> Anomalies ouvertes : ____ (dont bloquantes : ____)
> Décision des utilisateurs clés : ☐ acceptée ☐ acceptée sous réserves ☐ refusée
> Réserves : ____
> Signatures : ____
