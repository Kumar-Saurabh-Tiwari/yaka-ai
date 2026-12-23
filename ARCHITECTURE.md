# YAKA.AI Architecture

## 1. System goals

YAKA.AI is an authorization-gated application security assessment platform. It combines source, configuration, dependency, and authorized web/API checks with specialized agents and human-reviewed remediation. The system must distinguish:

- scanner observations;
- agent analysis;
- probable or potential findings;
- verified findings supported by reproducible evidence.

AI output is advisory and is never promoted to a confirmed vulnerability without evidence.

## 2. Logical architecture

```text
React/Vite UI
  -> FastAPI REST/SSE API
  -> AuthZ and request validation
  -> Assessment orchestrator
       -> Source/archive/workspace preparation
       -> Scanner adapters
       -> Specialized agents
       -> Verification and remediation services
       -> Report and export services
  -> SQLAlchemy/PostgreSQL or SQLite

External integrations:
  scanner executables / isolated containers
  Git providers
  LiteLLM providers
  temporary object/workspace storage
```

Backend modules are independent where practical:

- `api`: transport, validation, authentication, authorization, and SSE;
- `models/schemas/repositories`: persistence boundaries;
- `services`: project, assessment, finding, report, and LLM workflows;
- `agents`: evidence-consuming analysis and orchestration;
- `scanners`: executable discovery and normalized adapter output;
- `security`: authorization, validation, secrets, SSRF, and sandbox policy;
- `integrations/llm`: provider abstraction and usage/cost tracking;
- `cli`: Typer commands using the same backend services/database.

## 3. Component architecture

### API and application services

FastAPI owns HTTP and SSE endpoints. Routers delegate to services rather than embedding business logic. Pydantic schemas validate request and response shapes. SQLAlchemy repositories isolate persistence.

### Assessment orchestration

An assessment has a deterministic phase plan derived from mode:

1. `authorized` — verify explicit confirmation and target authorization.
2. `prepare` — materialize a temporary, cleaned workspace.
3. `scan` — execute applicable scanner/analysis tasks concurrently.
4. `analyze` — run evidence-based agents.
5. `verify` — apply safe verification rules.
6. `remediate` — optionally request approved AI remediation.
7. `report` — aggregate and export.

Progress and logs use append-only activity records. Cancellation sets cooperative cancellation; subprocesses receive bounded termination and cleanup.

### Scanner adapters

Each adapter has a common contract:

- executable availability check;
- safe argv/subprocess execution;
- timeout and resource policy;
- stdout/stderr and exit-status capture;
- normalized observations/findings;
- raw output retained for auditing;
- explicit `success`, `skipped`, `unavailable`, or `error` status.

No adapter fabricates findings when an executable is absent.

### Agent system

The orchestrator dispatches specialized agents with a shared evidence bundle. Agents can add analysis or remediation suggestions, but cannot establish an external fact or directly modify source. Proposed agents are code, dependency, authentication, API security, configuration, verification, remediation, and reporting.

Agent execution is recorded with status, inputs, outputs, model metadata, start/end time, and errors.

### AI integration

LiteLLM is accessed through one service. Provider credentials are encrypted at rest or held in environment-backed secret storage. Provider/model selection and usage limits are enforced in the backend. UI and logs receive only redacted status and usage data.

## 4. Data flow

1. Authenticated user creates a project and an authorization record.
2. User registers source, repository, web target, or OpenAPI target.
3. User confirms authorization and initiates an assessment.
4. Target is validated against allowlists and authorization policy.
5. Workspace is prepared and assessed under sandbox policy.
6. Scanner observations and agent analyses are normalized and persisted.
7. Findings are correlated, mapped to CWE/OWASP evidence, and confidence-scored.
8. Reports are generated from persisted records.

## 5. Database strategy

SQLAlchemy 2.x models run against PostgreSQL in deployment and SQLite for local development. Alembic migrations are the schema authority. Relationships use UUID primary keys, indexes on ownership/status/time fields, and cascaded cleanup only where appropriate.

See `ACCEPTANCE_CRITERIA.md` for scope and the database section below for core entities.

## 6. Core database entities

- `users`
- `projects`
- `authorized_targets`
- `assessments`
- `agent_executions`
- `scanner_executions`
- `findings`
- `remediations`
- `reports`
- `llm_providers`
- `llm_usage`
- `audit_logs`

Important relationships:

- User 1:N projects and provider records.
- Project 1:N authorized targets and assessments.
- Assessment 1:N agent/scanner executions and findings.
- Finding 1:N remediations and audit events.
- Provider 1:N usage records.

Fields and key indexes are detailed in `SECURITY.md` and repository milestones; implementation should use migrations rather than ad hoc table creation.

## 7. Frontend architecture

The React application uses route-level feature modules, typed API clients, React Query, and an authenticated shell. State is server-authoritative. Real-time assessment updates use SSE and can fall back to polling. Charts derive from API aggregates, with the security score calculation documented in the UI and backend.

## 8. Deployment

Docker Compose provides backend, frontend, PostgreSQL, and optional Redis. Scanner workloads execute in restricted containers or separate sandbox boundaries; production must not mount the Docker socket. Source mounts are read-only where possible and temporary workspaces are cleaned by lifecycle hooks.

## 9. Testing strategy

- backend unit/API/authorization/scanner/report/LLM tests;
- frontend Vitest and React Testing Library tests;
- controlled vulnerable fixtures isolated from real systems;
- mocked provider network calls;
- Docker build validation;
- CI lint, test, integration, and build workflows.

## 10. Failure and observability strategy

Scanner or agent failure must not crash the whole assessment. Failures are explicit and represented in execution records and scan summaries. Structured logs include correlation/assessment identifiers and redact secrets. Reports include unavailable/skipped checks and limitations.
