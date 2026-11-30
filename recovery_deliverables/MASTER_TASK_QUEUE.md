# Master Task Queue — COX NOC/NMS

**Last Updated:** 2026-11-30  
**Current Phase:** Phase 1 — Foundation (`T1.1`, `T1.3` done; `T1.2` needs verification; `T1.4` next)  
**Stop Gate:** Owner approved continuing ("do the best recommended"). Next: verify T1.2 with real tests, then T1.4 (Authentication).

---

## Phase 0 — Audit & Baseline Preservation
- [x] **T0.1** Preserve original project as immutable baseline.
- [x] **T0.2** Create separate working development copy.
- [x] **T0.3** Reconcile contradictory project status, roadmap, and task documents.
- [x] **T0.4** Initialize Git in working copy with `.gitignore` and `v0.1.0-audit-baseline` tag.

## Phase 1 — Foundation
- [x] **T1.1** Python 3.13 dependency compatibility & clean venv verification (`requirements.txt`).
- [/] **T1.2** *(UNVERIFIED: changelog claims config repair + tests, but `tests/test_config.py` was not in the commit and `get_db_path()` still resolves to `database/noc.db`, not `data/noc.db`. Needs real tests.)*  Portable configuration recovery (`core/config.py`, `.env.example`, path-resolution & drive-letter tests).
- [x] **T1.3** Database connection (`core/database.py` SQLite WAL + `busy_timeout`) & Alembic initial migration (13 tests passing; Windows NOT VERIFIED).
- [ ] **T1.4** Authentication module (`User` model, `pwdlib` Argon2id, `PyJWT` HS256/RS256, login/logout) *(awaiting approval)*.
- [ ] **T1.5** Tenant isolation middleware & RBAC enforcement (`core/middleware.py`) *(awaiting approval)*.
- [ ] **T1.6** Single-instance process lock & real `/health` endpoint *(awaiting approval)*.
- [ ] **T1.7** Startup orchestration (`scripts/start_noc.py` & `main.py` lifespan) *(awaiting approval)*.
- [ ] **T1.8** Initial web interface routes (`login.html`, `dashboard.html`) *(awaiting approval)*.
- [ ] **T1.9** Phase 1 integration & security test suite *(awaiting approval)*.

## Phases 2–13 — Upcoming Backlog
- **Phase 2:** Generic Asset Core & Fernet Credential Service
- **Phase 3:** Async Monitoring Engine (`PollingWorker` + Metric DB + SSD recovery)
- **Phase 4–5:** MikroTik, OLT & Switch Adapters
- **Phase 6–8:** Customer Visibility, Discovery/Topology, Incidents
- **Phase 9–11:** Engineer & Change Management, Notifications & Helpdesk, Analytics
- **Phase 12–13:** Optional AI, Production Hardening & Portable Windows Deployment
