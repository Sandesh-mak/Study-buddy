# Software Requirements Specification (SRS)
## Study Buddy — Multi-User Academic Workload Planning Application

**Document Version:** 1.1  
**Date:** December 21, 2026  
**Prepared By:** Sandesh Makhija, Om Sagar, Aiman Bhatti  
**Course:** Software Engineering Semester Project  
**Status:** Approved Baseline (Stage 2 Complete)  

### Revision History

| Version | Date | Author(s) | Description of Changes |
| :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-21 | Sandesh Makhija, Om Sagar, Aiman Bhatti | Initial complete SRS aligned with approved project scope and reference TOC structure. |
| 1.1 | 2026-12-21 | Sandesh Makhija, Om Sagar, Aiman Bhatti | Added Table 4 (User Stories US-01 through US-10) in Appendix B to fulfill rubric deliverables completely. |
| 1.2 | 2026-12-24 | Sandesh Makhija & Team | Synced bidirectional BR-01 / FR-06.2 reopen guard, UI Sign Out label, and automated test status (73/73 tests, 80% coverage, CI live). |

---

### Table of Contents
*Note: Page numbers will be auto-generated upon final PDF/DOCX export.*

1. **Introduction**
   - 1.1 Purpose
   - Scope Overview
   - 1.2 Document Conventions
   - 1.3 Reading Suggestions and Intended Audience
   - 1.4 Product Scope
   - 1.5 References
2. **Overall Description**
   - 2.1 Product Perspective
   - 2.2 Product Functions
   - 2.3 Different User Characteristics and Segments
   - 2.4 Operating Environment
   - 2.5 Design and Implementation Constraints
   - 2.6 User Documentation
   - 2.7 Assumptions and Dependencies
3. **External Interface Requirements**
   - 3.1 User Interfaces
   - 3.2 Hardware Interfaces
   - 3.3 Software Interfaces
   - 3.4 Communication Interfaces
4. **System Features**
   - 4.1 Task and Course Management (FR-01)
   - 4.2 Smart Priority Management (FR-02)
   - 4.3 Workload Analysis (FR-03)
   - 4.4 Deadline and Conflict Detection (FR-04)
   - 4.5 Study Schedule Generation (FR-05)
   - 4.6 Task Dependencies (FR-06)
   - 4.7 Progress Analytics (FR-07)
   - 4.8 Account Registration and Login (FR-08)
   - 4.9 JWT Authentication (FR-09)
   - 4.10 Multiple Streamlit Dashboards (FR-10)
   - 4.11 Logout and Session Handling (FR-11)
5. **Other Nonfunctional Requirements**
   - 5.1 Performance Requirements
   - 5.2 Safety Requirements
   - 5.3 Security Requirements
   - 5.4 Software Quality Attributes
   - 5.5 Business Rules
6. **Other Requirements**
   - Appendix A: Glossary
   - Appendix B: Analysis Models
   - Appendix C: Future Enhancements

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the complete functional, non-functional, interface, security, and data-isolation requirements for **Study Buddy**, a local multi-user academic workload planning application. It serves as the authoritative baseline for system design (SDS), implementation, automated testing (STS), and academic evaluation.

#### Scope Overview
Study Buddy enables university students to manage courses, academic tasks, prerequisites, daily study availability, and preferred study-session lengths. Rather than acting as a passive to-do list, the system computes weighted priority scores, analyzes daily and weekly workload against available capacity, detects deadline and dependency conflicts, generates heuristic-based study schedules, and presents live progress analytics. All operations are protected by password hashing, signed JSON Web Tokens (JWT), role-based access control, and strict per-user data isolation.

### 1.2 Document Conventions
* **Requirement Identifiers:** Functional requirements use `FR-XX` (e.g., `FR-01`), sub-requirements use `FR-XX.Y`, and non-functional requirements use `NFR-XX` (e.g., `NFR-01`).
* **Priority Levels:** **High** (mandatory for core functionality), **Medium** (important supporting feature), **Low** (optional enhancement).
* **Normative Keywords:** *Shall* indicates a mandatory requirement; *Should* indicates a recommended behavior; *May* indicates an optional capability.

