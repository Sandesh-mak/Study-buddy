# Software Design Specification (SDS)
## Study Buddy — Multi-User Academic Workload Planning Application

**Document Version:** 1.0  
**Date:** December 21, 2026  
**Prepared By:** Sandesh Makhija, Om Sagar, Aiman Bhatti  
**Course:** Software Engineering Semester Project  
**Reference Baseline:** SRS v1.1 (`docs/SRS/SRS.md`)  
**Status:** Draft for Stage 4 Review  

### Revision History

| Version | Date | Author(s) | Description of Changes |
| :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-21 | Sandesh Makhija, Om Sagar, Aiman Bhatti | Initial complete SDS aligned with SRS v1.1, approved Option A architecture, and instructor SDS TOC. |
| 1.1 | 2026-12-24 | Sandesh Makhija, Om Sagar, Aiman Bhatti | Synced SDS with SRS v1.2: added bidirectional prerequisite reopen guard (`can_reopen_task`), updated `Sign Out` label, and aligned FR-11 module references. |

---

### Table of Contents
*Note: Page numbers will be auto-generated upon final PDF/DOCX export.*

1. **Introduction**
   - 1.1 Purpose of this Document
   - 1.2 Scope of the Development Project
2. **General Constraints**
   - 2.1 Hardware Environment
   - 2.2 Software Environment
   - 2.3 Interface Requirements
   - 2.4 External Data Representation
   - 2.5 Performance Requirements
   - 2.6 Network Requirements
   - 2.7 Operational Constraints
3. **Data Design**
   - 3.1 Database Structure
   - 3.2 Entity Relationships
   - 3.3 Data Dictionary
   - 3.4 Database Constraints and Seed Data Strategy
4. **Program Structure (Study Buddy)**
   - 4.1 Architectural Model
   - 4.2 Presentation Tier (Frontend)
   - 4.3 Application Tier (Backend Services)
   - 4.4 Data Tier (Storage)
5. **Major Components**
   - 5.1 Frontend (UI/UX)
   - 5.2 Backend (Processing & Service Interfaces)
   - 5.3 Database Storage
   - 5.4 Authentication, Authorization, and Data-Ownership Design
   - 5.5 Other Major Modules and Key Algorithms
6. **Diagrams**
   - 6.1 System Architecture Diagram
   - 6.2 Use Case Diagram
   - 6.3 Class Diagram
   - 6.4 Sequence Diagram — Authentication & JWT-Protected Access
   - 6.5 Sequence Diagram — Dependency Check & Schedule Generation
   - 6.6 Activity Diagram — Heuristic Study Schedule Generation
   - 6.7 Entity Relationship Diagram (ERD)
   - 6.8 Level 1 Data Flow Diagram (DFD)
   - 6.9 Deployment Diagram (Local Runtime & GitHub Actions CI)
   - 6.10 Design-to-Requirements Traceability Matrix
   - 6.11 Key Design Decisions

---

## 1. Introduction

### 1.1 Purpose of this Document
This Software Design Specification (SDS) translates the approved requirements in **SRS v1.1** into a concrete architectural, database, security, algorithmic, and modular blueprint for **Study Buddy**. It guides implementation across database creation, backend services, Streamlit dashboards, automated testing, and Continuous Integration (CI).

### 1.2 Scope of the Development Project
Study Buddy is a locally executable, multi-user academic workload planning application built using a **Layered Python Monolith** (**Option A**). The design covers:
* SQLite relational storage with foreign-key integrity and composite ownership constraints.
* Salted `bcrypt` password hashing, HS256-signed JSON Web Token (JWT) authentication, role-based access control (`student`, `admin`), and strict per-user data isolation (`NFR-08`).
* Modular business services for course/task CRUD, `U/I/E` priority calculation, workload capacity analysis, conflict detection, dependency graph validation (DFS cycle detection), heuristic schedule generation, and dynamic progress analytics.
* Multi-page Streamlit dashboards for Authentication, Student workflows, and privacy-preserving Administrator oversight.
* Automated isolated `pytest` testing and a GitHub Actions CI workflow.

Out-of-scope items from SRS Section 1.4 (cloud deployment, CI/CD deployment pipelines, third-party APIs, AI/ML models, and native mobile apps) are excluded from this design.

---

## 2. General Constraints

### 2.1 Hardware Environment
* Standard local personal computer (Windows 10/11, macOS, or Linux).
* Minimum recommended: dual-core CPU, 4 GB RAM, 500 MB free disk space for Python virtual environment, packages, and local SQLite storage.
* No specialized peripherals or GPU hardware are required.

### 2.2 Software Environment
* **Runtime:** Python 3.11+ (verify prebuilt wheel availability if running newer Python releases during virtual environment setup).
* **UI Framework:** `streamlit` (multi-page app executing in a local desktop browser).
* **Security & Config:** `PyJWT`, `bcrypt`, `python-dotenv`.
* **Database Engine:** Built-in Python `sqlite3` (SQLite 3.x with `PRAGMA foreign_keys = ON`).
* **Testing & CI:** `pytest`, `pytest-cov`, GitHub Actions (`ubuntu-latest`).
* **Version Control:** Git & GitHub.

### 2.3 Interface Requirements
* **User Interface:** Browser-based Streamlit interface served locally (`http://localhost:8501`) with role-scoped navigation and explicit loading, empty, success, and error states.
* **Internal Service Interface:** Presentation pages communicate strictly through Python service functions returning structured dataclasses/dictionaries and raising typed application exceptions (`ValidationError`, `AuthenticationError`, `AuthorizationError`, `NotFoundError`, `ConflictError`). Direct SQL calls inside `ui/` are prohibited (`NFR-02`).
* **Database Interface:** Parameterized SQL queries (`?` placeholders) encapsulated exclusively inside `repositories/`.

