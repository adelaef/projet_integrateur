# Passation · reprendre le projet plus tard

Document à donner tel quel au début d'une nouvelle session (humaine ou Claude) :
« Lis PASSATION.md et README.md, puis on continue. »

État au 05/12/2026, avant la séance du **lundi 07/12**.

## 1. Le contexte en 30 secondes

- **Cours :** projet intégrateur, Master Business Analyst ICHEC-ECAM, groupe 3 (6 personnes, Agile).
- **Client :** Traiteur Géraldine (traiteur belge : mariages, entreprises, collectivités).
- **Problème :** 8 outils sans lien entre eux (Dolicloud, Shyfter, WeWed, Drive, Sheets, WhatsApp, e-mail, Agenda). Une modification tardive (ex. 120 → 150 convives) doit être retapée partout et personne ne sait qui a validé quoi.
- **Solution retenue, piste B :**
  - **Odoo**, abonnement Custom : ventes, facturation Peppol, achats, stock, production.
  - **Modules OCA** pour combler les manques : versions, contrôle CGV, circuit d'accord, recettes à formule.
  - On **garde Shyfter** pour la RH et les flexis.
  - Un **portail métier léger** donne à chaque rôle ses actions.
- **Exigence du cours :** un « prototype fonctionnel développé avec du code », avec maquettes, architecture, règles, modèle de données, limites, tests et cycle de vie.
- **Notation :** dossier 40 %, oral 40 %, individuel et collectif 20 %.

### Contraintes à ne jamais oublier

- **C8, confidentialité :** aucune donnée réelle du client (noms, coordonnées, commandes, personnel, chiffres) dans un outil d'IA public ou un service non autorisé. Le prototype et les démos utilisent **uniquement des données fictives**.
- **Ne pas surdimensionner :** une solution ambitieuse mais incohérente n'est pas mieux notée.

### Retours des professeurs (PV n°8 du 04/12), auxquels le prototype répond

| Retour | Réponse dans le prototype |
|--------|---------------------------|
| Le hub avec ses tuiles de modules est trop lourd | Remplacé par un accueil par rôle, avec 2 à 4 actions rapides |
| Montrer les flux de bout en bout | Scénario 120 → 150, du commercial jusqu'au téléphone de l'externe |
| Actions en moins de 3 clics | Accueil → action → bouton |
| La configuration est pour l'admin, à la fin | Page `/admin` séparée, invisible dans les écrans métier |
| Ne pas mélanger les rôles | Chaque écran est réservé à son rôle (un test le vérifie) |
| Les autres groupes ont des applis qui marchent, avec règles et tableau de bord | Règles réelles, accords, tableau de bord de la direction, 31 tests |
| Odoo est « très imparfait » pour ce client : montrer ce qu'il apporte | Correspondance Odoo / OCA dans le README, connecteur prêt |
| Les risques ne se limitent pas aux coûts | **Encore à faire** : grille des risques (voir §5) |
| Tester par jeu de rôle et avec une personne peu à l'aise avec le numérique | **Encore à faire** : protocole de test (voir §5) |

## 2. Ce qui est fait (sprint 1)

Un portail **Django 5.1 + HTMX + Tailwind**. Le code est dans ce dossier, avec un premier commit sur la branche `main`.

| Cas d'utilisation | Statut | Où le voir |
|-------------------|--------|------------|
| UC1, enregistrer une demande | ✅ | Commercial → Nouvelle demande |
| UC2, envoyer le devis (relance après 24 h) | ✅ | Commercial → Devis à envoyer |
| UC3, convertir en commande (le client accepte **par lien** ou le commercial confirme) | ✅ | `/c/<jeton>/` |
| UC4, transmettre le besoin en personnel à Shyfter | ✅ simulé | Journal des échanges |
| UC5, fiche de production et achats | ✅ | Cuisine → Ma production / Mes achats |
| UC6, modification tardive (une saisie, recalcul en direct, contrôle CGV) | ✅ | Commercial → Modifier |
| UC7, circuit d'accord par département, puis arbitrage de la direction | ✅ | Accords à donner / Refus à arbitrer |
| UC8, diffuser la fiche mission par lien (SMS / WhatsApp) | ✅ simulé | RH → Besoins en personnel |
| UC9, l'externe confirme sa présence (2 boutons, sans compte) | ✅ | `/m/<jeton>/` sur téléphone |
| UC10, facturation Peppol | ✅ simulé | Facturation |
| UC11, reporting de la direction | ✅ simple | Direction → Activité |
| UC12, la collectivité encode ses effectifs | ❌ sprint 2 | — |