### 1.3 Reading Suggestions and Intended Audience
* **Course Instructor / Evaluator:** Review Sections 1, 2, 4, 5, and Appendix B to verify academic rigor, requirement completeness, and traceability.
* **Development Team (Frontend, Backend, Database):** Use Sections 3, 4, and 5 as the implementation contract for Streamlit dashboards, Python service layers, JWT enforcement, and SQLite persistence.
* **QA / Test Engineers:** Use acceptance criteria in Section 4 and constraints in Section 5 to author unit, integration, and security test cases in the STS.

### 1.4 Product Scope
**In Scope:**
* Local multi-user desktop/browser execution via Streamlit backed by a local SQLite relational database.
* JWT-based authentication, role-based authorization (`Student` and `Administrator`), and strict user-ownership isolation.
* Full CRUD management for courses, tasks, task dependencies, daily study availability, and preferred study-session length.
* Automated priority scoring, workload capacity analysis, conflict detection, heuristic schedule generation, and dynamic progress analytics.
* Pre-seeded demonstration dataset (2 student accounts, each with 6–7 courses and 8–12 tasks per course, plus 1 administrator account) alongside full user data entry.
* Automated unit and integration tests executed via a GitHub Actions Continuous Integration (CI) pipeline using isolated test data.

**Out of Scope:**
* Cloud deployment or Continuous Deployment (CI/CD) pipelines.
* Third-party API integrations (e.g., Google Calendar, LMS sync).
* Advanced AI/ML model training or predictive deep learning.
* Native mobile applications or commercial multi-tenant SaaS hosting.

### 1.5 References
1. IEEE Std 830-1998 / ISO/IEC/IEEE 29148:2018 — *Systems and Software Engineering — Requirements Engineering*.
2. Course Assignment Specification — *Academic Workload Planning Application*.
3. RFC 7519 — *JSON Web Token (JWT)*.
4. Streamlit Documentation — *Multi-page Applications and Session State*.

---

## 2. Overall Description

### 2.1 Product Perspective
Study Buddy is a self-contained, locally executed software system built on a **Layered Python Architecture**:
1. **Presentation Layer:** Multi-page Streamlit application providing authentication views, Student dashboards, and an Administrator dashboard.
2. **Authentication & Authorization Layer:** Password hashing (`bcrypt`), signed JWT generation/verification (`PyJWT`), role checks, and record-ownership enforcement.
3. **Application / Business Services Layer:** Modular Python services for Course/Task management, Priority calculation, Workload analysis, Dependency validation, Conflict detection, Schedule generation, and Analytics.
4. **Data-Access Layer:** Repository classes executing parameterized SQL queries against a local SQLite database with mandatory `user_id` scoping.

### 2.2 Product Functions
* **Account & Session Management:** User registration, login, JWT issuance/validation, and secure logout.
* **Academic Entity Management:** Create, read, update, and delete courses, tasks, dependencies, daily study hours, and preferred study-session lengths.
* **Decision Support & Scheduling:** Compute `U/I/E` priority scores, evaluate daily/weekly workload capacity, flag scheduling/dependency conflicts, and generate capacity-respecting study schedules.
* **Analytics & Administration:** Compute live completion metrics for students; provide administrators with aggregate, privacy-preserving system statistics and account oversight.

### 2.3 Different User Characteristics and Segments

**Table 1: User Roles and Permissions**

| User Segment | Technical Expertise | Primary Responsibilities | Access & Isolation Scope |
| :--- | :--- | :--- | :--- |
| **Student (Primary Actor)** | General computer literacy; no specialist knowledge required | Manage own courses, tasks, dependencies, availability; view priorities, conflicts, schedules, and analytics | Full CRUD on **own** records only; zero visibility into other users' data |
| **Administrator (Optional Role)** | Moderate technical literacy | View aggregate system counts (total users, active accounts) and manage user account status/roles | System-level admin dashboard only; **cannot** view private student tasks, courses, or personal analytics (`NFR-08`) |

