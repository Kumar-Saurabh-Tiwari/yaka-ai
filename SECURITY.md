# YAKA.AI Security and Threat Model

## 1. Authorization boundary

YAKA.AI must assess only systems the owner has explicitly authorized. Authorization is a separate, recorded user decision from starting a scan. Every repository, archive source, web target, and API specification must be associated with authorization evidence and scope.

No assessment may proceed solely because a user supplied a URL or repository; ownership and target allowlists must pass. Unauthorized redirects and DNS rebinding are outside scope and must be blocked.

## 2. Threat model

### Assets

- source code and uploaded archives;
- credentials and provider API keys;
- authorization records;
- findings and evidence;
- remediation patches;
- user accounts;
- scan infrastructure.

### Principal threats

- unauthorized target scanning;
- SSRF/DNS rebinding/redirect to private or metadata services;
- malicious archives (path traversal, symlinks, archive bombs);
- malicious repositories or dependencies executing build hooks;
- scanner supply-chain compromise;
- command injection;
- secret disclosure in logs/reports/API responses;
- cross-tenant project or finding access;
- excessive resource use;
- Docker socket/container escape;
- AI prompt/data exfiltration;
- false confirmation of AI-generated findings.

### Mitigations

- explicit authorization records and target allowlists;
- strict Pydantic validation and allowlisted subprocess argv;
- archive extraction checks and temporary workspace sandboxing;
- no shell execution or arbitrary user commands;
- URL parsing, DNS resolution checks, redirect validation, and private-range blocking;
- least-privilege containers, read-only source mounts, caps, process limits, and timeouts;
- encryption/secret-provider storage for credentials;
- redaction at logging/report boundaries;
- object ownership checks on every project, assessment, finding, and report API;
- human approval for remediation application;
- evidence required for confirmed status.

## 3. Web target policy

Web assessments must resolve and remain within verified authorized targets. The implementation should:

- accept only configured schemes (normally HTTPS, and controlled HTTP local test fixtures);
- block loopback, link-local, private, reserved, multicast, and cloud metadata ranges;
- re-resolve destinations and re-check policy after redirects;
- enforce port allowlists;
- enforce redirects and DNS/IP timeouts;
- reject credentials or sensitive headers in target URLs;
- disable destructive or uncontrolled browser actions;
- document browser verification boundaries.

`localhost`, private networks, and metadata endpoints are denied for normal assessments. Controlled test fixtures must be isolated and explicitly configured.

## 4. Repository policy

Repository URLs are parsed and allowlisted. Clone operations require explicit authorization and ownership metadata. Git transport credentials are not logged or persisted in source configuration. Clone depth and size limits should be enforced. Git hooks/build scripts must not execute during preparation unless an independently reviewed, constrained workflow explicitly permits it.

## 5. Archive policy

Uploads are size-limited and decompressed safely. Reject absolute paths, `..` traversal, unsafe symlinks, special files, and archive expansion exceeding configured limits. Extraction occurs in a new temporary workspace and the workspace is cleaned afterward.

## 6. Scanner and sandbox policy

- no Docker socket exposure;
- non-root scanner containers;
- read-only source mount where possible;
- output/workspace mounts explicitly scoped;
- CPU, memory, process, disk, and execution limits;
- outbound network disabled or allowlisted except where required and authorized;
- no arbitrary user-supplied command strings;
- raw scanner output preserved but secret-redacted for normal views.

## 7. Provider secrets

API keys must never be stored in plaintext or returned by APIs. Production should use environment secret injection or an encrypted KMS-backed secret store. SQLite/local development may use an application-key-encrypted field, with the key supplied outside source control. Logs, reports, audit payloads, and frontend responses must not include credentials.

## 8. Authentication and authorization

Password authentication uses an appropriate password hash (Argon2id preferred). JWTs have short lifetimes, server-configured issuer/audience, secure signing keys, and explicit token-validation rules. Refresh/revocation behavior must be documented. API authorization checks ownership/role for each resource. Audit log writes are append-only where supported.

## 9. Findings and AI

AI-generated findings are `potential` or `probable` unless corroborated by scanner output or safe, reproducible evidence. Verification status, evidence, and confidence are persisted. Patches require human approval and are not applied through AI-only automation. Sensitive values in evidence are redacted.

## 10. OWASP and CWE mapping

Mappings are assigned only when evidence supports the category. The platform must not imply complete OWASP Top 10 coverage or universal detection. Report limitations and skipped checks.

## 11. Security test cases

- cross-user resource access;
- target authorization bypass;
- private IP and metadata URL blocks;
- redirect and DNS rebinding cases;
- archive traversal/symlink/bomb cases;
- scanner missing/unavailable behavior;
- subprocess timeout/cancellation;
- secret redaction;
- provider key non-disclosure;
- remediation approval enforcement;
- report secret redaction.