### 2.4 External Data Representation
* **Dates:** ISO-8601 date strings (`YYYY-MM-DD`) in SQLite `TEXT` columns; converted to Python `datetime.date` objects inside services.
* **Timestamps:** ISO-8601 UTC strings (`YYYY-MM-DDTHH:MM:SSZ`) for audit columns (`created_at`, `updated_at`, `generated_at`).
* **Numeric Units:** Study effort, remaining effort, daily available hours, and session lengths stored as `REAL` representing hours; priority scores stored as `REAL` rounded to 2 decimal places (`0.00–100.00`).
* **JWT Payload:** JSON encoded per RFC 7519 using Base64URL and signed with HS256.

### 2.5 Performance Requirements
* Priority recalculation, workload analysis, conflict detection, and schedule generation for typical student datasets (up to 200 tasks per user) are targeted to complete in under **1 second** on standard local hardware.
* SQLite indexes on foreign keys, `user_id`, `status`, and `deadline` minimize query latency.

### 2.6 Network Requirements
* **Runtime:** Localhost-only loopback HTTP traffic between browser and local Streamlit process (`127.0.0.1:8501` / `localhost:8501`). No external internet connection or third-party API is required at runtime.
* **Development / CI:** Internet access is used only to install Python packages and execute GitHub Actions workflows.

### 2.7 Operational Constraints
* **Secrets Management:** `JWT_SECRET` is loaded exclusively from environment variables (`.env` locally, test-only secret via workflow config in GitHub Actions); no hardcoded secrets may be committed.
* **Database Separation:** Automated tests must always bind to an isolated SQLite database (`:memory:` or a temporary `tmp_path` file) so the demonstration database (`database/data/study_buddy.db`) is never modified.
* **Layer Discipline:** Streamlit session state holds only display preferences and the JWT token; authorization and ownership checks are re-verified in the service layer on every protected action.

---

## 3. Data Design

### 3.1 Database Structure
Study Buddy uses a normalized relational SQLite 3 database (`study_buddy.db`) with foreign-key enforcement enabled on every connection (`PRAGMA foreign_keys = ON`). The schema comprises **seven tables**:
1. `users` — Accounts, hashed credentials, role, active status, and preferred study-session length.
2. `courses` — User-owned academic courses.
3. `tasks` — User-owned academic tasks linked to a course, carrying priority, effort, deadline, and status.
4. `task_dependencies` — Directed prerequisite links between tasks belonging to the same user.
5. `study_availability` — Per-user daily study hour capacity mapped across weekdays (`0 = Monday` to `6 = Sunday`).
6. `schedule_allocations` — Latest generated study-block allocations per user and date.
7. `schedule_unschedulable` — Explicitly reported tasks (with reason) that could not be scheduled before their deadline in the latest schedule run.

### 3.2 Entity Relationships
* **`users` (1) -> (N) `courses`:** Each course belongs to exactly one user (`ON DELETE CASCADE`).
* **`users` (1) -> (N) `tasks`:** Each task belongs to exactly one user (`ON DELETE CASCADE`).
* **`courses` (1) -> (N) `tasks`:** Each task belongs to one course owned by the **same** user (enforced by composite foreign key `(course_id, user_id)`).
* **`tasks` (N) <-> (N) `tasks` via `task_dependencies`:** A task may depend on zero or more prerequisite tasks, and a task may be a prerequisite for multiple dependent tasks. Both endpoints share the same `user_id` via composite foreign keys.
* **`users` (1) -> (N) `study_availability`:** Each user holds up to 7 weekday capacity records (unique on `(user_id, day_of_week)`).
* **`users` (1) -> (N) `schedule_allocations` / `schedule_unschedulable`:** Each schedule run replaces the user's prior schedule snapshot cleanly inside a single transaction.

### 3.3 Data Dictionary

#### Table 1: `users`

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PK AUTOINCREMENT` | Unique user identifier (`sub` claim in JWT). |
| `username` | `TEXT` | `NOT NULL UNIQUE` | Unique lowercase username. |
| `email` | `TEXT` | `NOT NULL UNIQUE` | Unique lowercase email address. |
| `password_hash` | `TEXT` | `NOT NULL` | Salted `bcrypt` password hash (never plaintext). |
| `role` | `TEXT` | `NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'admin'))` | Authorization role. |
| `is_active` | `INTEGER` | `NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))` | Account active flag; `0` blocks login and token usage. |
| `preferred_session_hours` | `REAL` | `NOT NULL DEFAULT 1.5 CHECK (preferred_session_hours BETWEEN 0.5 AND 3.0)` | Preferred study block duration in hours (`FR-05`). |
| `created_at` | `TEXT` | `NOT NULL` | ISO-8601 UTC creation timestamp. |
| `updated_at` | `TEXT` | `NOT NULL` | ISO-8601 UTC last update timestamp. |

#### Table 2: `courses`

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PK AUTOINCREMENT` | Unique course identifier. |
| `user_id` | `INTEGER` | `NOT NULL FK -> users(id) ON DELETE CASCADE` | Owning user ID. |
| `course_code` | `TEXT` | `NOT NULL` | Short course code (e.g., `SE-301`). |
| `course_name` | `TEXT` | `NOT NULL` | Full course title. |
| `created_at` | `TEXT` | `NOT NULL` | ISO-8601 UTC creation timestamp. |
| *Table Constraints* | — | `UNIQUE (user_id, course_code)`, `UNIQUE (id, user_id)` | Prevents duplicate codes per user; enables composite ownership FK. |

