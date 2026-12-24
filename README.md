# YAKA.AI

YAKA.AI is an authorization-gated application security assessment platform.

## Milestone 1 local setup

The backend currently provides:

- FastAPI application and health endpoint;
- SQLAlchemy 2.x database setup;
- SQLite local development and PostgreSQL Docker configuration;
- JWT authentication;
- user registration/login/me;
- owner-scoped project CRUD.

Docker is the intended end-to-end environment:

```sh
docker compose up --build
```

The API is available at `http://localhost:8000`; API documentation is at
`http://localhost:8000/docs`.

## Local Ollama

Set `OLLAMA_URL=http://localhost:11434` in `.env`. When the backend runs in
Docker, YAKA.AI rewrites loopback Ollama URLs to `host.docker.internal` and the
Compose file adds the required Docker host gateway mapping.

Available Ollama provider endpoints:

- `GET /api/providers`
- `POST /api/providers`
- `POST /api/providers/test`
- `POST /api/providers/generate`
- `GET /api/usage`

Example provider configuration:

```json
{
  "name": "Local Ollama",
  "provider_type": "ollama",
  "base_url": "http://localhost:11434",
  "model": "qwen3.5:4b"
}
```

Only Ollama is implemented in this milestone. Other provider types are not
silently simulated. Ollama usage records local prompt/completion counts; local
Ollama cost is estimated as zero unless a priced-provider integration is added.

On this development machine, Docker and a working Python runtime are not currently
available in the shell, so the container must be run and tested in an environment
with Docker Desktop or Docker Engine and Python 3.12.

Backend tests inside the configured Python/Docker environment:

```sh
cd backend
python -m pip install -e ".[test]"
python -m pytest
```
