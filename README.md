# Portail métier · Traiteur Géraldine (prototype)

Projet intégrateur · Master Business Analyst ICHEC-ECAM · Groupe 3.
Piste B : **Odoo** porte les ventes, la facturation Peppol, les achats et le stock ;
des **modules OCA** comblent les manques ; **Shyfter** reste l'outil RH.
Ce portail léger donne à chaque rôle **ses** actions en moins de 3 clics et fait circuler
une modification de commande de bout en bout.

> **Reprendre le projet :** lire d'abord [PASSATION.md](PASSATION.md) (état, décisions, prochaines étapes).

> Toutes les données sont **fictives** (contrainte C8 du cadrage). Aucune donnée réelle
> du client ne doit être saisie dans ce prototype ni dans un outil d'IA public.

## Lancer en local (5 minutes)

Mode démo (`PORTAIL_DEMO=1`, actif en local) : l'écran de connexion propose une tuile par compte (un clic) et l'en-tête permet de changer de compte en plein scénario. Connexion normale : un compte par rôle (`commercial`, `cuisine`, `magasin`, `rh`, `evenementiel`, `facturation`, `direction`), mot de passe `demo-<identifiant>` en local ; `admin` / `admin-demo` agit comme la direction. La direction règle les modules sur l'écran « Architecture et modules » (pied de page).

```bash
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo          # scénario : mariage fictif de 120 convives à J-9
python manage.py runserver
```

Ouvrir http://localhost:8000, choisir un rôle.
Configuration (règles, formules) : http://localhost:8000/admin (identifiant `admin`, mot de passe `admin-demo`).
Avant chaque démo : `python manage.py seed_demo --reset`.

Tests : `python manage.py test portail` (49 tests : règles, flux complets, séparation des rôles, recherche, annulation et report).

## Le scénario de démonstration (flux 4 du dossier)

| # | Rôle | Action | Écran |
|---|------|--------|-------|
| 1 | Commercial | Le mariage passe de 120 à 150 convives : **une seule saisie**, recalcul en direct, contrôle CGV | `docs/captures/05` |
| 2 | Cuisine, Magasin, RH, Événementiel | Chacun voit **seulement ce qui change pour lui** et accepte ou refuse (refus motivé) | `08` |
| 3 | Direction | Arbitre le refus de la RH | `10` |
| 4 | Commercial | Confirme la **version 2** : production, matériel, salle et personnel recalculés, Odoo révisé, Shyfter mis à jour, client prévenu | `12`, `13` |
| 5 | RH | Complète l'équipe, envoie les liens de mission (SMS / WhatsApp) | `17`, `18` |
| 6 | Externe | Ouvre le lien sur son téléphone, sans compte : « Je confirme » / « Je ne peux pas » | `21`, `22` |

Autres flux couverts : demande → devis → acceptation du client **par lien** (UC1-3),
recherche d'un dossier par référence, client, statut ou période (COM-02), annulation ou report motivé
avec l'ancienne date gardée dans l'historique (COM-05),
production et achats de la semaine (UC5), matériel à préparer, facturation Peppol (UC10),
activité de la direction (UC11).

## Architecture

```
 Navigateur (bureau / téléphone)
        │  HTML + HTMX (pas d'application à installer)
        ▼
 Portail Django ── règles métier (portail/rules.py) ── base PostgreSQL (accords, missions, historique)
        │
        ▼  portail/gateway/  (un seul point de sortie, tracé dans le journal)
 ┌──────────────┬───────────────┬──────────────────┬─────────────┐
 Odoo 18         Shyfter API     SMS / WhatsApp     Peppol
 ventes, MRP,    disponibilités, lien de mission    (via Odoo
 achats, stock,  horaires, flexis signé, sans compte  account_peppol)
 facturation
```

- `ERP_GATEWAY=mock` (défaut) : tous les appels sont **simulés** et visibles dans « Journal des échanges ».
- `ERP_GATEWAY=odoo` : `portail/gateway/odoo.py` parle à un Odoo 18 en JSON-RPC
  (`ODOO_URL`, `ODOO_DB`, `ODOO_USER`, `ODOO_API_KEY`). Mode « vrai Odoo » (Odoo 18 Community +
  modules OCA, Docker Desktop requis) : `powershell -ExecutionPolicy Bypass -File scripts\odoo_local.ps1`
  installe tout (sources OCA, base `traiteur`, `setup_odoo`, `seed_demo`), puis
  `$env:ERP_GATEWAY='odoo'; .venv\Scripts\python manage.py runserver`. Chaque fiche commande a un lien
  « voir dans Odoo ». Comptes Odoo de démo : `admin`/`admin`, et `cuisine`, `magasin`, `rh`,
  `evenementiel`, `direction` (mot de passe `demo-<login>`). Les tests restent sur la passerelle simulée.
