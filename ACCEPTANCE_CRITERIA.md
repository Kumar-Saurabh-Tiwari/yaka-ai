# YAKA.AI Acceptance Criteria

## 1. Authentication and accounts

- A user can register and log in.
- `/api/auth/me` requires and validates a valid token.
- Passwords are hashed and never returned.
- JWTs contain no unnecessary sensitive data.
- Cross-user project/resource access is denied.

## 2. Projects and authorization

- A user can create and manage projects.
- A project can register source, repository, web, or API-spec targets.
- Starting a scan requires explicit authorization and target scope.
- Repository ownership/authorization metadata is persisted.
- Unauthorized/private targets are rejected.
- Target records and project resources enforce ownership.

## 3. Assessments

- Quick, Standard, and Deep assessments can be initiated.
- A scan plan records executed, skipped, unavailable, and failed checks.
- Assessment status/activity/progress is queryable and streamed.
- Cancellation terminates/cooperatively stops work and cleans temporary data.
- Missing scanners are explicit; no fake findings or substituted success is shown.

## 4. Real scanning

- Installed Semgrep, Bandit, Gitleaks, Trivy, and Playwright adapters execute safely.
- Adapters check executable availability and capture stdout/stderr.
- Results use a normalized structure and retain redacted/raw audit output.
- Subprocess timeout and error behavior are testable.
- Controlled vulnerable fixtures produce scanner observations, not hardcoded application findings.

## 5. Findings

- Findings contain title, description, severity, evidence, confidence, verification status, and deduplication identity.
- File and line evidence are preserved when available.
- CWE/OWASP mappings are evidence-supported.
- AI output cannot establish confirmed status alone.
- Filters/search/pagination work.
- Status changes and remediation requests enforce authorization.

## 6. Specialized agents

- Code, dependency, authentication, API, and configuration agents consume evidence.
- Verification, remediation, and reporting agents have separate responsibilities.
- Agent executions are persisted with status and timing.
- AI service is provider-independent to agents.
- Agent failures degrade assessment output explicitly.

## 7. LLM providers

- OpenAI, Anthropic, Gemini, OpenRouter, and Ollama can be represented/configured.
- Ollama/provider local availability failures are explicit.
- API keys are encrypted/secret-backed and never exposed in APIs/logs.
- Provider test and usage endpoints work or report actionable failures.
- Token and estimated-cost tracking is persisted where available.
- Spending limits/timeouts/retry/fallback behavior is configurable and tested.

## 8. Dashboard and UI

- Dashboard uses real project, assessment, and finding counts.
- Security score formula is visible and backend-calculated or clearly shared.
- Projects, assessments, findings, providers, and reports are usable.
- Live assessment activity updates or polls.
- UI is responsive and strict-TypeScript builds successfully.

## 9. Remediation

- Remediation suggestions explain root cause and original/suggested code.
- Patches require human approval.
- Applied patches are attributable and auditable.
- Regression tests run after approval where a test plan is available.
- AI cannot apply changes autonomously.

## 10. Reports

- Markdown, JSON, SARIF 2.1.0, HTML, and PDF exports succeed.
- Reports include project/assessment details, mode, execution summary, findings, mappings, evidence, confidence, verification status, recommendations, limitations, and skipped checks.
- Reports contain no API keys or sensitive secret values.
- SARIF validates at least structurally against expected 2.1.0 fields.

## 11. CLI

- `yaka init`, project add, scan modes, findings, report export, and provider list commands are available.
- CLI uses the same backend services/database/configuration.
- CLI handles API/database and missing-tool errors clearly.

## 12. Docker and operations

- `docker compose up --build` starts supported services.
- PostgreSQL configuration and persistent volume are provided.
- Health checks work.
- Backend/frontend containers are non-root where feasible.
- No Docker socket mount is exposed to scanned workloads.
- Environment variables are documented in `.env.example`.

## 13. CI and tests

- Backend lint and tests run.
- Frontend lint/tests run.
- Integration and Docker build workflows run.
- Scanner, authorization, report, LLM mock, and agent orchestration tests exist.
- Controlled fixtures are isolated and never real third-party targets.

## 14. Definition of Done

All 15 items in the request are demonstrated:

1. register/login;
2. create project;
3. add authorized codebase;
4. initiate all modes;
5. execute available real tools;
6. normalize/store results;
7. specialized-agent analysis;
8. severity/evidence/confidence findings;
9. real dashboard data;
10. configured-provider remediation;
11. human patch approval;
12. five report formats;
13. CLI;
14. Docker Compose;
15. passing tests and documented security boundaries.

The platform must document that complete OWASP Top 10 and all vulnerability classes cannot be guaranteed by automated scanning.