#### Table 3: `tasks`

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PK AUTOINCREMENT` | Unique task identifier. |
| `user_id` | `INTEGER` | `NOT NULL FK -> users(id) ON DELETE CASCADE` | Owning user ID. |
| `course_id` | `INTEGER` | `NOT NULL` | Course identifier (`FK (course_id, user_id) -> courses(id, user_id)`). |
| `title` | `TEXT` | `NOT NULL` | Descriptive task title. |
| `deadline` | `TEXT` | `NOT NULL` | ISO-8601 due date (`YYYY-MM-DD`). |
| `importance` | `INTEGER` | `NOT NULL CHECK (importance BETWEEN 1 AND 5)` | User-assigned importance (`I`). |
| `estimated_effort` | `REAL` | `NOT NULL CHECK (estimated_effort > 0)` | Original estimated hours (`E`). |
| `remaining_effort` | `REAL` | `NOT NULL CHECK (remaining_effort >= 0)` | Unfinished hours (`0.0` when `Completed`; `<= estimated_effort`). |
| `status` | `TEXT` | `NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'In Progress', 'Completed'))` | Task lifecycle state. |
| `priority_score` | `REAL` | `NOT NULL DEFAULT 0.0 CHECK (priority_score BETWEEN 0 AND 100)` | Persisted calculated score (`FR-02`). |
| `created_at` | `TEXT` | `NOT NULL` | ISO-8601 UTC creation timestamp. |
| `updated_at` | `TEXT` | `NOT NULL` | ISO-8601 UTC last update timestamp. |
| *Table Constraints* | — | `UNIQUE (id, user_id)`, `CHECK (remaining_effort <= estimated_effort)` | Guarantees composite FK integrity for dependencies and schedules. |

#### Table 4: `task_dependencies`

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `task_id` | `INTEGER` | `NOT NULL` | Dependent task ID. |
| `prerequisite_task_id` | `INTEGER` | `NOT NULL` | Prerequisite task ID that must finish first. |
| `user_id` | `INTEGER` | `NOT NULL` | Owning user ID. |
| *Table Constraints* | — | `PRIMARY KEY (task_id, prerequisite_task_id)`, `CHECK (task_id != prerequisite_task_id)`, composite FKs to `tasks(id, user_id)` | Blocks self-dependencies and cross-user links at DB level. |

#### Table 5: `study_availability`

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PK AUTOINCREMENT` | Unique row identifier. |
| `user_id` | `INTEGER` | `NOT NULL FK -> users(id) ON DELETE CASCADE` | Owning user ID. |
| `day_of_week` | `INTEGER` | `NOT NULL CHECK (day_of_week BETWEEN 0 AND 6)` | `0 = Monday` … `6 = Sunday`. |
| `available_hours` | `REAL` | `NOT NULL CHECK (available_hours BETWEEN 0 AND 24)` | Study capacity in hours for that weekday. |
| *Table Constraints* | — | `UNIQUE (user_id, day_of_week)` | One capacity rule per weekday per user. |

#### Table 6: `schedule_allocations`

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PK AUTOINCREMENT` | Unique allocation identifier. |
| `user_id` | `INTEGER` | `NOT NULL FK -> users(id) ON DELETE CASCADE` | Owning user ID. |
| `task_id` | `INTEGER` | `NOT NULL` | Scheduled task (`FK (task_id, user_id) -> tasks(id, user_id)`). |
| `study_date` | `TEXT` | `NOT NULL` | Assigned study date (`YYYY-MM-DD`). |
| `session_index` | `INTEGER` | `NOT NULL CHECK (session_index >= 1)` | Sequential block index within the day. |
| `allocated_hours` | `REAL` | `NOT NULL CHECK (allocated_hours > 0)` | Duration allocated to this block. |
| `generated_at` | `TEXT` | `NOT NULL` | ISO-8601 UTC schedule generation timestamp. |

#### Table 7: `schedule_unschedulable`

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PK AUTOINCREMENT` | Unique record identifier. |
| `user_id` | `INTEGER` | `NOT NULL FK -> users(id) ON DELETE CASCADE` | Owning user ID. |
| `task_id` | `INTEGER` | `NOT NULL` | Task that could not be fully scheduled (`FK (task_id, user_id) -> tasks(id, user_id)`). |
| `remaining_unscheduled_hours` | `REAL` | `NOT NULL CHECK (remaining_unscheduled_hours > 0)` | Hours left unallocated after the schedule run. |
| `reason` | `TEXT` | `NOT NULL` | Human-readable explanation (e.g., overdue, insufficient capacity, blocked prerequisite). |
| `generated_at` | `TEXT` | `NOT NULL` | ISO-8601 UTC generation timestamp. |

### 3.4 Database Constraints and Seed Data Strategy
* **Indexes:** `idx_courses_user(user_id)`, `idx_tasks_user_status(user_id, status)`, `idx_tasks_user_deadline(user_id, deadline)`, `idx_tasks_course(course_id)`, `idx_deps_prereq(prerequisite_task_id)`, `idx_sched_user_date(user_id, study_date)`.
* **Referential Integrity:** Every SQLite connection runs `PRAGMA foreign_keys = ON;`.
* **Atomic Writes:** Multi-step mutations (schedule replacement, seed loading, dependency link insertion) execute inside explicit SQLite transactions (`with conn:`).
* **Demonstration Seed Script (`database/seed.py`):**
  * Idempotent (safe to re-run without duplicating accounts).
  * Creates **2 demo student accounts** (each with **6–7 distinct realistic university courses**, **8–12 randomized tasks per course** using a fixed random seed for reproducibility, sample prerequisite chains, and varied weekday availability) plus **1 demo administrator account**.
  * Demo credentials are documented strictly as local-only demo logins in `README.md`; passwords are hashed via `bcrypt` during seeding and never stored in plaintext.
  * When `ENABLE_DEMO_SEED=false` or during `pytest` runs, seeding is skipped automatically.

