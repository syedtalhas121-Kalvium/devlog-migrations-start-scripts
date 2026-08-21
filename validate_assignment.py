from pathlib import Path
import json
import yaml

root = Path(__file__).parent
package = json.loads((root / "package.json").read_text())
assert package["scripts"]["start"] == "node src/server.js"
assert package["scripts"]["db:migrate"] == "npx prisma migrate deploy"

render = (root / "render.yaml").read_text()
render_config = yaml.safe_load(render)
assert "buildCommand: npm install && npx prisma generate && npx prisma migrate deploy" in render
assert "fromDatabase:" in render
assert "property: internalConnectionString" in render
assert "name: devlog-db" in render
service = next(item for item in render_config["services"] if item["name"] == "devlog-api")
database_var = next(item for item in service["envVars"] if item["key"] == "DATABASE_URL")
assert database_var["fromDatabase"]["property"] == "internalConnectionString"

migration = root / "prisma" / "migrations" / "20240101000000_init" / "migration.sql"
assert migration.exists() and migration.read_text().strip()

log = (root / "DEPLOYMENT_LOG.md").read_text()
for phrase in (
    "Production start-script drift",
    "Production migrations were not part of the build",
    "External database connection was configured",
    "prisma migrate deploy",
):
    assert phrase in log

print("assignment configuration and documentation checks passed")
