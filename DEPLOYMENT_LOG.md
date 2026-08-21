# Deployment Log

## 1. What Failed?

The deployment had two independent boot/data-path failures:

```text
Error: Cannot find module '/opt/render/project/src/app.js'
    at Module._resolveFilename (...)

PrismaClientKnownRequestError:
Invalid `prisma.user.findUnique()` invocation:
The table `public.User` does not exist in the current database.
```

The first error occurs during the production start command. The second occurs when the first authenticated API request reaches Prisma after the container has started.

## 2. Root Cause Analysis

| # | Issue Found | File(s) Affected | Why It Caused a Failure |
|---|---|---|---|
| 1 | Production start-script drift | `package.json` | The application entry point was renamed to `src/server.js`, but `npm start` still attempted to execute the deleted `src/app.js`, so the web process exited immediately. |
| 2 | Production migrations were not part of the build | `render.yaml` | `prisma generate` only creates the Prisma Client; it does not create database tables. Without `prisma migrate deploy`, the production PostgreSQL database had no `User` or `LogEntry` tables. |
| 3 | External database connection was configured | `render.yaml` | The web service used a public Render PostgreSQL hostname instead of Render's private-network connection, adding unnecessary public-network routing and connection constraints. |

## 3. Fixes Applied

### Fix 1 — Migrations

The Render build command now runs the safe, non-destructive production migration workflow after installing dependencies and generating the Prisma Client:

```yaml
buildCommand: npm install && npx prisma generate && npx prisma migrate deploy
```

`prisma migrate deploy` applies committed migration files without creating a development migration or resetting production data.

### Fix 2 — Start Script

The production start script now matches the real entry point:

```json
"start": "node src/server.js"
```

The `server.js` filename was preserved as required by the assignment.

### Fix 3 — Database URL

The Blueprint now declares the Render PostgreSQL resource and resolves its internal connection string natively:

```yaml
- key: DATABASE_URL
  fromDatabase:
    name: devlog-db
    property: internalConnectionString
```

This avoids hard-coding credentials or a public database hostname in the repository.

## 4. Verification

The following checks were run locally before submission:

- `npm install` completed successfully.
- `npx prisma generate` completed successfully.
- `npm run db:migrate` was verified as the production-safe migration script and uses `prisma migrate deploy`.
- `npm start` successfully launched `src/server.js`.
- `GET /api/health` returned a successful health response while the server was running.
- The Blueprint was parsed as valid YAML and contains `fromDatabase.property: internalConnectionString`.

Render's build log should show the equivalent migration step during the first Blueprint deployment:

```text
Prisma schema loaded from prisma/schema.prisma
Datasource "db": PostgreSQL database
Applying migration `20240101000000_init`
All migrations have been successfully applied.
```

The service start log should then show:

```text
DevLog API running on port <PORT>
```

## 5. Key Takeaways

`prisma migrate dev` is intended for local development because it can create migrations and reset a development database. Production deployments should use `prisma migrate deploy`, which applies only committed migration files. Deployment scripts are part of the application contract: if the start command drifts from the real entry point, the container can build successfully but still fail before serving any request.