---

## 4. Program Structure (Study Buddy)

### 4.1 Architectural Model
Study Buddy follows **Option A — Layered Python Monolith**, maintaining strict downward dependencies:
`Presentation Tier (ui/)` -> `Auth & Authorization Tier (auth/)` + `Application Tier (services/)` -> `Data Tier (repositories/ & database/)`.

No upper layer may skip its immediate lower layer to touch SQLite directly.

### 4.2 Presentation Tier (Frontend)
* Located under `ui/` using Streamlit's multi-page architecture.
* Responsible strictly for rendering views, collecting user inputs, displaying validation/error alerts, and holding the active JWT inside `st.session_state`.
* Pages: `app.py` (entry & auth gate), `ui/pages/login_register.py`, `ui/pages/student_overview.py`, `ui/pages/courses_tasks.py`, `ui/pages/dependencies.py`, `ui/pages/availability_schedule.py`, and `ui/pages/admin_dashboard.py`.

### 4.3 Application Tier (Backend Services)
* Split between `auth/` (security boundary) and `services/` (business logic).
* Every protected service method receives `token: str` as its first parameter, validates signature/expiry/active user/role via `auth/authorization.py`, enforces business rules, and forwards the verified `user_id` to repositories.

### 4.4 Data Tier (Storage)
* Located under `database/` (connection factory, schema initialization, seed generator) and `repositories/` (SQL CRUD modules).
* All repository reads/updates/deletes on student-owned tables require `user_id` in the SQL `WHERE` clause so cross-user access is structurally blocked even if a caller passes another user's record ID.

---

## 5. Major Components

### 5.1 Frontend (UI/UX)
* **`ui/components/session_manager.py`:** Initializes session keys (`jwt_token`, `user_role`, `username`), executes explicit logout (`FR-11`) by deleting all auth keys and triggering `st.rerun()`, and wraps service calls so `AuthenticationError` clears stale session state and prompts re-authentication.
* **`ui/components/ui_helpers.py`:** Reusable metric KPI cards, color-coded priority/conflict badges, consistent empty/loading/error banners, and client-side form hints (server-side validation remains authoritative).
* **Navigation Guard:** Unauthenticated sessions see only Login/Register; `student` role sees Student workflow pages; `admin` role sees only the Administrator Dashboard.

### 5.2 Backend (Processing & Service Interfaces)

**Table 2: Backend Module Interfaces**

| Module | Public Service Methods (Summary) | Responsibility | Linked Req(s) |
| :--- | :--- | :--- | :--- |
| `auth/auth_service.py` | `register_student(...)`, `login(identifier, password)`, `logout_notice()` | Input validation, duplicate prevention, `bcrypt` hashing/verify, JWT issuance. | FR-08, FR-09, FR-11 |
| `auth/jwt_handler.py` | `create_access_token(user_id, role)`, `decode_and_verify_token(token)` | HS256 JWT creation and strict validation (`sub`, `role`, `iat`, `exp`). | FR-09 |
| `auth/authorization.py` | `require_auth(token, user_repo)`, `require_role(token, allowed_roles, user_repo)` | Verifies token, confirms account `is_active == 1`, checks RBAC role. | FR-09, FR-10, NFR-08 |
| `services/course_service.py` | `create_course`, `list_courses`, `update_course`, `delete_course` | Course CRUD scoped to verified `user_id`. | FR-01 |
| `services/task_service.py` | `create_task`, `list_tasks`, `update_task`, `delete_task`, `update_status` | Task CRUD, priority recalculation, dependency completion guard. | FR-01, FR-02, FR-06 |
| `services/priority_service.py` | `calculate_urgency`, `calculate_priority`, `rank_tasks` | Stateless `U/I/E` formula and strict range validation. | FR-02 |
| `services/workload_service.py` | `set_availability`, `get_availability`, `analyze_day`, `analyze_week` | Daily/weekly effort totals vs. capacity; overload flagging. | FR-03 |
| `services/dependency_service.py` | `add_dependency`, `remove_dependency`, `get_prerequisites`, `can_complete_task`, `can_reopen_task` | Self-link blocking, DFS cycle check, prerequisite completion check. | FR-06 |
| `services/conflict_service.py` | `detect_conflicts(token, reference_date)` | Detects all 4 conflict categories (`FR-04.1`–`FR-04.4`). | FR-04 |
| `services/scheduler_service.py` | `generate_schedule(token, start_date, horizon_days)`, `get_latest_schedule(token)` | Heuristic schedule allocation + explicit unschedulable report. | FR-05 |
| `services/analytics_service.py` | `get_student_metrics(token, reference_date)`, `get_course_breakdown(token)` | Live completion %, overdue count, remaining hours. | FR-07 |
| `services/admin_service.py` | `get_system_summary(token)`, `list_accounts(token)`, `set_account_active(token, target_id, active)`, `set_account_role(token, target_id, role)` | Admin-only aggregate stats & account controls (no private student coursework). | FR-10, NFR-08 |

### 5.3 Database Storage
* **`database/connection.py`:** Creates connections with `sqlite3.Row` factory and `PRAGMA foreign_keys = ON;`. Supports runtime DB path from `.env` (`DATABASE_PATH`) and injected isolated paths (`:memory:` or temp path) for `pytest`.
* **`database/schema.py`:** Idempotent `CREATE TABLE IF NOT EXISTS` DDL and index creation.
* **`repositories/`:** `user_repo.py`, `course_repo.py`, `task_repo.py`, `dependency_repo.py`, `availability_repo.py`, `schedule_repo.py`. Every query uses parameterized `?` bindings and explicit `user_id` scoping on user-owned entities.

