# Kalej Tech — Agentic IT Operations v0.2.0

Local portfolio prototype for incident triage and human-reviewed recommendations. Original code and synthetic data only. No real remediation is executed. The agents are deterministic rules, not LLMs.

## Quick start
Requires Python 3.14 (no third-party runtime dependencies). From the extracted folder:

```sh
python -m unittest -v
python app.py
```

Open http://127.0.0.1:8000. Stop with Ctrl+C. SQLite creates operations.db locally. A fresh folder starts empty; keep old versions as backups. Never publish database files or real incident data.

## Workspace
- Dashboard: live counters, seven-day incident volume, category, priority and review status distributions.
- Incident management: create, search, filter, sort, view details and export CSV.
- Human approvals: pending recommendations, confirmation and approve/reject actions.
- Agent activity: recorded classification, priority and recommendation events.
- Reports: live operational summaries and CSV export.
- Audit history: searchable events and CSV export.

## Architecture
Browser (HTML/CSS/JavaScript) -> local Python HTTP server -> SQLite. POST /api/incidents creates an incident; POST /api/review records a decision; GET /api/state retrieves incidents and audit events. No external network or AI service is needed. The v0.1.2 backend and database schema are unchanged.

## Verification
Five backend regression tests passed in the Linux development environment. JavaScript syntax checked with Node.js (not required for runtime). Browser automation could not run because the bundled browser was missing and the system browser blocked local navigation; manual UI testing and Windows verification remain required. GitHub Actions configuration is included for future Windows/Linux tests but has not run on GitHub.

## Manual acceptance checklist
1. Register VPN outage / All users blocked; expect Network/P1.
2. Register Password reset / One user needs help; expect Identity & Access Management/P3.
3. Search VPN; filter P1; change sorting; open details and approve.
4. Open Human approvals; reject password reset; verify pending count zero.
5. Verify dashboard total 2, P1 1, approved 1; inspect agent and audit histories.
6. Export incident and audit CSV files; verify rows. Restart and verify persistence.
7. Resize browser to verify responsive layout.

## Limitations and roadmap
Local-only prototype without authentication, RBAC, real AI, RAG, configurable workflows, SLA enforcement or production security. Do not expose the server publicly. Future releases will add these capabilities and broader automated browser testing.