### 2.4 Operating Environment
* **Operating System:** Windows 10/11, macOS, or Linux (local execution).
* **Runtime:** Python 3.11 or higher.
* **Database:** Local SQLite 3 database file (isolated in-memory/temp SQLite DB for automated tests).
* **Browser:** Modern desktop web browser (Chrome, Edge, Firefox) accessing local Streamlit server (`http://localhost:8501`).
* **CI Environment:** GitHub Actions (`ubuntu-latest`) running `pytest`.

### 2.5 Design and Implementation Constraints
* **No Plaintext Passwords:** All passwords shall be hashed using `bcrypt` with salt.
* **No Hardcoded Secrets:** JWT signing keys shall be loaded from environment variables (`.env` locally, CI-only test secret in GitHub Actions).
* **Strict Layer Separation:** Streamlit pages shall not execute raw SQL queries or bypass service-layer authorization checks.
* **Test Isolation:** Automated tests shall never read from or mutate the demonstration database.

### 2.6 User Documentation
* `README.md` containing virtual environment setup, dependency installation, `.env` configuration, database seeding instructions, safe demo credentials, and local execution commands.

### 2.7 Assumptions and Dependencies
* **Approved Assumptions:**
  1. Architecture follows **Option A** (Layered Python Monolith with Streamlit UI calling Python Auth/Service layers).
  2. Valid task statuses are `Pending`, `In Progress`, and `Completed`.
  3. Priority calculation uses the approved weighted `U, I, E` model defined in Section 4.2.
  4. Preferred study-session length is configurable per student (default: 1.5 hours; range: 0.5–3.0 hours).
* **Dependencies:** Python standard library (`sqlite3`), `streamlit`, `PyJWT`, `bcrypt`, `python-dotenv`, `pytest`.

---

## 3. External Interface Requirements

### 3.1 User Interfaces
* **Authentication Views:** Dedicated Login and Registration pages with inline validation feedback and clear error messages.
* **Student Dashboard (Multi-Page Streamlit):**
  * *Overview & Analytics:* KPI cards (completed, pending, overdue, remaining hours, completion %) and workload summary.
  * *Courses & Tasks:* Forms and tables for CRUD operations, status updates, and priority-sorted task list.
  * *Dependencies:* Prerequisite selector with real-time cycle/self-dependency rejection messages.
  * *Availability & Schedule:* Daily study-hour configuration, preferred session length setting, conflict alerts, generated study schedule table, and explicit unschedulable task warnings.
* **Administrator Dashboard:** Accessible only to `Administrator` role; displays total user counts and account management controls without exposing student academic records.

### 3.2 Hardware Interfaces
No specialized hardware interfaces are required. Standard personal computer hardware (keyboard, mouse, display) suffices.

### 3.3 Software Interfaces
* **SQLite 3 Engine:** Accessed exclusively via Python's `sqlite3` module within the Repository layer with `PRAGMA foreign_keys = ON`.
* **GitHub Actions CI:** Executes `pytest` automatically on `push` and `pull_request` events using a test-only `JWT_SECRET` environment variable.

### 3.4 Communication Interfaces
* Local HTTP communication between the user's web browser and the local Streamlit server (`localhost:8501`). No external internet APIs are invoked during runtime.

---

## 4. System Features

### 4.1 Task and Course Management (`FR-01`)
* **4.1.1 Description and Priority:** Enables authenticated students to create, view, update, and delete courses and academic tasks. **Priority: High.**
* **4.1.2 Stimulus/Response Sequences:**
  * *Stimulus:* Student submits a new course (name, code) or task (title, course, deadline, importance `1–5`, estimated effort `>0`, status).
  * *Response:* System validates token, ownership, and input fields, persists the record to SQLite, and refreshes the view.