### 5.4 Authentication, Authorization, and Data-Ownership Design
1. **Password Hashing:** `bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())`; verification via constant-time `bcrypt.checkpw(...)`. Passwords shorter than 8 characters are rejected on registration.
2. **JWT Token Structure:**
   * Header: `{"alg": "HS256", "typ": "JWT"}`
   * Payload Claims: `sub` (stringified `user_id`), `role` (`"student"` or `"admin"`), `iat` (UTC epoch), `exp` (`iat + JWT_EXPIRY_MINUTES * 60`, default 60 min).
   * Validation enforces `algorithms=["HS256"]`, signature match against `JWT_SECRET`, and required claims. Missing, empty, malformed, expired, and invalid-signature tokens raise `AuthenticationError`.
3. **RBAC & Active-Account Check:** `require_role` validates the JWT and verifies `user.is_active == 1` and `user.role` in `allowed_roles` from the database.
4. **Data Ownership Enforcement (`NFR-08`):**
   * `Student` services never accept an arbitrary `user_id` parameter from the UI; they extract `auth_ctx.user_id` strictly from the verified JWT.
   * Repository queries include `AND user_id = ?`.
   * `Admin` service methods query **only** `users` metadata and `COUNT(*)` aggregates; they never query student coursework tables.

### 5.5 Other Major Modules and Key Algorithms

#### Algorithm 1: Smart Priority Calculation (`priority_service.py` — `FR-02`)
1. Validate: `importance` integer in `[1, 5]`; `estimated_effort > 0`; valid `deadline`.
2. `days_remaining = (deadline - reference_date).days`.
3. Urgency `U`: `< 0 -> 100.0`, `0 -> 95.0`, `1–2 -> 85.0`, `3–5 -> 65.0`, `6–10 -> 45.0`, `> 10 -> 20.0`.
4. `I_norm = (importance / 5.0) * 100.0`, `E_norm = min(estimated_effort / 20.0, 1.0) * 100.0`.
5. `priority_score = round((0.50 * U) + (0.35 * I_norm) + (0.15 * E_norm), 2)`.

#### Algorithm 2: Workload Analysis (`workload_service.py` — `FR-03`)
* Sum `remaining_effort` of pending/in-progress tasks due on each date (and optionally scheduled hours).
* Lookup `available_hours` by `date.weekday()` (default `0.0`).
* Flag `is_overloaded = (planned_hours > available_hours)`.

#### Algorithm 3: Deadline & Conflict Detection (`conflict_service.py` — `FR-04`)
1. Overloaded Day (`FR-04.1`)
2. Deadline Clustering: `>= 3` pending tasks inside a 48-hour window (`FR-04.2`)
3. Insufficient Preparation Time: `remaining_effort > sum(available_hours[today..deadline])` (`FR-04.3`)
4. Dependency Deadline Conflict: incomplete `prereq.deadline > task.deadline` (`FR-04.4`)

#### Algorithm 4: Circular Dependency Detection (`dependency_service.py` — `FR-06`)
* Reject `task_id == prerequisite_task_id`.
* Iterative DFS from `prerequisite_task_id`; if `task_id` is reached, reject with `ConflictError("Circular dependency detected.")`.

#### Algorithm 5: Heuristic Study Schedule Generator (`scheduler_service.py` — `FR-05`)
* Day-by-day greedy allocation over `[start_date .. start_date + horizon_days - 1]`.
* Eligible tasks: `deadline >= day` and all prerequisites `Completed` or fully scheduled prior.
* Sort eligible by `(deadline ASC, -priority_score DESC, id ASC)`.
* Allocate `block = min(preferred_session_hours, remaining_effort, day_capacity)`.
* Record all leftover/overdue/blocked tasks explicitly in `schedule_unschedulable` inside a single SQLite transaction.

---

## 6. Diagrams

### 6.1 System Architecture Diagram

![6.1 System Architecture Diagram](diagrams/01_system_architecture_diagram.png)

<details>
<summary>Mermaid source code</summary>

```mermaid
flowchart TB
    Browser[Local Web Browser] --> UI

    subgraph Presentation ["Presentation Layer (ui/)"]
        UI[Streamlit Multi-Page App]
        SM[Session Manager]
        UI --> SM
    end

    subgraph Security ["Auth & Authorization Layer (auth/)"]
        AS[Auth Service]
        JWT[JWT Handler HS256]
        AZ[Authorization / RBAC Guard]
        AS --> JWT
        AZ --> JWT
    end

    subgraph Business ["Application / Business Services (services/)"]
        CS[Course & Task Services]
        PS[Priority Service U/I/E]
        WS[Workload Service]
        DS[Dependency Service DFS]
        CF[Conflict Service]
        SC[Scheduler Service Heuristic]
        AN[Analytics Service]
        AD[Admin Service Aggregate Only]
    end

    subgraph Data ["Data-Access Layer (repositories/ & database/)"]
        REPOS[Scoped Repositories user_id]
        DB[(SQLite 3 Local DB)]
        REPOS --> DB
    end

    UI --> AS
    UI --> CS & WS & DS & CF & SC & AN & AD
    CS & WS & DS & CF & SC & AN & AD --> AZ
    CS --> PS & DS
    SC --> PS & DS & WS
    CF --> WS & DS
    AS & AZ & CS & WS & DS & CF & SC & AN & AD --> REPOS
```