- **Captures :** `docs/captures/01…23` (bureau et mobile).
- **Ajouté le 05/12 :** COM-02, retrouver un dossier (Commandes → recherche et filtres) ; COM-05, annuler ou reporter (fiche commande → « Annuler ou reporter »).
- **Tests :** `python manage.py test portail`, 31 tests qui passent.

## 3. Où est quoi dans le code

```
config/settings.py          réglages (variables d'environnement, ERP_GATEWAY=mock|odoo)
portail/models.py           modèle de données (Commande, Version, Modification, Accord, Mission, Journal, Parametres)
portail/rules.py            règles métier pures : besoins (baguettes…), comparaison, contrôle CGV
portail/services.py         un service par cas d'utilisation (UC1 à UC10)
portail/gateway/            connecteurs : mock.py (simulé), odoo.py (JSON-RPC Odoo 18, pas encore testé)
portail/roles.py            les 9 rôles et leurs actions rapides
portail/views.py            vues minces (une par écran)
portail/templates/portail/  écrans (base, accueil, fiches, liens publics client et externe)
portail/management/commands/seed_demo.py   données fictives du scénario
portail/tests/              tests des règles et des flux
docker-compose.odoo.yml     Odoo 18 Community local (sprint 2)
render.yaml                 mise en ligne gratuite de la démo
```

## 4. Décisions prises (pour ne pas les rediscuter)

1. **Piste B**, et non C+D.
   - **Odoo**, plan Custom, nécessaire pour les modules OCA et l'API externe.
   - **OCA** pour les manques.
   - **Shyfter** est gardé. Un employé enregistré dans Odoo compte comme utilisateur payant (« light user »). Garder les flexis dans Shyfter évite ce coût.
2. **Django plutôt que Next.js :** même langage (Python) que les modules Odoo, page d'admin offerte, un seul serveur.
3. **Pas besoin de compte Odoo** pour le prototype : le connecteur est simulé. Odoo 18 Community se lance gratuitement dans Docker.
4. **Externes et clients sans compte :** ils reçoivent un lien avec un jeton unique.
5. **Seule règle réelle, les baguettes** (fiche de production) : baguette coupée en 6, 4 morceaux par convive, 4 sortes. 30 couverts = 20 baguettes. Toutes les autres règles sont des **hypothèses** affichées comme telles, et se règlent dans l'admin.

### Estimations de coût (à confirmer, déjà présentées dans le chat)

- **Odoo Custom en Belgique :** environ 35,90 € puis 44,90 € par utilisateur et par mois.
- **Hébergement Odoo.sh :** environ 58 $ par mois et par worker.
- **Shyfter :** environ 39 à 70 € par mois et par établissement.
- **Mise en place :** 15 à 30 k€, plus le développement du portail : 10 à 18 k€ (15 à 25 jours).
- **Ordre de grandeur mensuel :** environ 425 à 520 €, plus le support. Sur 3 ans, tout compris, environ 1 300 à 2 200 € par mois.

## 5. Prochaines étapes (par priorité)

### Avant lundi 07/12

