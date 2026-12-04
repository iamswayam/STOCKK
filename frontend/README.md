# STOCKK terminal

The local Preact interface shows a watchlist, delayed or live quote stream, and daily-close history.
Keep the backend local; broker access is disabled for the development commands below.

## Windows Command Prompt

In the first window:

```cmd
cd /d D:\Projects\STOCKK\backend
set STOCKK_BROKER_ENABLED=false
uv run uvicorn stockk.main:app
```

In the second window:

```cmd
cd /d D:\Projects\STOCKK\frontend
npm ci
npm run dev
```

Open http://localhost:5173.

## PowerShell

In the first window:

```powershell
Set-Location D:\Projects\STOCKK\backend
$env:STOCKK_BROKER_ENABLED = "false"
uv run uvicorn stockk.main:app
```

In the second window:

```powershell
Set-Location D:\Projects\STOCKK\frontend
npm ci
npm run dev
```

Open http://localhost:5173. Stop both servers with Ctrl+C when finished.
