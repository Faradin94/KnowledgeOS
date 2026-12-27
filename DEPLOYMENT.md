# Run and deploy

Use [the quick start](README.md) for an interview laptop. This guide covers containers, a private workspace and a connected model. The FastAPI server and PostgreSQL were tested directly. No hosted service is provisioned. Docker and GitHub Actions execution remain unverified.

## PostgreSQL with Docker Compose

Install Docker with Compose v2. Start from the project root. Use a fresh directory and volume for the demo. Generate a URL-safe database password without printing it. This command refuses to overwrite an existing configuration. Use `py -3.12` instead of `python` if needed.

```bash
python -c "from pathlib import Path; import secrets; open('.env','x',encoding='utf-8').write(Path('.env.example').read_text().replace('POSTGRES_PASSWORD=', 'POSTGRES_PASSWORD='+secrets.token_urlsafe(32)))"
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs --tail=50 app
```

Wait until both services are healthy. Open [the local site](http://127.0.0.1:8000) and check System Status for PostgreSQL + pgvector. Run `docker compose down` to stop while keeping the named database volume. Editing the password variable later does not change an initialized database password.

## Private configuration

1. Start with a new database. In the generated .env set `DEMO=0`, a valid `ADMIN_EMAIL`, a unique random `ADMIN_PASSWORD` of at least 12 characters, and `WORKSPACE`. Keep secrets out of Git and logs. For a direct Python launch, set `DATABASE_URL=private.db` or a PostgreSQL URI. Compose replaces this variable with its internal database address.
2. For local HTTP keep `SECURE_COOKIE=0`. For HTTPS set it to 1. The app container binds the host port to loopback. Start a separate project with `docker compose -p kosprivate up -d --build`. Stop other instances on port 8000 first.
3. Check `/api/config` reports demo false. Sign in and create a reader under Settings. Upload an administrator-only test file. From a second browser profile verify that the reader cannot list, search, open or delete it. Change bootstrap secrets through a secure administrative procedure. Changing .env does not update existing user hashes.
4. For another tenant on the same database, supply a fresh ADMIN_EMAIL and ADMIN_PASSWORD in the process environment. Run `python -m app.seed --workspace "Second team"` from the same environment, or run that command in the app container with the new credentials supplied by a secret manager. Users belong to one workspace each. Emails are globally unique.
5. The demo endpoint gives anyone administrator access to the demo tenant while enabled. Never host the demo with sensitive uploads, real credentials or a paid API key.

## Model settings

Default mode uses local embeddings and verbatim extraction. Leaving `LLM_MODEL` empty prevents model API calls. The optional endpoint must accept OpenAI-compatible streaming chat completions. A configured model receives the question and the eligible passages. Confirm permission to transmit them first.

| Setting | What to enter |
| --- | --- |
| LLM_URL | Base ending in /v1, for example http://127.0.0.1:8765/v1 for a local server |
| LLM_MODEL | Model ID or alias the provider accepts |
| LLM_API_KEY | Server-side bearer token when required |
| STREAM_USAGE | Set to 1 only if the endpoint supports include_usage |
| INPUT_USD_M, OUTPUT_USD_M | Current input and output prices per million tokens. Leave both blank for unavailable cost |

Restart after configuration. For Compose run `docker compose up -d --force-recreate app` with the same project name. Inside a container, localhost means that container. Use a reachable model service on a private network. For a remote API use HTTPS and a trusted provider. The adapter uses direct HTTP connections and ignores environment proxies.

**Reproduce the local model smoke check** — Use a separate environment with a compatible llama-cpp-python server. The check used version 0.3.38 with starlette-context, a Qwen2.5 0.5B Instruct Q4_K_M GGUF file and Linux CPU inference. The optional generation model is not included. Obtain it from the [model repository](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) and review its terms. A working llama.cpp binary or wheel is required.

```bash
python -m llama_cpp.server --model /path/to/qwen2.5-0.5b-instruct-q4_k_m.gguf --model_alias qwen --n_ctx 4096 --n_threads 3 --port 8765
```

In the app environment set `LLM_MODEL=qwen` and `LLM_URL=http://127.0.0.1:8765/v1`. Leave API key and usage settings empty. Start the app. Ask about the VPN reset, learning budget and sick days. Verify the mode label and citations. Some models wrap JSON in markdown or omit exact quotations. Unverifiable content is discarded. Inspect the failure count and test model connectivity using fictional data.

## Production checklist

- Run a single migration process before adding replicas. Migration 001 installs the vector extension if permitted. For a managed database have an operator install it beforehand. The Compose bootstrap role is privileged. Provision a separate least-privilege runtime role for a real deployment.
- Put HTTPS and authenticated access in front of the private service. Enforce an 11 MB request body ceiling including chunked uploads, trusted hostnames and a shared rate limit. Disable proxy buffering on /api/ask. Do not expose PostgreSQL or the model port.
- Isolate file parsing, enforce CPU, memory and request timeouts, add malware scanning, encrypt managed disks and backups, and define retention for document extracts and questions. Review model vendor retention and data location. Do not log request bodies or cookies.
- Back up the database before a release. Example for the local demo using a POSIX shell follows. Test restoration in a separate database and preserve the matching model, code and configuration. Reverting code does not reverse a schema migration.
- Verify health, upload and cited answers after rollout. Monitor query failure and abstention separately. Roll back to the last tested image and a compatible schema if checks fail.

```bash
docker compose exec -T db pg_dump -U kos -d knowledge -Fc > knowledge.dump
docker compose exec -T db createdb -U kos restore_check
docker compose exec -T db pg_restore -U kos -d restore_check < knowledge.dump
```

## Troubleshooting

| Symptom | First check |
| --- | --- |
| No sign-in works after leaving the demo | Create a fresh private database and set bootstrap credentials before its first launch |
| Scans return an error | Run `tesseract --list-langs` and verify eng is available on the server |
| Upload rejected | Check duplicate bytes, filename, 10 MB ceiling, text encoding, category and CSV headers |
| Browser shows only API routes | Rebuild the web bundle, then restart the server from the project root |
| Model returns no answer | Inspect the retrieved passages and try offline mode. Check streaming JSON support and the exact model alias |
| Sign-in succeeds but the next call fails | Confirm HTTPS if Secure cookies are enabled and avoid mixing localhost and 127.0.0.1 |
| pgvector unavailable | Check the extension and database privileges. Run `python check_postgres.py` only against a disposable demo database with an explicit PostgreSQL DATABASE_URL |
| Address already in use | Stop the previous instance or run uvicorn with `--port 8010` and open that port |