</details>

### 6.2 Use Case Diagram

![6.2 Use Case Diagram](diagrams/02_use_case_diagram.png)

<details>
<summary>Mermaid source code</summary>

```mermaid
flowchart LR
    Student([Student])
    Admin([Administrator])
    CI([GitHub Actions CI])

    subgraph StudyBuddy ["Study Buddy Application"]
        UC1(Register & Login / Issue JWT)
        UC2(Sign Out / Logout & Clear Session)
        UC3(Manage Courses & Tasks CRUD)
        UC4(View U/I/E Priority Ranking)
        UC5(Set Daily Hours & Session Length)
        UC6(Analyze Workload & Conflicts)
        UC7(Manage Task Dependencies)
        UC8(Generate Study Schedule & View Unschedulable)
        UC9(View Live Progress Analytics)
        UC10(View Aggregate Stats & Manage Accounts)
        UC11(Run Isolated Automated Tests)
    end

    Student --> UC1 & UC2 & UC3 & UC4 & UC5 & UC6 & UC7 & UC8 & UC9
    Admin --> UC1 & UC2 & UC10
    CI --> UC11
```

</details>

### 6.3 Class Diagram

![6.3 Class Diagram](diagrams/03_class_diagram.png)

<details>
<summary>Mermaid source code</summary>

```mermaid
classDiagram
    class AuthContext {
        +int user_id
        +str role
    }
    class JWTHandler {
        -str secret
        -str algorithm
        -int expiry_minutes
        +create_access_token(user_id, role) str
        +decode_and_verify_token(token) dict
    }
    class AuthService {
        -UserRepository user_repo
        -JWTHandler jwt_handler
        +register_student(username, email, password) User
        +login(identifier, password) str
    }
    class AuthorizationGuard {
        -JWTHandler jwt_handler
        -UserRepository user_repo
        +require_auth(token) AuthContext
        +require_role(token, allowed_roles) AuthContext
    }
    class PriorityService {
        +calculate_urgency(deadline, ref_date) float
        +calculate_priority(deadline, importance, effort, ref_date) float
        +rank_tasks(tasks, ref_date) list
    }
    class DependencyService {
        -TaskRepository task_repo
        -DependencyRepository dep_repo
        +add_dependency(token, task_id, prereq_id) None
        +has_cycle(user_id, task_id, prereq_id) bool
        +can_complete_task(user_id, task_id) bool
        +can_reopen_task(user_id, task_id) bool
    }
    class SchedulerService {
        -TaskRepository task_repo
        -AvailabilityRepository avail_repo
        -DependencyRepository dep_repo
        -ScheduleRepository sched_repo
        -PriorityService priority_service
        +generate_schedule(token, start_date, horizon_days) ScheduleResult
    }
    class TaskService {
        -TaskRepository task_repo
        -CourseRepository course_repo
        -PriorityService priority_service
        -DependencyService dep_service
        +create_task(token, payload) Task
        +update_status(token, task_id, new_status) Task
    }
    class AdminService {
        -UserRepository user_repo
        +get_system_summary(token) dict
        +set_account_active(token, target_id, active) None
    }

    AuthService --> JWTHandler
    AuthorizationGuard --> JWTHandler
    TaskService --> AuthorizationGuard
    TaskService --> PriorityService
    TaskService --> DependencyService
    DependencyService --> AuthorizationGuard
    SchedulerService --> AuthorizationGuard
    SchedulerService --> PriorityService
    AdminService --> AuthorizationGuard
```

</details>

### 6.4 Sequence Diagram — Authentication & JWT-Protected Access

![6.4 Sequence Diagram — Authentication & JWT-Protected Access](diagrams/04_sequence_diagram_authentication_jwt_protected_acce.png)

<details>
<summary>Mermaid source code</summary>

```mermaid
sequenceDiagram
    actor User as Student / Admin
    participant UI as Streamlit UI
    participant SM as Session Manager
    participant AS as AuthService
    participant JWT as JWTHandler
    participant AZ as AuthorizationGuard
    participant TS as TaskService
    participant DB as SQLite (Repositories)

    User->>UI: Enter email/username & password
    UI->>AS: login(identifier, password)
    AS->>DB: Find user by identifier
    DB-->>AS: User record (bcrypt hash, is_active, role)
    AS->>AS: bcrypt.checkpw(password, hash)
    alt Invalid credentials or inactive
        AS-->>UI: Raise AuthenticationError
        UI-->>User: Show generic login error
    else Valid credentials
        AS->>JWT: create_access_token(user_id, role)
        JWT-->>AS: Signed HS256 JWT (sub, role, iat, exp)
        AS-->>UI: Return JWT
        UI->>SM: Store token in st.session_state
        UI-->>User: Redirect to role dashboard
    end

    User->>UI: Request protected action (e.g. List Tasks)
    UI->>TS: list_tasks(token)
    TS->>AZ: require_role(token, ["student"])
    AZ->>JWT: decode_and_verify_token(token)
    alt Missing / Expired / Tampered / Invalid role
        JWT-->>AZ: Raise AuthenticationError
        AZ-->>UI: Propagate error
        UI->>SM: Clear session state
        UI-->>User: Prompt re-authentication
    else Valid token & active user
        AZ-->>TS: AuthContext(user_id, role)
        TS->>DB: SELECT * FROM tasks WHERE user_id = ?
        DB-->>TS: Scoped rows only
        TS-->>UI: Return prioritized tasks
        UI-->>User: Render dashboard
    end
```

</details>

### 6.5 Sequence Diagram — Dependency Check & Schedule Generation

