# YAKA.AI Submission Checklist

## Verified in this workspace

- Docker Compose configuration parses successfully.
- PostgreSQL, backend, and frontend containers start.
- Backend health endpoint returns HTTP 200.
- Frontend returns HTTP 200.
- Frontend TypeScript/Vite production build passes.
- Backend tests pass in the backend container.
- Backend editable installation works after package discovery configuration.
- Ollama is reachable from the host and backend container.
- `gemma4:e2b` is the configured fast local remediation model.
- Semgrep and Bandit are installed in the backend image.
- Repository assessments create real normalized finding records.
- Findings, assessment detail, report downloads, and Ollama remediation UI are present.

## Start

```powershell
cd C:\Users\User\Documents\CODE\My-Work\yaka-ai
docker compose up --build -d
```

Open:

- Frontend: http://localhost:5173
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

For Ollama on the host:

```env
OLLAMA_URL=http://localhost:11434
OLLAMA_DEFAULT_MODEL=gemma4:e2b
OLLAMA_TIMEOUT_SECONDS=180
```

Docker rewrites loopback Ollama URLs to `host.docker.internal`.

## Demonstration sequence

1. Register or sign in.
2. Create a project.
3. Register an authorized repository target.
4. Start a Quick/Standard/Deep assessment.
5. Wait for status to complete and open the assessment from Recent assessments.
6. Review persisted findings and evidence.
7. Generate an Ollama remediation and review pending approval.
8. Download JSON, Markdown, SARIF, HTML, or PDF reports.

## Known limitations

- The implementation is an MVP foundation, not universal coverage of the full 682-line specification.
- Real repository execution is implemented for Semgrep and Bandit.
- Gitleaks, Trivy, and Playwright are not fully installed/orchestrated end-to-end.
- Complete specialized agents and cross-agent orchestration are not complete.
- LiteLLM support is not complete for all requested providers.
- API keys/provider secrets are not a complete encrypted-provider implementation.
- Alembic configuration exists, but migrations/schema authority are not complete.
- CLI is a minimal foundation, not complete requested command coverage.
- Remediations require human approval but do not implement safe repository patch application/regression tests.
- OWASP/CWE mappings and finding confidence require expert review and are not complete assurance.
- Automated tests do not yet cover the full platform surface.

These limitations should be stated in a submission demo rather than represented as complete.
