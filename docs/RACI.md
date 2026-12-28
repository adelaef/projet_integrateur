# Matrice RACI : qui fait quoi dans le portail

Tirée des droits réels du prototype ([`portail/roles.py`](../portail/roles.py) et les écrans réservés à chaque rôle). Données fictives (C8).

**R** = Responsible (fait) · **A** = Accountable (répond du résultat, une seule personne par ligne) · **C** = Consulted (donne son avis avant) · **I** = Informed (prévenu après) · **—** = pas concerné.

> **À valider avec Traiteur Géraldine.** Cette répartition est celle du prototype, bâtie sur les retours du PV n°8 (« ne pas mélanger les rôles »). Les rôles réels (qui est « direction », qui fait « facturation ») restent à confirmer avec le client. Les lignes marquées d'une étoile (*) reposent sur des hypothèses.

## Matrice

| # | Processus | Commercial | Cuisine | Magasin | RH | Événe-mentiel | Factura-tion | Direction | Client | Extra |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Saisir une demande client | **A/R** | — | — | — | — | — | I | C | — |
| 2 | Établir et envoyer le devis | **A/R** | — | — | — | — | — | I | I | — |
| 3 | Accepter le devis (lien du client) | A | I | I | I | I | I | I | **R** | — |
| 4 | Confirmer la commande | **A/R** | I | I | I | I | I | I | C | — |
| 5 | Demander une modification (ex. 120 → 150) | **A/R** | C | C | C | C | — | I | C | — |
| 6 | Donner l'accord de son département (cuisine, magasin, RH, événementiel) * | I | **A/R** | **A/R** | **A/R** | **A/R** | — | I | — | — |
| 7 | Arbitrer le refus d'un département * | I | C | C | C | C | — | **A/R** | — | — |
| 8 | Appliquer la nouvelle version (confirmer v2) | **A/R** | I | I | I | I | I | I | I | I |
| 9 | Calculer et lancer la production (baguettes) | I | **A/R** | — | — | — | — | I | — | — |
| 10 | Passer les achats de la cuisine | — | **A/R** | I | — | — | — | I | — | — |
| 11 | Préparer le matériel et la salle | — | — | **A/R** | — | C | — | I | — | — |
| 12 | Besoin en personnel et affectation (via Shyfter) | I | — | — | **A/R** | C | — | I | — | C |
| 13 | Confirmer ou décliner sa mission (lien de l'extra) | — | — | — | A | — | — | — | — | **R** |
| 14 | Suivre les événements de la semaine | C | — | — | — | **A/R** | — | I | — | — |
| 15 | Annuler ou reporter une commande * | **A/R** | I | I | I | I | I | I | C | I |
| 16 | Facturer et envoyer la facture (Peppol ou e-mail) | I | — | — | — | — | **A/R** | I | I | — |
| 17 | Suivre l'activité (tableau de bord) | C | I | I | I | I | I | **A/R** | — | — |
| 18 | Régler les règles métier et les seuils | C | C | C | C | C | — | **A/R** | — | — |
| 19 | Choisir les modules actifs (écran « Architecture et modules ») | I | I | I | I | I | I | **A/R** | — | — |
| 20 | Gérer les comptes et les accès | — | — | — | — | — | — | **A/R** | — | — |

## Comment lire la matrice (pour l'oral)

- **Un seul A par ligne**, sauf la ligne 6 : chaque département répond **de son propre accord** (quatre accords indépendants, chacun du ressort d'un département).
- **Chaque écran appartient à un rôle** : un compte cuisine ne peut pas ouvrir l'écran de la direction. Cette séparation est vérifiée par des tests automatiques.
- **Le commercial saisit une fois** (lignes 1, 2, 4, 5, 8) ; les départements ne ressaisissent rien, ils décident (ligne 6) et reçoivent le résultat.
- **La direction n'intervient que sur exception** (ligne 7) : le refus d'un département. Sinon elle est informée.
- **Le client et l'extra n'ont pas de compte** : ils agissent par un lien unique (lignes 3, 5 pour le client, 13 pour l'extra).

## Points à confirmer avec le client

- **Annuler ou reporter (ligne 15) :** dans le prototype, le commercial l'applique directement, sans accord des départements. C'est une hypothèse. La direction pourrait devoir arbitrer.
- **Seuils des règles CGV (ligne 6) :** ± 15 personnes et J-8 sont des hypothèses du prototype. Dans ces limites, aucun accord n'est demandé : la ligne 6 ne s'applique pas.
- **Facturation (ligne 16) :** qui, chez Traiteur Géraldine, tient ce rôle (comptabilité interne, direction, commercial) n'est pas établi.
- **Personnel (ligne 12) :** les disponibilités restent dans Shyfter ; le prototype simule cet échange.
