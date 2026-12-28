# RGPD et sécurité (Traiteur Géraldine)

Section de dossier pour le portail métier branché sur Odoo. **Données fictives uniquement (C8)** : tout ce qui suit décrit une cible, à valider avec le client et un juriste ; ce n'est pas un avis juridique.

> **Comment lire ce document.** Les mentions **[code]** ont été vérifiées dans le prototype. Les mentions **[à confirmer]** sont des propositions ou des points qui dépendent du contrat Odoo, du choix d'hébergement ou d'un conseil juridique : à ne pas présenter comme acquis.

## 1. Pourquoi le RGPD s'applique

Traiteur Géraldine traite des données personnelles de personnes identifiables : clients (particuliers, contacts d'entreprises), **personnel flexible** (noms, disponibilités), utilisateurs internes, et des informations sur les invités (**allergies, régimes**). Le RGPD s'applique donc, même pour une PME.

## 2. Registre des traitements (proposé)

| Traitement | Données | Personnes | Finalité | Base légale proposée | Où c'est stocké | Accès (rôle) | Durée proposée |
|---|---|---|---|---|---|---|---|
| Gestion des devis et commandes | Nom, e-mail, téléphone, adresse de l'événement, identifiant Peppol | Clients, contacts d'entreprise | Établir et exécuter le contrat | Exécution du contrat | Odoo + portail (`Client`, `Commande`) | Commercial, facturation, direction | Durée du contrat, puis voir facturation |
| Facturation | Coordonnées de facturation, montants | Clients | Facturer, obligations comptables | Obligation légale | Odoo (Facturation) | Facturation, direction | Durée légale comptable **[à confirmer]** (ordre de 7 à 10 ans selon les pièces) |
| Préparation des événements | Nombre de convives, végétariens, **allergies** | Invités (indirectement) | Sécurité alimentaire, production | Contrat ; voir point 3 | Portail (`Commande`) | Cuisine, magasin, événementiel, extras (en synthèse) | Quelques mois après l'événement **[à confirmer]** |
| Planification du personnel | Nom, poste, disponibilité, réponse à une mission | Flexis, extras | Organiser l'équipe | Contrat de travail ou de prestation | **Shyfter** (source) + portail (`Mission`, nom fictif en démo) | RH, direction | Selon les règles de Shyfter et du droit social **[à confirmer]** |
| Comptes utilisateurs | Identifiant, e-mail, rôle | Salariés | Contrôler l'accès | Intérêt légitime (sécurité) | Django (`auth_user`), Odoo | Direction (administration) | Jusqu'au départ de la personne, puis désactivation |
| Journal des échanges | Action, système, détail, date | Indirectement les personnes citées | Traçabilité et diagnostic | Intérêt légitime | Portail (`JournalIntegration`) | Rôles internes | Quelques mois **[à confirmer]** |

## 3. Un point sensible : les allergies

Une allergie ou un régime (sans gluten, végétarien) peut révéler un **état de santé** ou des convictions religieuses : cela relève potentiellement de « catégories particulières » de données (art. 9). Recommandations :

- **Minimiser** : le portail stocke une mention générale (ex. « 2 sans gluten, tables 3 et 6 »), pas de nom d'invité ni de diagnostic. **[code]** le champ est un texte libre court, sans lien vers une personne.
- **Cloisonner** : les extras voient uniquement le nombre de végétariens et la mention d'allergies, pas l'identité du client ni ses coordonnées. **[code]** la fiche mission publique n'affiche ni e-mail ni téléphone.
- **Qualifier la base légale** avec un juriste (consentement explicite ou nécessité liée à la sécurité alimentaire) **[à confirmer]**.

## 4. Rôles RGPD

| Acteur | Rôle | À prévoir |
|---|---|---|
| Traiteur Géraldine | **Responsable de traitement** : décide quelles données, pourquoi, combien de temps | Tenir le registre (section 2), informer les personnes, répondre aux demandes |
| Odoo (hébergement de l'ERP) | **Sous-traitant** | Accord de sous-traitance (DPA) à signer ; lieu d'hébergement (UE) à vérifier **[à confirmer dans le contrat]** |
| Shyfter | **Sous-traitant** | DPA existant à vérifier **[à confirmer]** |
| Hébergeur du portail | **Sous-traitant** | Choisir un hébergeur dans l'UE, DPA à signer **[à confirmer]** |
| Fournisseur de messagerie (SMS, WhatsApp) | **Sous-traitant** | À qualifier au moment du choix **[à confirmer]** ; aujourd'hui simulé |
| Réseau Peppol | Destinataire de factures | Données limitées à la facture électronique |

## 5. Droits des personnes et procédure

Droits : accès, rectification, effacement, limitation, opposition, portabilité. **Délai de réponse : un mois** (prolongeable en cas de complexité).

| Demande | Qui traite | Comment | Limite |
|---|---|---|---|
| Accès aux données | Direction (désigne un référent) | Export depuis Odoo et le portail | **Pas d'export automatique dans le prototype** |
| Rectification | Commercial | Modifier la fiche client | Possible via les écrans, sans traçabilité nominative fine |
| Effacement | Direction | Suppression ou anonymisation après la durée légale | **Pas de fonction d'anonymisation** ; les factures se conservent (obligation légale) |
| Opposition / limitation | Direction | Décision au cas par cas | À documenter |

## 6. Violation de données

1. Détecter l'incident (compte compromis, lien divulgué, perte d'un appareil).
2. Contenir : désactiver le compte, changer les mots de passe.
3. Contacter les sous-traitants concernés (Odoo, Shyfter, hébergeur).
4. **Notifier l'Autorité de protection des données (APD, Belgique) dans les 72 heures** si le risque pour les personnes n'est pas improbable ; prévenir les personnes si le risque est élevé.
5. Consigner l'incident dans un registre.

## 7. Sécurité : ce que fait le prototype et ce qui reste à faire

| Mesure | État | Détail |
|---|---|---|
| Mots de passe hachés | ✅ **[code]** | Hachage PBKDF2-SHA256 (réglage par défaut de Django), validateurs de mots de passe actifs (longueur minimale, mots courants, numérique) |
| Un compte et un groupe par rôle | ✅ **[code]** | Un compte cuisine ne peut pas ouvrir l'écran de la direction ; vérifié par des tests automatiques |
| Séparation des rôles | ✅ **[code]** | Chaque écran est réservé à son rôle |
| Liens client et extra impossibles à deviner | ✅ **[code]** | Jeton aléatoire (UUID) propre à chaque commande et à chaque mission |
| Protection contre les requêtes forgées (CSRF) | ✅ **[code]** | Actives sur tous les formulaires |
| Secrets hors du code en ligne | ✅ **[code]** | Clé secrète et mots de passe lus dans l'environnement ; sans mot de passe fourni, aucun mot de passe utilisable n'est créé (le mode démo, lui, ouvre les comptes fictifs en un clic, voir plus bas) |
| Minimisation des données montrées aux externes | ✅ **[code]** | Fiche mission sans coordonnées du client |
| Chiffrement du trafic (HTTPS) | ⚠️ à finaliser | Fourni par l'hébergeur ; **les réglages de cookies sécurisés et de redirection HTTPS ne sont pas encore activés dans le code** |
| Expiration des liens | ✅ **[code]** | Un lien de devis ou de mission expire 30 jours après l'événement (`LIEN_VALIDITE_JOURS`) |
| Journal d'audit par utilisateur | ⚠️ partiel | Le journal des échanges trace les appels aux systèmes ; l'auteur d'une action est noté en texte (rôle), pas un journal d'accès complet. À compléter avec l'historique d'Odoo |
| Authentification à deux facteurs | ❌ | Non prévue dans le prototype ; à activer au moins pour la direction et les administrateurs |
| Purge et anonymisation | ❌ **[code]** | Aucune suppression automatique après la durée de conservation |
| Sauvegardes, chiffrement au repos, certifications de l'hébergeur | **[à confirmer]** | Dépendent de l'offre Odoo et de l'hébergeur retenus ; à lire dans leurs conditions, ne pas affirmer sans les avoir vérifiées |
| Mode démo | ⚠️ à couper | Il donne accès en un clic aux comptes fictifs : à désactiver (`PORTAIL_DEMO=0`) dès que de vraies données existent |

## 8. Ce qu'Odoo ou l'hébergeur ne couvre pas

Même avec un prestataire sérieux, la responsabilité de Traiteur Géraldine reste engagée pour :

- le partage d'un mot de passe ou d'un lien ;
- les **droits mal configurés** (un rôle qui voit plus que nécessaire) ;
- les suppressions volontaires ou accidentelles par un utilisateur ;
- la sécurité des appareils (téléphones des extras, postes de bureau) ;
- les documents imprimés laissés sur place.

## 9. Bonnes pratiques à diffuser aux équipes

Se déconnecter en fin de session · un mot de passe par personne, jamais partagé · ne pas transférer un lien de mission · désactiver le compte des personnes qui partent · ne pas copier de données clients sur des appareils personnels ou dans des outils non autorisés · garder les appareils à jour.

## 10. Actions avant toute mise en production

1. Choisir l'hébergement (UE) et signer les accords de sous-traitance.
2. Faire valider le registre (section 2), les durées et la base légale des allergies.
3. Activer HTTPS strict (cookies sécurisés, redirection) et couper le mode démo.
4. Ajouter un export des données d'une personne.
5. Activer l'authentification à deux facteurs pour la direction.
6. Désigner un référent RGPD chez le client et former les utilisateurs clés.