![6.5 Sequence Diagram — Dependency Check & Schedule Generation](diagrams/05_sequence_diagram_dependency_check_schedule_generat.png)

<details>
<summary>Mermaid source code</summary>

```mermaid
sequenceDiagram
    actor Student
    participant UI as Streamlit UI
    participant DS as DependencyService
    participant SC as SchedulerService
    participant PS as PriorityService
    participant DB as SQLite

    Student->>UI: Add dependency (Task B depends on Task A)
    UI->>DS: add_dependency(token, B, A)
    DS->>DS: Verify auth, ownership & B != A
    DS->>DB: Load user dependency graph
    DS->>DS: Run DFS from A checking if B is reachable
    alt Cycle detected
        DS-->>UI: Raise ConflictError("Circular dependency detected")
    else Valid DAG edge
        DS->>DB: INSERT INTO task_dependencies
        DS-->>UI: Success
    end

    Student->>UI: Click "Generate Schedule" (14 days)
    UI->>SC: generate_schedule(token, today, 14)
    SC->>DB: Fetch pending tasks, availability, dependencies, session_length
    SC->>PS: Score & sort eligible tasks
    SC->>SC: Run day-by-day greedy capacity allocation
    SC->>DB: Atomic replace schedule_allocations & schedule_unschedulable
    DB-->>SC: Committed
    SC-->>UI: Return allocations + unschedulable report
    UI-->>Student: Display schedule & warnings
```

</details>

### 6.6 Activity Diagram — Heuristic Study Schedule Generation

![6.6 Activity Diagram — Heuristic Study Schedule Generation](diagrams/06_activity_diagram_heuristic_study_schedule_generati.png)

<details>
<summary>Mermaid source code</summary>

```mermaid
flowchart TD
    Start([Start Schedule Generation]) --> Load[Load incomplete tasks, deps, weekday capacities, session length]
    Load --> Score[Compute U/I/E priority score for each task]
    Score --> FlagOverdue[Move overdue tasks deadline < start_date to Unschedulable]
    FlagOverdue --> NextDay{More days in horizon?}
    NextDay -- Yes --> CapCheck{Day capacity > 0?}
    CapCheck -- Yes --> Eligible[Find tasks with deadline >= day and prereqs satisfied]
    Eligible --> HasTask{Any eligible task?}
    HasTask -- Yes --> Pick[Pick earliest deadline, then highest priority score]
    Pick --> Alloc[Allocate min of session_length, remaining_effort, day_capacity]
    Alloc --> Update[Subtract block from task remaining & day capacity]
    Update --> CapCheck
    HasTask -- No --> Advance[Move to next day]
    CapCheck -- No --> Advance
    Advance --> NextDay
    NextDay -- No --> Leftover[Record remaining tasks > 0 in Unschedulable with reason]
    Leftover --> Save[Save allocations & unschedulable in SQLite transaction]
    Save --> End([Return ScheduleResult])
```

</details>

### 6.7 Entity Relationship Diagram (ERD)

![6.7 Entity Relationship Diagram (ERD)](diagrams/07_entity_relationship_diagram_erd.png)

<details>
<summary>Mermaid source code</summary>

```mermaid
erDiagram
    USERS ||--o{ COURSES : owns
    USERS ||--o{ TASKS : owns
    COURSES ||--o{ TASKS : groups
    USERS ||--o{ STUDY_AVAILABILITY : configures
    TASKS ||--o{ TASK_DEPENDENCIES : "dependent task"
    TASKS ||--o{ TASK_DEPENDENCIES : "prerequisite task"
    USERS ||--o{ SCHEDULE_ALLOCATIONS : receives
    TASKS ||--o{ SCHEDULE_ALLOCATIONS : scheduled_in
    USERS ||--o{ SCHEDULE_UNSCHEDULABLE : flagged_for
    TASKS ||--o{ SCHEDULE_UNSCHEDULABLE : reported_as

    USERS {
        integer id PK
        text username "UNIQUE"
        text email "UNIQUE"
        text password_hash
        text role "student|admin"
        integer is_active "0|1"
        real preferred_session_hours
        text created_at
        text updated_at
    }
    COURSES {
        integer id PK
        integer user_id FK
        text course_code
        text course_name
        text created_at
    }
    TASKS {
        integer id PK
        integer user_id FK
        integer course_id FK
        text title
        text deadline
        integer importance
        real estimated_effort
        real remaining_effort
        text status
        real priority_score
        text created_at
        text updated_at
    }
    TASK_DEPENDENCIES {
        integer task_id PK, FK
        integer prerequisite_task_id PK, FK
        integer user_id FK
    }
    STUDY_AVAILABILITY {
        integer id PK
        integer user_id FK
        integer day_of_week
        real available_hours
    }
    SCHEDULE_ALLOCATIONS {
        integer id PK
        integer user_id FK
        integer task_id FK
        text study_date
        integer session_index
        real allocated_hours
        text generated_at
    }
    SCHEDULE_UNSCHEDULABLE {
        integer id PK
        integer user_id FK
        integer task_id FK
        real remaining_unscheduled_hours
        text reason
        text generated_at
    }
```

</details>

### 6.8 Level 1 Data Flow Diagram (DFD)

![6.8 Level 1 Data Flow Diagram (DFD)](diagrams/08_level_1_data_flow_diagram_dfd.png)

<details>
<summary>Mermaid source code</summary>