- [x] **Pousser le code sur GitHub** (fait le 05/12, https://github.com/adelaef/projet_integrateur).
  1. Sur https://claude.ai/connect-github, installer l'application GitHub de Claude sur `adelaef/projet_integrateur`.
  2. Dans une nouvelle session, demander « attache adelaef/projet_integrateur et pousse ».
  3. Ou le faire soi-même depuis le zip : `git remote add origin https://github.com/adelaef/projet_integrateur.git && git push -u origin main`.
- [ ] Répéter la démo une fois : `seed_demo --reset`, puis jouer le tableau du README (10 minutes).
- [ ] Mettre la démo en ligne sur Render (fichier `render.yaml`), pour la montrer sans ordinateur.

### Sprint 2

- [ ] **Grille des risques**, pas seulement les coûts :
  - Cloud ou serveur dans un placard.
  - Le développeur qui part.
  - Le coût récurrent.
  - La dépendance aux modules OCA en version bêta.
  - L'adoption par le personnel.
  - Le RGPD.
  - La panne d'Internet le jour d'un événement.
- [ ] **Protocole de test :** jeu de rôle avec les 6 membres, et un test avec une personne peu à l'aise avec le numérique (fiche mission sur téléphone).
- [x] **Brancher un vrai Odoo 18 avec les modules OCA** (fait le 06/12) : `scripts/odoo_local.ps1` installe tout (Docker, sources OCA, base `traiteur`, `manage.py setup_odoo`, `seed_demo --reset`). Portail lancé avec `ERP_GATEWAY=odoo` ; scénario complet vérifié (devis, confirmation, révision `-01`, accords par département via `base_tier_validation`, arbitrage direction, fabrication des baguettes recalculée, facture, report `-02`, annulation avec fabrications annulées). Les tests (31) restent sur la passerelle simulée. Limite : les appels Odoo se font dans la transaction Django, donc un échec en cours peut laisser Odoo partiellement modifié.
- [ ] UC12 : la collectivité encode ses effectifs par lien, et la cuisine est recalculée.
- [ ] Choix des sortes de sandwichs par formule. Aujourd'hui, les 4 garnitures sont fixes.
- [ ] Vraie connexion par compte : Django auth avec un groupe par rôle, à la place du menu des rôles.

### Questions à poser au client ou aux professeurs

- Délais CGV réels pour une hausse ou une baisse ? Minimum facturable ?
- Ratios réels de serveurs et de maîtres d'hôtel par convive, et de vaisselle ?
- Qui valide vraiment quoi ? Qui arbitre en l'absence de la direction ?
- Comment le « oui » du client arrive aujourd'hui : e-mail, téléphone, signature ?

## 6. Pièges techniques

- **CSS :** le fichier compilé `portail/static/portail/app.css` est dans le dépôt. Ne le recompiler (`npm install && npm run css`) que si on change les classes dans les écrans.
- **Polices :** elles sont dans le dépôt (`static/portail/fonts`), aucun appel à Google : la démo marche sans Internet.
- **Données de démo :** les dates sont calculées à partir d'aujourd'hui (mariage à J-9). Relancer `seed_demo --reset` le jour de la démo.
- **Production :** `DJANGO_DEBUG=0` active WhiteNoise, ce qui demande `collectstatic` (déjà prévu dans `render.yaml`).
- **Odoo :** les méthodes qui commencent par `_` sont fermées à l'API. La facture passe donc par l'assistant `sale.advance.payment.inv`.
- **Identifiants admin de démo :** `admin` / `admin-demo`. À changer si la démo est en ligne.

## 7. Autres livrables (hors de ce dépôt)

- **Ancienne maquette** (la page avec les tuiles, critiquée au PV n°8, remplacée par ce prototype) : artifact « Maquette – Traiteur Géraldine », https://claude.ai/artifact/XFbkUKWhcBYjAEEnAkYyge
- **Brouillon de document :** https://claude.ai/artifact/3L4GcqanyVtd7Nn9DRGPai (seule la partie « En bref » est remplie).
- **Documents du cours,** à joindre de nouveau dans une nouvelle session si besoin : note de cadrage (PDF), User_stories_1.docx, PV8_seance_04-12.docx, A_preparer_lundi_07-12_v3.docx.
