# YAKA.AI Repository Structure

```text
yaka-ai/
├── ARCHITECTURE.md
├── SECURITY.md
├── REPOSITORY_STRUCTURE.md
├── MILESTONES.md
├── ACCEPTANCE_CRITERIA.md
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   ├── database.py
│   │   │   └── logging.py
│   │   ├── api/
│   │   │   ├── dependencies.py
│   │   │   └── routes/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── agents/
│   │   │   ├── base_agent.py
│   │   │   ├── orchestrator.py
│   │   │   ├── code_agent.py
│   │   │   ├── dependency_agent.py
│   │   │   ├── authentication_agent.py
│   │   │   ├── api_security_agent.py
│   │   │   ├── configuration_agent.py
│   │   │   ├── verification_agent.py
│   │   │   ├── remediation_agent.py
│   │   │   └── reporting_agent.py
│   │   ├── scanners/
│   │   │   ├── base.py
│   │   │   ├── semgrep.py
│   │   │   ├── bandit.py
│   │   │   ├── gitleaks.py
│   │   │   ├── trivy.py
│   │   │   └── playwright.py
│   │   ├── integrations/
│   │   │   └── llm/
│   │   ├── security/
│   │   ├── reports/
│   │   ├── cli/
│   │   └── tests/
│   └── fixtures/
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── src/
│       ├── components/
│       ├── layouts/
│       ├── pages/
│       ├── features/
│       │   ├── dashboard/
│       │   ├── projects/
│       │   ├── scans/
│       │   ├── findings/
│       │   ├── agents/
│       │   ├── providers/
│       │   └── reports/
│       ├── hooks/
│       ├── services/
│       ├── types/
│       ├── utils/
│       └── App.tsx
└── .github/workflows/
```

## Module responsibilities

- API routes remain thin and call services/repositories.
- Services implement use cases and orchestrate repositories/adapters.
- Agents consume evidence and produce analysis/remediation proposals.
- Scanners implement normalized executable adapters only.
- Reports generate from persisted assessment/finding data.
- CLI imports backend services and uses the same database/configuration.

## Proposed database schema

The implementation should use Alembic. UUID primary keys and foreign keys shown below are logical; SQLAlchemy should use database-native UUID or portable mapped types as appropriate.

| Entity | Key fields |
|---|---|
| users | id, email unique, password_hash, role, timestamps |
| projects | id, owner_id, name, description, timestamps |
| authorized_targets | id, project_id, kind, locator, authorization_confirmed, owner_reference, scope, timestamps |
| assessments | id, project_id, mode, status, authorization_record_id, progress, timestamps |
| agent_executions | id, assessment_id, agent_name, status, input_summary, output, timing, model metadata, error |
| scanner_executions | id, assessment_id, scanner_name, status, command/version metadata, raw_output, normalized_output, timing, error |
| findings | id, assessment_id, title, description, severity, confidence, status, verification_status, evidence, file/line, CWE, OWASP, deduplication key |
| remediations | id, finding_id, original_code, proposed_code, rationale, patch, approval status, applied metadata |
| reports | id, assessment_id, format, storage_uri, hash, timestamps |
| llm_providers | id, owner_id, provider, model, encrypted credentials reference, config JSON, enabled |
| llm_usage | id, provider_id, assessment_id, input/output tokens, estimated cost, timestamps |
| audit_logs | id, actor_id, action, resource_type/id, metadata, timestamp |

Indexes: owner/email/project/status/assessment/finding severity/category/timestamp and foreign-key columns as needed.

## Agent execution workflow

```text
assessment authorization/preparation
  -> mode-specific scanner + static tasks
  -> normalize and persist observations
  -> code/dependency/auth/API/config agents
  -> verification agent
  -> findings persisted with confidence/status
  -> optional remediation/report agents
  -> final summary/report
```

Deep scans additionally include browser verification and cross-agent analysis where safe and configured. Quick scans do not imply API/auth/browser coverage.