- Les externes et les clients reçoivent un **lien avec un jeton unique** (UUID) : pas de compte, pas de mot de passe.

### Correspondance avec Odoo et l'OCA (cible)

| Besoin | Dans le prototype | Dans la cible |
|--------|-------------------|---------------|
| Devis, commande | `Commande` | `sale_management` (Odoo) |
| Versions et historique | `CommandeVersion` | OCA `sale_order_revision` |
| Contrôle CGV | `rules.controler_modification` | OCA `sale_exception` |
| Circuit d'accord | `Accord`, `Modification` | OCA `base_tier_validation` + `sale_tier_validation` |
| Recettes → quantités | `rules.calculer_besoins` | `mrp` + OCA `mrp_bom_line_formula_quantity` |
| Achats | écran « Mes achats » | `purchase` + `stock` |
| Personnel | `transmettre_besoin_personnel` | **Shyfter** (on garde : évite le coût des utilisateurs Odoo pour les flexis) |
| Fiche mission par lien | `Mission` + `/m/<jeton>/` | portail (ou OCA `fieldservice_appointment_confirmation`) |
| Facture Peppol | `facturer` | `account_peppol` + `l10n_be` |
| Tableau de bord | écran « Activité » | `spreadsheet_dashboard` / OCA `mis_builder` |

## Règles métier

| Règle | Source | Valeur |
|-------|--------|--------|
| Baguettes | **terrain** (fiche de production) | baguette coupée en 6, 4 morceaux par convive (1 par sorte, 4 sortes). 30 couverts = 20 baguettes |
| Serveurs | hypothèse | 1 pour 15 convives |
| Maîtres d'hôtel | hypothèse | 1 pour 100 |
| Chauffeurs | hypothèse | 2 par événement |
| Supplément hors CGV | hypothèse CGV | 15 % sur les couverts ajoutés |
| Vaisselle | hypothèse | 3 assiettes, 2 verres par convive, +10 % de casse |
| Modification sans accord | hypothèse CGV | ± 15 personnes, jusqu'à J-8 |
| Accord des 4 départements | hypothèse CGV | au-delà de ± 15 personnes ou après J-8 |
| Arbitrage direction | hypothèse CGV | seulement après le refus d'un département |
| Baisse tardive (après J-8) | hypothèse CGV | l'ancien nombre reste facturable |

Toutes les hypothèses sont modifiables dans l'admin (« Paramètres des règles ») et **doivent être validées avec Traiteur Géraldine**.

## Limites connues (à dire à l'oral)

- La « vue de poche » (module optionnel) donne au terrain un écran à gros boutons sur les mêmes données. Parcours de démonstration : `docs/PARCOURS_DEMO.md`.
- Les comptes de démo sont fictifs (un par rôle, mot de passe `demo-<identifiant>` en local). Le menu « Qui êtes-vous ? » n'existe plus que si `PORTAIL_ROLE_LIBRE=1`.
- Activer ou désactiver un module (Facturation, Achats, Inventaire, Fabrication, Shyfter) masque l'écran du portail ; cela ne désinstalle rien dans Odoo.
- Les connecteurs Shyfter et SMS sont simulés : il faut les clés d'API du client.
- La tolérance de ± 15 personnes se compte depuis le dernier nombre validé par les équipes (sinon depuis la confirmation) : elle ne se cumule pas.
- Les liens client et extra expirent 30 jours après l’événement.
- Les règles autres que les baguettes sont des hypothèses.
- Un report s'applique directement (sans circuit d'accord des départements) : hypothèse à valider.
- Pas de gestion des paiements ni des acomptes (Odoo s'en charge : `prepayment_percent`).
- Hébergement de démo gratuit (Render) : la base est remise à zéro au redéploiement.

## Déployer la démo en ligne

Render : *New → Blueprint →* ce dépôt (fichier `render.yaml`). Le site est en ligne en ~5 minutes
avec le scénario chargé.

## Développement du style

Le CSS est déjà compilé (`portail/static/portail/app.css`). Pour le modifier :
`npm install` puis `npm run css:watch`.