* **4.1.3 User Actions:** Add/edit/delete course; add/edit/delete task; filter tasks by course or status; update task status.
* **4.1.4 Functional Requirements:**
  * `FR-01.1`: The system shall allow CRUD operations on courses (`course_code`, `course_name`) scoped to the authenticated user.
  * `FR-01.2`: The system shall allow CRUD operations on tasks (`title`, `course_id`, `deadline`, `importance`, `estimated_effort`, `status`).
  * `FR-01.3`: The system shall reject invalid inputs (empty title, effort <= 0, importance outside `1–5`, invalid deadline format).
  * *Acceptance Criteria:* Created courses/tasks persist across reloads; invalid inputs return descriptive validation errors without crashing.

### 4.2 Smart Priority Management (`FR-02`)
* **4.2.1 Description and Priority:** Computes a deterministic priority score using Urgency ($U$), Importance ($I$), and Estimated Effort ($E$), and orders tasks accordingly. **Priority: High.**
* **4.2.2 Stimulus/Response Sequences:**
  * *Stimulus:* Student views the prioritized task list or creates/updates a task.
  * *Response:* Priority service computes the score and returns tasks sorted in descending order of priority.
* **4.2.3 User Actions:** View priority-ranked tasks and inspect score breakdown (`U`, `I`, `E`).
* **4.2.4 Functional Requirements:**
  * `FR-02.1`: The system shall calculate Urgency ($U \in [0, 100]$) based on days remaining until deadline (Overdue = 100, 0 days = 95, 1–2 days = 85, 3–5 days = 65, 6–10 days = 45, >10 days = 20).
  * `FR-02.2`: The system shall normalize Importance ($I_{\text{norm}} = (I / 5) \times 100$) and Effort ($E_{\text{norm}} = \min(E / 20, 1.0) \times 100$).
  * `FR-02.3`: The system shall compute:
    $$\text{Priority Score} = (0.50 \times U) + (0.35 \times I_{\text{norm}}) + (0.15 \times E_{\text{norm}})$$
  * `FR-02.4`: The system shall reject negative/zero effort or out-of-range importance values before calculation.
  * *Acceptance Criteria:* Identical inputs always yield identical scores; boundary values (`I=1..5`, `E>0`, overdue) produce expected scores verified by unit tests.

### 4.3 Workload Analysis (`FR-03`)
* **4.3.1 Description and Priority:** Aggregates total estimated hours for a selected day or week and compares it against the student's configured daily study availability. **Priority: High.**
* **4.3.2 Stimulus/Response Sequences:**
  * *Stimulus:* Student sets daily available study hours and opens the Workload Analysis view for a target date/week.
  * *Response:* System totals pending estimated effort, compares against capacity, and flags overloaded periods.
* **4.3.3 User Actions:** Configure daily study hours (Monday–Sunday); select day/week view; inspect overload warnings.
* **4.3.4 Functional Requirements:**
  * `FR-03.1`: The system shall store and retrieve daily available study hours (>= 0) per user.
  * `FR-03.2`: The system shall calculate daily and weekly workload totals and flag any period where Planned Hours > Available Capacity.
  * `FR-03.3`: The system shall safely handle empty task lists (0 hours) and zero available hours.
  * *Acceptance Criteria:* Overload indicator triggers accurately whenever planned work exceeds capacity, including when capacity is `0`.

### 4.4 Deadline and Conflict Detection (`FR-04`)
* **4.4.1 Description and Priority:** Automatically detects planning conflicts that jeopardize on-time completion. **Priority: High.**
* **4.4.2 Stimulus/Response Sequences:**
  * *Stimulus:* Student views Conflicts panel or modifies tasks/availability/dependencies.
  * *Response:* System scans pending tasks and reports categorized conflict alerts.
* **4.4.3 User Actions:** Review detected conflicts and navigate to affected tasks.
* **4.4.4 Functional Requirements:**
  * `FR-04.1`: Detect **Overloaded Days** where scheduled/due effort exceeds daily capacity.
  * `FR-04.2`: Detect **Deadline Clustering** where 3 or more pending tasks are due within a 48-hour window.
  * `FR-04.3`: Detect **Insufficient Preparation Time** where a task's remaining effort exceeds total available study hours between today and its deadline.
  * `FR-04.4`: Detect **Dependency Deadline Conflicts** where a prerequisite task's deadline is later than its dependent task's deadline.
  * *Acceptance Criteria:* Each of the four conflict types is independently detected and displayed with clear remediation context.

