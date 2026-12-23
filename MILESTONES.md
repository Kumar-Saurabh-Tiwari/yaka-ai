# YAKA.AI Development Milestones

The implementation should proceed incrementally and stop for review at milestone boundaries.

## Milestone 0: Architecture review

Deliver and review the five Phase 1 documents. No application implementation begins.

## Milestone 1: Backend foundation

- FastAPI application, configuration, structured logging, health checks;
- SQLAlchemy database setup and Alembic migrations;
- auth register/login/me and JWT;
- project and target APIs;
- authorization and ownership dependencies;
- Docker Compose foundation.

Exit: database-backed auth/project tests pass.

## Milestone 2: Assessment foundation

- assessment models, APIs, activity records/SSE;
- temporary workspace preparation;
- archive validation;
- authorized repository and target registration;
- assessment lifecycle and cancellation.

Exit: authorized assessment can be created and progressed in a controlled test.

## Milestone 3: Scanner engine

- adapter base contract;
- Semgrep, Bandit, Gitleaks, Trivy, and Playwright availability checks;
- normalized observations/findings and raw output handling;
- missing-tool/skipped/error states;
- mode check plan.

Exit: adapter tests and controlled fixtures pass; unavailable tools are explicit.

## Milestone 4: Agent system

- agent base contract and orchestration;
- code/dependency/auth/API/config agents;
- verification, remediation, reporting agents;
- LiteLLM unified service/providers/usage;
- mock-provider tests;
- confidence and verification states.

Exit: evidence bundle produces persisted, explainable analysis without fabricated findings.

## Milestone 5: Frontend

- dark responsive shell and routes;
- dashboard and project flows;
- assessment detail/live activity;
- findings filters/details;
- provider configuration/usage;
- reports.

Exit: frontend integration tests pass against real test backend.

## Milestone 6: Remediation and reports

- human-approved remediation workflow;
- Markdown, JSON, SARIF 2.1.0, HTML, and PDF exports;
- patch and regression-test handling;
- secret redaction.

Exit: report tests and remediation approval tests pass.

## Milestone 7: CLI and delivery

- Typer commands;
- GitHub Actions;
- Docker build and compose validation;
- end-to-end and security tests;
- limitations documentation.

Exit: Definition of Done items demonstrated locally.

## Mode check matrix

| Check | Quick | Standard | Deep |
|---|---|---|---|
| Static analysis | basic | full | full |
| Secret/dependency/config | yes | yes | yes |
| API/auth analysis | limited/basic | yes | yes |
| AI-assisted analysis | no/optional | yes | yes |
| Browser verification | no | no | yes if authorized |
| Cross-agent analysis | no | limited | yes |
| Remediation suggestions | no/optional | optional | yes |
