# Installe l'Odoo 18 local de la démo avec les modules OCA (données fictives uniquement, C8).
# Prérequis : Docker Desktop lancé, venv du portail installé. À lancer depuis la racine du dépôt :
#   powershell -ExecutionPolicy Bypass -File scripts\odoo_local.ps1
$ErrorActionPreference = "Stop"

# 1. Sources OCA (branche 18.0), copiées dans oca-addons (monté dans le conteneur)
$depots = "sale-workflow", "server-ux", "server-tools", "manufacture"
New-Item -ItemType Directory -Force oca-src, oca-addons | Out-Null
foreach ($d in $depots) {
    if (-not (Test-Path "oca-src\$d")) {
        git clone --depth 1 -b 18.0 "https://github.com/OCA/$d.git" "oca-src\$d"
    }
}
$modules = "sale-workflow\sale_order_revision", "server-ux\base_revision", "sale-workflow\sale_exception",
           "server-tools\base_exception", "server-ux\base_tier_validation", "sale-workflow\sale_tier_validation",
           "manufacture\mrp_bom_line_formula_quantity"
foreach ($m in $modules) { Copy-Item -Recurse -Force "oca-src\$m" oca-addons\ }

# 2. Odoo + PostgreSQL
docker compose -f docker-compose.odoo.yml up -d
Start-Sleep -Seconds 10

# 3. Base « traiteur » : apps Odoo officielles + modules OCA, sans données de démo Odoo
docker compose -f docker-compose.odoo.yml exec -T odoo odoo -c /etc/odoo/odoo.conf -d traiteur `
    --db_host db --db_user odoo --db_password odoo --without-demo=all --load-language fr_BE --stop-after-init `
    -i contacts,sale_management,account,l10n_be,account_peppol,mrp,purchase,stock,sale_order_revision,sale_exception,sale_tier_validation,mrp_bom_line_formula_quantity
docker compose -f docker-compose.odoo.yml restart odoo
Start-Sleep -Seconds 10

# 4. Paramétrage métier (utilisateurs, circuit d'accord, règles CGV, recettes) puis scénario de démo
$env:ERP_GATEWAY = "odoo"
.venv\Scripts\python manage.py setup_odoo
.venv\Scripts\python manage.py seed_demo --reset
Write-Host "Prêt. Portail branché sur Odoo : `$env:ERP_GATEWAY='odoo'; .venv\Scripts\python manage.py runserver"
Write-Host "Odoo : http://localhost:8069 (admin / admin ; cuisine, magasin, rh, evenementiel, direction : mot de passe demo-<login>)"