### 4.5 Study Schedule Generation (`FR-05`)
* **4.5.1 Description and Priority:** Generates a recommended study schedule using a documented greedy heuristic respecting deadlines, priority, dependencies, daily capacity, and preferred study-session length. **Priority: High.**
* **4.5.2 Stimulus/Response Sequences:**
  * *Stimulus:* Student clicks "Generate Schedule" for a planning horizon (e.g., next 7 or 14 days).
  * *Response:* Scheduler allocates time blocks per day and returns both the schedule and a list of any unschedulable tasks with reasons.
* **4.5.3 User Actions:** Set preferred study-session length; trigger schedule generation; review daily blocks and unschedulable warnings.
* **4.5.4 Functional Requirements:**
  * `FR-05.1`: The heuristic shall order eligible tasks (those whose prerequisites are completed or already scheduled) by earliest deadline, then highest priority score.
  * `FR-05.2`: Daily allocated hours shall never exceed the user's configured capacity for that day.
  * `FR-05.3`: Total allocated hours for a task shall not exceed its remaining estimated effort; blocks shall respect the user's preferred study-session length where remaining capacity permits.
  * `FR-05.4`: Tasks that cannot be fully scheduled before their deadline shall be explicitly returned in an `unschedulable_tasks` report rather than silently dropped.
  * *Acceptance Criteria:* Capacity is never exceeded; prerequisite tasks are scheduled before dependents; unschedulable tasks appear in the report.

### 4.6 Task Dependencies (`FR-06`)
* **4.6.1 Description and Priority:** Manages prerequisite relationships between tasks and enforces completion order and graph integrity. **Priority: High.**
* **4.6.2 Stimulus/Response Sequences:**
  * *Stimulus:* Student links Task B as depending on Task A, or attempts to mark Task B as `Completed`.
  * *Response:* System validates against self/circular dependencies on link creation, and blocks completion if any prerequisite is incomplete.
* **4.6.3 User Actions:** Add/remove prerequisite links; attempt to complete a dependent task.
* **4.6.4 Functional Requirements:**
  * `FR-06.1`: Allow a task to depend on one or more prerequisite tasks owned by the same user.
  * `FR-06.2`: Prevent marking a task as `Completed` while any prerequisite task has status `Pending` or `In Progress`, and prevent reopening a completed prerequisite task back to `Pending` or `In Progress` while any dependent task remains `Completed`.
  * `FR-06.3`: Reject self-dependencies (`Task A -> Task A`) and circular dependency chains (`A -> B -> A`) using graph cycle detection (DFS).
  * *Acceptance Criteria:* Incomplete prerequisites block completion; completing prerequisites unlocks dependent task completion; self and circular links are rejected.

### 4.7 Progress Analytics (`FR-07`)
* **4.7.1 Description and Priority:** Displays live, data-derived academic progress metrics for the authenticated student. **Priority: Medium.**
* **4.7.2 Stimulus/Response Sequences:**
  * *Stimulus:* Student opens the Dashboard/Analytics page.
  * *Response:* Analytics service queries the user's tasks and computes real-time metrics.
* **4.7.3 User Actions:** View summary KPIs and course-level progress breakdown.
* **4.7.4 Functional Requirements:**
  * `FR-07.1`: Dynamically calculate total tasks, completed tasks, pending tasks, overdue tasks, remaining estimated workload (hours), and completion percentage (`(completed / total) * 100`, defaulting to `0%` when total is `0`).
  * `FR-07.2`: All values shall be computed strictly from persisted database records (never hardcoded).
  * *Acceptance Criteria:* Completing or adding a task immediately updates all metrics accurately.

