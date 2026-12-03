# STOCKK Frontend

The React dashboard lives here. It uses the local FastAPI service through Vite's `/api` and
`/health` development proxy; the browser never calls a third-party data or analytics service.
Node 26 Active LTS and npm are pinned through `.nvmrc`, `engines`, and the committed npm lockfile.

## Run locally

Start the backend in PowerShell terminal 1 from the repository root:

```powershell
Set-Location .\backend
uv sync
uv run uvicorn stockk.main:app --reload
```

Start the frontend in PowerShell terminal 2 from the repository root:

```powershell
Set-Location .\frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. To proxy to a different local backend, set
`$env:VITE_API_PROXY_TARGET = "http://127.0.0.1:8001"` before `npm run dev`.

## Checks and API types

Run `npm run lint`, `npm run typecheck`, `npm test`, and `npm run build`.
OpenAPI is exported from the backend using `npm run api:snapshot`; generate API declarations with
`npm run api:types`.

## Folder map

- `public/` — locally served static assets.
- `src/` — application, features, shared components, and generated API contract.
- `tests/` — four focused offline test files.
- `vite.config.ts` and `eslint.config.js` — development proxy, test, build, and import-boundary configuration.
