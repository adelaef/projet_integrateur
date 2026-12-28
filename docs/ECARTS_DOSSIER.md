# Écarts du dossier par rapport au modèle CycloMax (17/20)

Source de comparaison : *Groupe 2 – PI_CycloMax – Version finale* (année précédente, 17/20, 121 pages, Odoo configuré **sans code**).
Notre atout : un prototype codé branché sur un vrai Odoo. Le risque : un dossier moins complet que le leur.

> **Limite de cette liste :** seul le protocole de tests est signalé « à faire » dans PASSATION (la grille des risques est faite). Les autres écarts (RACI, ERD, RGPD, contraintes non fonctionnelles, budget du changement, hébergement) viennent de ma comparaison avec CycloMax, pas de PASSATION.  elle est faite à partir du dépôt (code, README, PASSATION). Je n'ai pas vu votre dossier Word : la colonne « État » dit ce que le dépôt contient, **pas** ce que vos autres documents contiennent. Ce qui est marqué « à vérifier » est à confronter à votre dossier.
> Rappel C8 : aucune donnée réelle du client dans les documents ni dans les outils d'IA.

## Tableau des écarts

| # | Section chez CycloMax | État chez nous | Action | Matière déjà dans le dépôt | Effort |
|---|---|---|---|---|---|
| 1 | Situation actuelle : besoins par processus, valeur attendue (opérationnelle, stratégique, financière) | À vérifier (contexte résumé dans PASSATION §1) | Rédiger un tableau « processus → besoin » et 3 paragraphes de valeur | PASSATION §1 (8 outils sans lien, modification tardive) | Moyen |
| 2 | Ishikawa, gap analysis AS-IS / TO-BE, BPMN | À vérifier | Un Ishikawa sur « une modification tardive est retapée partout », un tableau AS-IS/TO-BE, un BPMN du flux 120 → 150 | Scénario du README (flux 4), journal des échanges | Moyen |
| 3 | Cas d'usage par acteur | Partiel : cas d'usage dans les user stories (cours) | Un schéma par rôle (7 rôles internes + client + extra) | `portail/roles.py` (actions par rôle) | Faible |
| 4 | **Matrice RACI** | Absent du dépôt (à vérifier dans votre dossier) | Tableau processus × rôles (R/A/C/I) | Rôles et accords : qui décide quoi (cuisine, magasin, RH, événementiel, direction) | **Faible** |
| 5 | Modules Odoo avec user stories numérotées | Partiel : correspondance Odoo/OCA (README) et page « Architecture et modules » | Tableau module → user stories (IDs COM-xx etc.) → écran du portail | `portail/modules.py`, README « Correspondance » | Faible |
| 6 | **Contraintes non fonctionnelles** (ergonomie, performance, disponibilité, sécurité, évolutivité, qualité des données, coût) | Absent du dépôt (à vérifier dans votre dossier) | Une page par catégorie, chiffrée (ex. ≤ 3 clics, responsive téléphone) | Retour PV n°8 « 3 clics » ; fiche mission mobile ; modules activables (évolutivité) | Moyen |
| 7 | **Modèle de données (ERD)** | Absent du dépôt (à vérifier dans votre dossier) : le schéma | Générer un schéma entité-association (Mermaid) depuis les modèles | `portail/models.py` : Client, Formule, Commande, CommandeVersion, Modification, Accord, Mission, JournalIntegration, ModuleChoisi | **Faible** |
| 8 | Architecture logicielle (3-tiers) et justification du langage | Fait dans le document d'argumentation (Python/Django, passerelle) ; à reporter dans le dossier | Reprendre le schéma portail → passerelle → Odoo / Shyfter | README « Architecture », `portail/gateway/` | Faible |
| 9 | **Hébergement et datacenter, architecture réseau** | Absent du dépôt (à vérifier dans votre dossier) | Cloud Odoo ou serveur local : choix et justification ; schéma réseau de l'atelier/cuisine | Grille des risques (piste B, cloud vs placard) | Moyen |
| 10 | **Plan de tests et critères Go/No-Go** | Seul point signalé « à faire » dans PASSATION (protocole de test) | Plan de tests (fonctionnels, bout en bout, acceptation) + critères Go/No-Go + PV d'acceptation | 49 tests automatiques (`portail/tests/`), scénario du README | Moyen |
| 11 | **RGPD détaillé** (responsable de traitement, sous-traitant, droits, fuite sous 72 h, accès par rôle, journal) | Absent du dépôt (à vérifier dans votre dossier) | Registre des traitements fictifs, rôles/accès (ce que chaque compte voit), durée de conservation | Comptes par rôle, journal des échanges, Shyfter (données de personnel) | **Moyen, sujet sensible** |
| 12 | Sécurité (mots de passe, accès, sauvegardes, ce qu'Odoo garantit ou non) | Absent du dépôt (à vérifier dans votre dossier) | Tableau « ce que garantit Odoo / ce qui reste à Traiteur Géraldine » | Comptes par rôle et droits (nouvelle connexion) | Faible |
| 13 | Matrice des risques 5×5 | **Fait** (grille des risques, piste B en premier) | Vérifier qu'elle est dans le dossier final | Document de la grille | — |
| 14 | **Gestion du changement** : ADKAR, formation par profil, **budget total**, comité, support | Partiel : déploiement par phases (document « Odoo seul ») ; pas de budget ni de plan de formation | Budget indicatif (formation, consultant, matériel, contingence), formations par rôle, communication | Document d'argumentation (phases), liste des 7 rôles | Moyen |
| 15 | Annexes : traces des réunions, répartition des tâches, backlog | À vérifier (PV, User_stories_1.docx) | Joindre PV, sprints, backlog | PV n°8 (hors dépôt) | Faible |
| 16 | Bibliographie | À vérifier | Cours + documentation Odoo 18 + dépôts OCA | — | Faible |

## Ce que vous avez en plus (à mettre en avant)

- Prototype codé, **49 tests**, branché sur un **vrai Odoo 18 + OCA** (révisions, circuit d'accord, règles CGV, recettes à formule).
- Parcours de bout en bout joué : modification 120 → 150, accords, arbitrage, version 2, facture, report, annulation.
- Réponse point par point aux retours du PV n°8 (tableau dans PASSATION §1).
- Mode démo (comptes en un clic) et choix des modules par la direction.

## Ordre conseillé (du plus rentable au moins rentable)

1. **RACI** et **ERD** : rapides, la matière est dans le code.
2. **Plan de tests + Go/No-Go** : vous avez déjà les tests automatiques ; il reste le protocole de jeu de rôle et un test avec une personne peu à l'aise avec le numérique.
3. **RGPD + sécurité** : une section attendue, d'autant que le client a du personnel flexible.
4. **Contraintes non fonctionnelles**.
5. **Gestion du changement avec budget** (valeurs indicatives, à dire clairement comme hypothèses).
6. **Hébergement / réseau**.
7. Relecture : sections 1, 2, 3, 15, 16 selon ce que contient déjà votre dossier.

## Honnêteté à garder à l'oral

- Shyfter et les SMS sont **simulés** (clés d'API du client nécessaires).
- Les règles autres que les baguettes (seuils ± 15 personnes et J-8) sont des **hypothèses à valider** avec le client.
- Les interrupteurs de modules masquent des écrans du portail : ils ne désinstallent rien dans Odoo.
- Un report s'applique sans circuit d'accord des départements (hypothèse à valider).
