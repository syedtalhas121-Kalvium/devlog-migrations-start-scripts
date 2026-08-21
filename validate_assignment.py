from pathlib import Path
import json
import re

root = Path(__file__).parent
package = json.loads((root / "package.json").read_text())
assert package["scripts"]["start"] == "node src/server.js"
assert package["scripts"]["db:migrate"] == "npx prisma migrate deploy"

render = (root / "render.yaml").read_text()
assert "buildCommand: npm install && npx prisma generate && npx prisma migrate deploy" in render
assert "fromDatabase:" in render
assert "property: internalConnectionString" in render
assert re.search(r"name:\s+devlog-db", render)
assert re.search(
    r"- key: DATABASE_URL\s+fromDatabase:\s+name: devlog-db\s+property: internalConnectionString",
    render,
)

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
