# Project Status — Study Buddy

- **Project Name:** Study Buddy — Multi-User Academic Workload Planning Application
- **Team Members:** Sandesh Makhija, Om Sagar, Aiman Bhatti
- **Project Objective:** Engineer a modular, multi-user local academic workload planning application with JWT authentication, strict per-user data isolation, smart priority calculation (U/I/E), workload analysis, conflict detection, heuristic study scheduling, task dependencies, progress analytics, automated testing, and a GitHub Actions CI pipeline — accompanied by formal SRS, SDS, and STS documentation.

## Approved Requirements
- **Functional Requirements:** `FR-01` through `FR-11`
- **Non-Functional Requirements:** `NFR-01` through `NFR-08`
- **Approved Assumptions:**
  1. Architecture: Option A — Layered Python Monolith (`Streamlit UI` -> `Auth/Authz Layer` -> `Business Services` -> `Repositories` -> `SQLite`).
  2. Roles: `Student` (primary) and `Administrator` (aggregate system stats & account oversight only; zero access to private student academic records).
  3. Task statuses: `Pending`, `In Progress`, `Completed`.
  4. Priority formula: `Score = (0.50 * U) + (0.35 * I_norm) + (0.15 * E_norm)` (validated on `I in 1..5`, `E > 0`).
  5. Scheduling preferences: Daily study hours + preferred study-session length (`0.5–3.0` hours, default `1.5` hours).
  6. Documentation templates follow the instructor's reference TOCs (`SRS.jpeg`, `SDS.jpeg`, `STS.jpeg`).

## Selected Technology Stack
- **Language:** Python 3.15 (local `.venv`; design baseline 3.11+)
- **Presentation:** Streamlit (multi-page)
- **Auth & Security:** `PyJWT` (HS256), `bcrypt`, `python-dotenv`
- **Database:** SQLite 3 (`sqlite3` standard library)
- **Testing & CI:** `pytest`, `pytest-cov`, GitHub Actions
- **Version Control:** Git & GitHub

## Current SDLC Stage
- **Stage 7 Complete — Frontend & Streamlit UI Layer (Ready for Stage 8: `/INTEGRATE`)**

## Completed Tasks
- [x] `/START`, `/ANALYZE`, `/CLARIFY`, `/PLAN` — Requirements, architecture, roles, priority model, and plan locked.
- [x] `/SRS` (`v1.1`) — Complete SRS aligned with `SRS.jpeg` TOC (including Table 4 User Stories `US-01..10`).
- [x] `/INIT` — Directory structure, `.env.example`, `.gitignore`, `README.md`, and `PROJECT_STATUS.md`.
- [x] `/SDS` (`v1.0`) — Complete SDS aligned with `SDS.jpeg` TOC + Mermaid diagrams.
- [x] Draft STS (`v0.9`) — Template saved in `docs/STS/STS.md` (all tests `Not Run`).
- [x] Stage 5: `/DATABASE` — `utils/`, `repositories/`, `database/`, `scripts/init_db.py`, `requirements.txt`. Verified locally on `.venv`: 7 tables created and demo seed loaded (3 users, 13 courses, 132 tasks, 28 dependencies).
- [x] Stage 6: `/BACKEND` — Implemented `auth/` (`jwt_handler`, `auth_service`, `authorization`) and all `services/` (`priority`, `course`, `dependency`, `task`, `workload`, `conflict`, `scheduler`, `analytics`, `admin`).
- [x] Stage 7: `/UI`, `/FRONTEND` — Implemented `ui/components/` (`session_manager`, `ui_helpers`), `app.py`, and all pages (`login_register`, `student_overview`, `courses_tasks`, `dependencies`, `availability_schedule`, `admin_dashboard`).

## Pending Tasks
- [ ] Stage 8: `/INTEGRATE` — Launch Streamlit locally (`streamlit run app.py`) and verify live Student/Admin flows, JWT expiry, logout, and data isolation.
- [ ] Stage 9–10: `/STS`, `/TEST` — Write automated `pytest` suites, configure GitHub Actions CI (`.github/workflows/ci.yml`), capture passing/failing CI evidence, and finalize `docs/STS/STS.md`.
- [ ] Stage 11–12: `/AUDIT`, `/PACKAGE` — Run full consistency audit, render diagram PNGs, export final PDFs, and prepare final submission package.

## Known Issues
- Live Streamlit UI walkthrough and automated `pytest` suite against real `PyJWT`/`bcrypt` are pending Stages 8–10.

## Important Decisions
- 2026-12-21: Selected Option A (Layered Python Monolith) over separate FastAPI service.
- 2026-12-21: Included privacy-preserving Administrator role (`NFR-08`).
- 2026-12-21: Enforced composite `(entity_id, user_id)` foreign keys in SQLite for defense-in-depth data isolation.
- 2026-12-21: Applied code updates in small chunks directly inside VS Code via helper scripts.

## Last Completed Command
- `/UI` & `/FRONTEND` (Stage 7 Part 7 — Frontend Layer Complete)

## Next Recommended Command
- `/INTEGRATE` (Stage 8: Live Streamlit Launch & End-to-End Integration Check)
