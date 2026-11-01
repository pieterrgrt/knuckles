# Knuckles

Persoonlijke app om muziek te ontdekken, te begrijpen en te leren maken en draaien. Live op
<https://knuckles.regoort.me> (PWA, mobile-first). Vernoemd naar Frankie Knuckles, de peetvader van house.

## Stack

- **backend/**: FastAPI + SQLite (stdlib). Login met één wachtwoord (scrypt-hash in `.env`) en de gedeelde
  `regoort_sso`-cookie. Serveert de API en de gebouwde frontend.
- **frontend/**: SvelteKit (adapter-static, SPA) + Svelte 5. Alle klank via Web Audio, werkt offline.
- **content/**: lesinhoud, los van de code. `leerpad.json` (volgorde), `lessen/*.md` (front matter + markdown met
  interactieve blokken `klavier`, `gitaar`, `notenbalk`, `speel`, `vraag`, `ritme`), `oefeningen.json` (niveaus voor
  de gehoortraining). Wordt in de container als volume gemount: aanpassen en opslaan is genoeg, geen herstart nodig.

## Lokaal

```sh
cd backend && uv venv && uv pip install -r requirements-dev.txt
KN_PASSWORD_HASH=$(.venv/bin/python -m app.cli hash) .venv/bin/uvicorn app.main:app --port 8000
cd frontend && npm ci && npm run dev        # proxy /api → 127.0.0.1:8000
```

Tests: `cd backend && .venv/bin/pytest` en `cd frontend && npm test && npm run check`.

## Deploy

Docker Compose op de server, poort `127.0.0.1:8094`, nginx-site in `deploy/nginx/`. Geheimen in `.env`
(zie `.env.example`). Na groene CI op `main` trekt `/usr/local/bin/autodeploy` de wijziging binnen; wijzigingen aan
`Dockerfile` of `docker-compose.yml` wachten op handmatige bevestiging.

Persoonlijke data (`data/`, `.env`, Deezer-export) staat nooit in de repo.