```mermaid
flowchart LR
    Student([Student])
    Admin([Administrator])

    P1((1.0 Authenticate & Issue JWT))
    P2((2.0 Manage Courses, Tasks & Deps))
    P3((3.0 Priority, Workload & Conflicts))
    P4((4.0 Generate Schedule))
    P5((5.0 Analytics & Admin Summary))

    D1[(Users)]
    D2[(Courses & Tasks)]
    D3[(Dependencies)]
    D4[(Availability)]
    D5[(Schedules)]

    Student -->|Credentials| P1
    Admin -->|Credentials| P1
    P1 -->|Read/Write| D1
    P1 -->|Signed JWT| Student
    P1 -->|Signed JWT| Admin

    Student -->|CRUD + JWT| P2
    P2 -->|Scoped R/W| D2 & D3
    P2 -->|Scores| P3

    Student -->|Target Day/Week| P3
    D2 & D3 & D4 --> P3
    P3 -->|Priority & Warnings| Student

    Student -->|Run Horizon| P4
    D1 & D2 & D3 & D4 --> P4
    P4 -->|Write Snapshot| D5
    P4 -->|Schedule + Unschedulable| Student

    D2 --> P5
    D1 --> P5
    P5 -->|Student KPIs| Student
    P5 -->|Aggregate Stats Only| Admin
```

</details>

### 6.9 Deployment Diagram (Local Runtime & GitHub Actions CI)

![6.9 Deployment Diagram (Local Runtime & GitHub Actions CI)](diagrams/09_deployment_diagram_local_runtime_github_actions_ci.png)

<details>
<summary>Mermaid source code</summary>

```mermaid
flowchart TB
    subgraph LocalPC ["Student Local Computer (Windows/macOS/Linux)"]
        Browser[Web Browser localhost:8501]
        subgraph Venv ["Python Virtual Environment (.venv)"]
            App[Study Buddy App: ui/ auth/ services/ repositories/]
            EnvFile[.env Local JWT_SECRET & DB Path]
        end
        DemoDB[(database/data/study_buddy.db)]
        Browser <--> App
        EnvFile --> App
        App <--> DemoDB
    end

    subgraph GitHub ["GitHub Cloud (Source Control & CI Only)"]
        Repo[Git Repository main / PR branches]
        subgraph Runner ["GitHub Actions Runner (ubuntu-latest)"]
            Pytest[pytest Automated Suite]
            CISecret[Workflow Env: Test-only JWT_SECRET]
            MemDB[(Isolated SQLite :memory: / tmp DB)]
            CISecret --> Pytest
            Pytest <--> MemDB
        end
        Repo -->|push / pull_request| Runner
    end
```

</details>

### 6.10 Design-to-Requirements Traceability Matrix

**Table 3: SRS-to-SDS Traceability Matrix**

| Req ID | SRS Requirement | SDS Component(s) | Database Table(s) | Source Module(s) |
| :--- | :--- | :--- | :--- | :--- |
| **FR-01** | Task & Course Management | CourseService, TaskService | `courses`, `tasks` | `services/course_service.py`, `services/task_service.py`, `repositories/` |
| **FR-02** | Smart Priority Management | PriorityService (Alg. 1) | `tasks.priority_score` | `services/priority_service.py` |
| **FR-03** | Workload Analysis | WorkloadService (Alg. 2) | `study_availability`, `tasks` | `services/workload_service.py`, `repositories/availability_repo.py` |
| **FR-04** | Deadline & Conflict Detection | ConflictService (Alg. 3) | `tasks`, `task_dependencies`, `study_availability` | `services/conflict_service.py` |
| **FR-05** | Study Schedule Generation | SchedulerService (Alg. 5) | `schedule_allocations`, `schedule_unschedulable` | `services/scheduler_service.py`, `repositories/schedule_repo.py` |
| **FR-06** | Task Dependencies | DependencyService (Alg. 4) | `task_dependencies`, `tasks` | `services/dependency_service.py`, `repositories/dependency_repo.py` |
| **FR-07** | Progress Analytics | AnalyticsService | `tasks`, `courses` | `services/analytics_service.py` |
| **FR-08** | Account Registration & Login | AuthService (`bcrypt`) | `users` | `auth/auth_service.py`, `repositories/user_repo.py` |
| **FR-09** | JWT Authentication | JWTHandler, AuthorizationGuard | `users` | `auth/jwt_handler.py`, `auth/authorization.py` |
| **FR-10** | Multiple Streamlit Dashboards | Multi-page UI + AdminService | `users` (Admin aggregates only) | `ui/pages/*`, `services/admin_service.py` |
| **FR-11** | Sign Out / Logout & Session Handling | SessionManager | — | `auth/auth_service.py`, `ui/components/session_manager.py` |
| **NFR-08** | Privacy & Data Isolation | Composite FKs + `user_id` scoping + Admin isolation | All owned tables | `auth/authorization.py`, `repositories/*`, `services/admin_service.py` |

### 6.11 Key Design Decisions
1. **Option A Layered Monolith over Separate API Server:** Reduces deployment friction on a student's local computer and keeps `pytest` integration tests direct, while still enforcing strict UI/Auth/Service/Repository boundaries.
2. **Composite Foreign Keys `(entity_id, user_id)`:** Enforces tenant/user isolation inside SQLite itself, providing defense-in-depth alongside service-layer ownership checks (`NFR-08`).
3. **Persisted `priority_score` Column:** Ensures priority scores computed during task creation/update are persisted and verifiable directly from the database (supporting integration testing), while `rank_tasks` refreshes urgency against the current date during active viewing.
4. **Weekday Capacity Template (`day_of_week 0–6`):** Keeps availability entry quick and predictable for students while supporting arbitrary daily and weekly horizon queries without complex calendar overrides.
5. **Explicit Unschedulable Persistence:** Persisting `schedule_unschedulable` rows ensures unscheduled tasks and reasons remain visible across page reloads instead of being dropped silently (`FR-05.4`).