### 4.8 Account Registration and Login (`FR-08`)
* **4.8.1 Description and Priority:** Enables secure user account creation and credential verification. **Priority: High.**
* **4.8.2 Stimulus/Response Sequences:**
  * *Stimulus:* User submits registration form (username/email, password) or login form.
  * *Response:* System validates inputs, checks uniqueness, hashes/verifies password via `bcrypt`, and returns success or error.
* **4.8.3 User Actions:** Register new student account; log in with credentials.
* **4.8.4 Functional Requirements:**
  * `FR-08.1`: Validate non-empty username/email and minimum password length (>= 8 characters).
  * `FR-08.2`: Prevent duplicate account identifiers (unique constraint on email/username).
  * `FR-08.3`: Store only salted `bcrypt` password hashes; plaintext passwords shall never be stored or logged.
  * *Acceptance Criteria:* Duplicate registration is rejected; valid credentials authenticate; invalid credentials fail with generic error message.

### 4.9 JWT Authentication (`FR-09`)
* **4.9.1 Description and Priority:** Issues and validates signed JSON Web Tokens for all protected operations. **Priority: High.**
* **4.9.2 Stimulus/Response Sequences:**
  * *Stimulus:* Successful login triggers token issuance; subsequent protected service calls pass the JWT.
  * *Response:* Auth service verifies signature and expiry; valid tokens return decoded user context, while invalid tokens raise an authentication error.
* **4.9.3 User Actions:** Transparent to end user after login; re-authenticate upon expiry.
* **4.9.4 Functional Requirements:**
  * `FR-09.1`: Issue HS256-signed JWT containing claims: `sub` (user ID), `role` (`student` or `admin`), `iat` (issued-at timestamp), and `exp` (expiry timestamp, e.g., 60 minutes).
  * `FR-09.2`: Validate token signature and `exp` on every protected service operation.
  * `FR-09.3`: Safely reject missing, malformed, expired, and tampered-signature tokens without exposing internal stack traces.
  * *Acceptance Criteria:* Unit and integration tests confirm rejection of missing, expired, malformed, and invalid-signature tokens.

### 4.10 Multiple Streamlit Dashboards (`FR-10`)
* **4.10.1 Description and Priority:** Provides role-appropriate multi-page Streamlit views backed by service-layer authorization. **Priority: High.**
* **4.10.2 Stimulus/Response Sequences:**
  * *Stimulus:* User navigates between Streamlit pages.
  * *Response:* App checks authenticated JWT and role; renders only authorized navigation and enforces authorization inside the service layer.
* **4.10.3 User Actions:** Switch between Login/Register, Student pages (Overview, Courses/Tasks, Dependencies, Schedule/Conflicts), or Admin Dashboard.
* **4.10.4 Functional Requirements:**
  * `FR-10.1`: Provide distinct Streamlit views for Authentication, Student workflows, and Administrator dashboard.
  * `FR-10.2`: Enforce role and resource-ownership checks in the backend/service layer regardless of UI navigation state.
  * *Acceptance Criteria:* A Student cannot access Admin actions; User B cannot read, update, or delete User A's records even if record IDs are known.

### 4.11 Logout and Session Handling (`FR-11`)
* **4.11.1 Description and Priority:** Ensures clean session termination and predictable token-expiry handling. **Priority: High.**
* **4.11.2 Stimulus/Response Sequences:**
  * *Stimulus:* User clicks **Sign Out** (Logout), or JWT expires during an active session.
  * *Response:* System clears stored JWT and user state from `st.session_state` and redirects to the Login view.
* **4.11.3 User Actions:** Click **Sign Out**; log back in after logout or expiry.
* **4.11.4 Functional Requirements:**
  * `FR-11.1`: Logout shall clear the locally held JWT and authentication state from session storage (not merely hide UI elements).
  * `FR-11.2`: On token expiry, protected service calls shall fail cleanly, clear stale session state, and prompt re-authentication.
  * *Acceptance Criteria:* After logout, no protected service call succeeds without fresh login.

---

## 5. Other Nonfunctional Requirements

