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

On this development machine, Docker and a working Python runtime are not currently
available in the shell, so the container must be run and tested in an environment
with Docker Desktop or Docker Engine and Python 3.12.

Backend tests inside the configured Python/Docker environment:

```sh
cd backend
python -m pip install -e ".[test]"
python -m pytest
```
