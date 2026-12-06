#!/usr/bin/env python3
"""Start an isolated, loopback-only Odoo Community synthetic warehouse."""
import json
import os
from pathlib import Path
import secrets
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / ".local/wms"
COMPOSE = ["docker", "compose", "-f", str(ROOT / "infra/wms/compose.yaml")]


def run(*args, **kwargs):
    return subprocess.run([*COMPOSE, *args], check=True, cwd=ROOT, **kwargs)


if __name__ == "__main__":
    PRIVATE.mkdir(parents=True, exist_ok=True)
    PRIVATE.chmod(0o700)
    credentials_path = PRIVATE / "credentials.json"
    if not credentials_path.exists():
        credentials_path.write_text(json.dumps({"login": "docksuno-sync", "password": secrets.token_urlsafe(32), "admin_password": secrets.token_urlsafe(32)}))
        credentials_path.chmod(0o600)
    creds = json.loads(credentials_path.read_text())
    sync_credentials = PRIVATE / "sync_credentials.json"
    sync_credentials.write_text(json.dumps({key: creds[key] for key in ("login", "password")}))
    sync_credentials.chmod(0o600)
    db_pass = PRIVATE / "db_password"
    if not db_pass.exists():
        db_pass.write_text(secrets.token_urlsafe(32))
        db_pass.chmod(0o644)  # Container-readable; enclosing host directory is0700.
    config = PRIVATE / "odoo.conf"
    config.write_text("[options]\naddons_path = /mnt/extra-addons\ndata_dir = /var/lib/odoo\nlist_db = False\nadmin_passwd = " + creds["admin_password"] + "\n")
    config.chmod(0o644)
    run("up", "-d", "db")
    if not (PRIVATE / "initialized").exists():
        with (PRIVATE / "initialize.log").open("w") as log:
            run("run", "--rm", "odoo", "odoo", "-d", "docksuno_wms", "-i", "stock,docksuno_bridge", "--without-demo=all", "--stop-after-init", stdout=log, stderr=subprocess.STDOUT)
        bootstrap = '''import json
c = json.loads(input())
env.ref('base.user_admin').write({'password': c['admin_password']})
group = env.ref('stock.group_stock_manager')
user = env['res.users'].search([('login', '=', c['login'])], limit=1)
if not user:
    user = env['res.users'].with_context(no_reset_password=True).create({'name': 'DockSuno synthetic WMS sync', 'login': c['login'], 'password': c['password'], 'groups_id': [(6, 0, [env.ref('base.group_user').id, group.id])]})
warehouse = env['stock.warehouse'].search([], limit=1)
env.company.write({'name': 'DockSuno Synthetic Warehouse — no customer data'})
if not env['stock.location'].search([('name', '=', 'DockSuno Quarantine')]):
    env['stock.location'].create({'name': 'DockSuno Quarantine', 'usage': 'internal', 'location_id': warehouse.view_location_id.id, 'company_id': env.company.id})
for sku, name in [('TEA-100', 'Assam Tea — one carton'), ('BIS-040', 'Butter Biscuits — one carton'), ('RICE-020', 'Sona Rice — one carton')]:
    if not env['product.product'].search([('default_code', '=', sku)]):
        env['product.product'].create({'name': name, 'default_code': sku, 'type': 'consu', 'is_storable': True})
env.cr.commit()
'''
        # Odoo shell reads whole stdin as code; embed JSON as a Python literal, never a shell command.
        bootstrap = bootstrap.replace("c = json.loads(input())", "c = json.loads(" + repr(json.dumps(creds)) + ")")
        with (PRIVATE / "bootstrap.log").open("w") as log:
            run("run", "--rm", "-T", "odoo", "odoo", "shell", "-d", "docksuno_wms", "--no-http", input=bootstrap, text=True, stdout=log, stderr=subprocess.STDOUT)
        (PRIVATE / "initialized").write_text("Synthetic stock and dedicated sync user initialized\n")
    run("up", "-d", "odoo")
    print("Synthetic Odoo WMS started at http://127.0.0.1:18069; credentials remain in .local/wms/credentials.json. No public exposure.")