### 5.1 Performance Requirements
* Priority scoring, workload analysis, conflict detection, and schedule generation for up to 200 tasks per user shall complete in under **1 second** on standard local hardware.

### 5.2 Safety Requirements
* Automated test runs shall execute exclusively against isolated temporary/in-memory SQLite databases so the demonstration database is never corrupted or overwritten.

### 5.3 Security Requirements
* **Password Storage:** `bcrypt` hashing with per-password salt.
* **Token Security:** Signed JWTs validated on every protected service call; `JWT_SECRET` loaded exclusively via environment variables.
* **SQL Injection Prevention:** All SQLite queries shall use parameterized placeholders (`?`).
* **Data Isolation (`NFR-08`):** Every query, dashboard view, error message, and analytics calculation shall strictly filter by authenticated `user_id`.

### 5.4 Software Quality Attributes

**Table 2: Non-Functional Requirements Summary**

| ID | Attribute | Measurable Requirement |
| :--- | :--- | :--- |
| **NFR-01** | Usability | Core student workflows (add course/task, view priority, generate schedule) require <= 3 clicks from the dashboard with clear labels. |
| **NFR-02** | Maintainability | Strict separation across Presentation (`ui/`), Auth/Business Services (`services/`), and Data Access (`repositories/`). |
| **NFR-03** | Modularity | Priority, workload, dependency, conflict, scheduling, and analytics logic reside in independent Python modules. |
| **NFR-04** | Reliability | All invalid, missing, boundary, and conflicting inputs are caught and handled gracefully with clear feedback. |
| **NFR-05** | Data Integrity | SQLite foreign keys, unique constraints, and dependency/status rules prevent orphaned or inconsistent records. |
| **NFR-06** | Portability | Application runs locally on any clean Python 3.11+ environment following `README.md`. |
| **NFR-07** | Traceability | Every `FR` and `NFR` maps directly to SDS modules, source files, and STS test cases in the RTM. |
| **NFR-08** | Privacy | Zero cross-user data leakage across dashboards, queries, errors, or analytics. |

### 5.5 Business Rules
1. **BR-01:** A task cannot be marked `Completed` if any prerequisite task is incomplete, and a completed prerequisite cannot be reopened while any dependent task remains `Completed`.
2. **BR-02:** Self-dependencies and circular dependency chains are strictly forbidden.
3. **BR-03:** Daily scheduled study hours cannot exceed configured daily capacity.
4. **BR-04:** Unschedulable tasks must be explicitly reported, never silently omitted.
5. **BR-05:** Users may only read or mutate academic records they own; Admins may only view non-private system-level aggregates and account metadata.

---

## 6. Other Requirements

### Appendix A: Glossary
* **JWT (JSON Web Token):** Compact, cryptographically signed token (RFC 7519) used to verify user identity and role.
* **Prerequisite Task:** A task that must reach `Completed` status before a dependent task can be completed.
* **Heuristic Scheduler:** A deterministic rule-based algorithm that allocates study hours across days based on deadlines, priority, dependencies, and capacity.
* **RTM (Requirements Traceability Matrix):** A table linking SRS requirements to SDS components, code modules, and STS test cases.

### Appendix B: Analysis Models

#### Figure 1: High-Level Use Case Diagram
![Figure 1: High-Level Use Case Diagram](diagrams/01_figure_1_high_level_use_case_diagram.png)

<details>
<summary>Mermaid source code</summary>

```mermaid
flowchart LR
    Student([Student])
    Admin([Administrator])
    CI([GitHub Actions CI])

    subgraph Study_Buddy [Study Buddy System]
        UC1(Register & Login / JWT Auth)
        UC2(Manage Courses & Tasks)
        UC3(View Smart Priority List)
        UC4(Configure Availability & Preferences)
        UC5(Analyze Workload & Conflicts)
        UC6(Generate Study Schedule)
        UC7(Manage Task Dependencies)
        UC8(View Progress Analytics)
        UC9(Manage System Accounts & Stats)
        UC10(Run Automated Test Suite)
    end

    Student --> UC1
    Student --> UC2
    Student --> UC3
    Student --> UC4
    Student --> UC5
    Student --> UC6
    Student --> UC7
    Student --> UC8
    Admin --> UC1
    Admin --> UC9
    CI --> UC10
```

