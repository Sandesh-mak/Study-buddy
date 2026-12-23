# Study Buddy — Multi-User Academic Workload Planning Application

University Software Engineering Semester Project by **Sandesh Makhija**, **Om Sagar**, and **Aiman Bhatti**.

**Repository:** https://github.com/Sandesh-mak/Study-buddy  
**Status:** Core application, automated testing (`73/73` passed, `80%` coverage), GitHub Actions CI, and `SRS`/`SDS`/`STS` docs updated. Live browser walkthrough (`TC-14` **Sign Out**) completed (`15/15` test cases passed). Screenshot attachment and final PDF/ZIP export remain.

## Key Features
* **Course & Task Management (`FR-01`):** Create, edit, and delete courses and tasks (`Pending`, `In Progress`, `Completed`) with validation.
* **Smart Priority Scoring (`FR-02`):** Weighted priority formula using urgency, importance, and effort, persisted in SQLite.
* **Workload Analysis (`FR-03`):** Daily/weekly capacity tracking (due-date & scheduled modes) with overload flagging.
* **Conflict Detection (`FR-04`):** Detects all four deadline and capacity conflict categories.
* **Study Schedule Generation (`FR-05`):** Respects daily capacity, remaining effort, and prerequisites, reporting unschedulable tasks explicitly.
* **Task Dependencies (`FR-06`):** Enforces bidirectional `BR-01` (blocks completing with incomplete prerequisites and blocks reopening a completed prerequisite while a dependent is `Completed`) plus cycle rejection.
* **Progress Analytics (`FR-07`):** Tracks status counts, remaining hours, and completion metrics.
* **Auth, JWT & Isolation (`FR-08`–`FR-11`, `NFR-08`):** Salted `bcrypt`, `HS256` JWT validation, **Sign Out** session clearing, role-based Student/Admin dashboards, and per-user SQLite isolation.

## Local Setup (Windows PowerShell)
1. **Clone & open folder:**
   ```powershell
   git clone [https://github.com/Sandesh-mak/Study-buddy.git](https://github.com/Sandesh-mak/Study-buddy.git)
   cd Study-buddy
   ```
2. **Create venv & install packages:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. **Configure environment:**
   ```powershell
   Copy-Item .env.example .env
   ```
   Set a strong random `JWT_SECRET` (32+ characters) in `.env`. Never commit `.env` or `*.db` files.
4. **Initialize SQLite database (and optional demo data):**
   ```powershell
   .\.venv\Scripts\python.exe -m scripts.init_db
   ```
   Uses `DATABASE_PATH` (default: `database/data/study_buddy.db`). Demo accounts seed only when `ENABLE_DEMO_SEED=true`.
5. **Run the app:**
   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```

## Safe Demo Accounts (Local Only)
Passwords are read from your local `.env` (see `.env.example`) and hashed with `bcrypt` during seeding:

| Role | Username | Email | Password Env Var |
| :--- | :--- | :--- | :--- |
| Admin (metadata-only) | `admin` | `admin@studybuddy.local` | `DEMO_ADMIN_PASSWORD` |
| Student 1 | `sandesh_demo` | `sandesh.demo@studybuddy.local` | `DEMO_STUDENT1_PASSWORD` |
| Student 2 | `aiman_demo` | `aiman.demo@studybuddy.local` | `DEMO_STUDENT2_PASSWORD` |

## Automated Testing (`pytest`)
```powershell
.\.venv\Scripts\python.exe -m pytest --cov=auth --cov=services --cov=repositories --cov-report=term-missing
```
* **Latest local run:** `73 passed, 1 warning in 20.00s` (67 unit + 6 integration tests), **80% coverage** (`1,087` statements, `215` missed).
* **Warning note:** Expected `InsecureKeyLengthWarning` from a deliberate 41-byte `HS512` forgery test in `test_tampered_and_wrong_secret_tokens_are_rejected` (app uses `HS256`).

## GitHub Actions CI Evidence
Workflow: `.github/workflows/ci.yml` (`Study Buddy CI`, runs on `push` and `pull_request` with isolated `:memory:` DB and test-only `JWT_SECRET`).

| Run ID | Scenario | Result | Link |
| :--- | :--- | :--- | :--- |
| `51413978520` | Push to `main` (commit `95b41ea`) | Passed | https://github.com/Sandesh-mak/Study-buddy/actions/runs/51413978520 |
| `51417296707` | PR `ci-fail-demo` (intentional failure) | Failed (Expected) | https://github.com/Sandesh-mak/Study-buddy/actions/runs/51417296707 |
| `51418085157` | PR `ci-fail-demo` (demo test removed) | Passed | https://github.com/Sandesh-mak/Study-buddy/actions/runs/51418085157 |

## Documentation
* [`docs/SRS/SRS.md`](docs/SRS/SRS.md) — SRS (`v1.2`)
* [`docs/SDS/SDS.md`](docs/SDS/SDS.md) — SDS (`v1.1`)
* [`docs/STS/STS.md`](docs/STS/STS.md) — STS (`v1.1` — `15/15` Passed)
* [`PROJECT_STATUS.md`](PROJECT_STATUS.md) — Stage tracker