</details>

#### Table 3: Initial Requirements Traceability Matrix (SRS Baseline)

| Req ID | Requirement Name | Planned SDS Module | Planned Test Category | Status |
| :--- | :--- | :--- | :--- | :--- |
| FR-01 | Task & Course Management | `task_service`, `course_repo`, `task_repo` | Unit + Integration | Implemented & Tested |
| FR-02 | Smart Priority Management | `priority_service` | Unit + Integration | Implemented & Tested |
| FR-03 | Workload Analysis | `workload_service` | Unit | Implemented & Tested |
| FR-04 | Deadline & Conflict Detection | `conflict_service` | Unit + Integration | Implemented & Tested |
| FR-05 | Study Schedule Generation | `scheduler_service` | Unit + Integration | Implemented & Tested |
| FR-06 | Task Dependencies | `dependency_service` | Unit + Integration | Implemented & Tested |
| FR-07 | Progress Analytics | `analytics_service` | Unit + Integration | Implemented & Tested |
| FR-08 | Account Registration & Login | `auth_service`, `user_repo` | Unit + Integration | Implemented & Tested |
| FR-09 | JWT Authentication | `jwt_handler`, `auth_service` | Unit + Integration | Implemented & Tested |
| FR-10 | Multiple Streamlit Dashboards | `ui/` pages + `authz_service` | Integration + System | Implemented & Tested |
| FR-11 | Logout & Session Handling | `auth/auth_service`, `ui/components/session_manager.py` | Integration + System | Implemented & Tested |
| NFR-08 | Privacy / Data Isolation | `authz_service` + all repositories | Integration (Security) | Implemented & Tested |

#### Table 4: User Stories Mapped to Functional Requirements

| Story ID | Actor | User Story | Linked Req(s) |
| :--- | :--- | :--- | :--- |
| **US-01** | Student | As a Student, I want to register an account and log in securely with my credentials so that my academic data is protected. | FR-08, FR-09 |
| **US-02** | Student | As a Student, I want to add, edit, and delete my courses and academic tasks with deadlines, importance, and estimated effort so that all my coursework is organized in one place. | FR-01 |
| **US-03** | Student | As a Student, I want the system to automatically calculate priority scores using urgency, importance, and effort so that I know which task to work on first. | FR-02 |
| **US-04** | Student | As a Student, I want to set my daily available study hours and view daily/weekly workload totals so that I can see when my workload exceeds my realistic capacity. | FR-03 |
| **US-05** | Student | As a Student, I want to receive alerts for overloaded days, clustered deadlines, insufficient preparation time, and dependency conflicts so that I can adjust my plan early. | FR-04 |
| **US-06** | Student | As a Student, I want to generate a study schedule respecting my daily capacity, preferred session length, and task dependencies—and see any unschedulable tasks—so that I have an actionable plan. | FR-05 |
| **US-07** | Student | As a Student, I want to link prerequisite tasks and be prevented from completing dependent tasks early or creating circular chains so that my task order stays valid. | FR-06 |
| **US-08** | Student | As a Student, I want to view live progress analytics (completed, pending, overdue tasks, remaining hours, and completion %) so that I can track my semester progress accurately. | FR-07 |
| **US-09** | Student | As a Student, I want to log out cleanly and have expired sessions force re-authentication so that no one else can access my account on a shared computer. | FR-10, FR-11, NFR-08 |
| **US-10** | Administrator | As an Administrator, I want to access a dedicated Admin Dashboard to view aggregate system statistics and manage user accounts without viewing private student coursework. | FR-10, NFR-08 |

### Appendix C: Future Enhancements
* Export generated study schedules to `.ics` (iCalendar) or CSV format.
* Optional Pomodoro timer integration within scheduled study sessions.
* Multi-semester archiving and GPA/weightage integration.
