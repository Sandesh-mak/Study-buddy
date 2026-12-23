# Software Test Specification (STS)
## Study Buddy — Multi-User Academic Workload Planning Application

**Document Version:** 0.9 (Draft Baseline — Tests Not Executed Yet)  
**Date:** December 21, 2026  
**Prepared By:** Sandesh Makhija, Om Sagar, Aiman Bhatti  
**Course:** Software Engineering Semester Project  
**Reference Baselines:** SRS v1.1 (`docs/SRS/SRS.md`), SDS v1.0 (`docs/SDS/SDS.md`)  
**Status:** Draft Template — Test Execution Pending (Stages 9–10)  

> **Important Note:** This document contains planned test cases derived directly from SRS v1.1, SDS v1.0, and the course assignment requirements. Actual Results and Pass/Fail statuses will be updated **only after** source code implementation (Stages 5–8) and verified execution via `pytest` and GitHub Actions CI (Stages 9–10).

### Revision History

| Version | Date | Author(s) | Description of Changes |
| :--- | :--- | :--- | :--- |
| 0.9 | 2026-12-21 | Sandesh Makhija, Om Sagar, Aiman Bhatti | Initial STS draft structure matching instructor STS TOC with planned unit, integration, security, and system test cases (all marked `Not Run`). |

---

### Table of Contents
*Note: Page numbers will be auto-generated upon final PDF/DOCX export.*

1. **Introduction**
   - 1.1 Purpose of Document
   - 1.2 Intended Audience
   - 1.3 Document Convention
   - 1.4 Project Overview
2. **Scope of Testing**
   - 2.1 In Scope
   - 2.2 Out of Scope
3. **Test Plan Strategy**
   - 3.1 Unit Testing
   - 3.2 Integration Testing
   - 3.3 System Testing
   - 3.4 Functional Testing
   - 3.5 Non-Functional Testing
   - 3.6 Regression Testing
4. **Test Environment**
   - 4.1 Hardware Environment
   - 4.2 Software Environment and Toolchain
   - 4.3 Test Data & Isolated CI Configuration
5. **Schedule**
6. **Control Activities**
7. **Resources**
   - 7.1 Human
   - 7.2 Hardware
   - 7.3 Software
8. **Test Case Design and Description**
   - 8.1–8.15 Planned Test Cases (`TC-01` to `TC-15`)
   - 8.16 Preliminary Requirements Traceability Matrix (RTM)
9. **Status Reporting**
10. **Major Deliverables**
11. **Risks and Assumptions**
    - 11.1 Risks
    - 11.2 Assumptions
12. **Exit Criteria**

---

## 1. Introduction

### 1.1 Purpose of Document
This Software Test Specification (STS) defines the testing strategy, isolated test environment, test cases, traceability matrix, and exit criteria for verifying **Study Buddy** against **SRS v1.1** and **SDS v1.0**.

### 1.2 Intended Audience
* **Course Instructor / Evaluator:** Verifies coverage of functional, security, data-isolation, and CI testing requirements.
* **Development & QA Team (Sandesh Makhija, Om Sagar, Aiman Bhatti):** Executes automated `pytest` suites, reviews GitHub Actions CI logs, and records verified Pass/Fail outcomes.

### 1.3 Document Convention
* **Test Case IDs:** `TC-XX` (e.g., `TC-01`).
* **Status Values:** `Not Run` (pending execution), `Pass` (verified by execution), `Fail` (defect observed).
* **Priority Levels:** `High` (critical path/security), `Medium` (supporting features), `Low` (minor UI/edge checks).

### 1.4 Project Overview
Study Buddy is a local multi-user academic workload planning application built with Python, Streamlit, SQLite 3, `PyJWT`, and `bcrypt`, following a Layered Python Monolith architecture (`Option A`).

---

## 2. Scope of Testing

### 2.1 In Scope
* Course and Task CRUD operations and input validation (`FR-01`).
* `U/I/E` priority formula, boundary values, and invalid input handling (`FR-02`).
* Daily/weekly workload totals, empty tasks, and zero-capacity handling (`FR-03`).
* Deadline clustering, overload, insufficient preparation, and dependency deadline conflicts (`FR-04`).
* Heuristic study schedule generation, capacity caps, dependency ordering, and unschedulable reporting (`FR-05`).
* Task dependency enforcement, self-dependency, and circular dependency rejection (`FR-06`).
* Dynamic progress analytics calculations (`FR-07`).
* Password hashing, registration validation, duplicate rejection, and login (`FR-08`).
* JWT generation, claims, expiry, and invalid/missing/tampered token rejection (`FR-09`).
* RBAC role restrictions (`student` vs. `admin`), Streamlit navigation/session logout (`FR-10`, `FR-11`), and cross-user data isolation (`NFR-08`).
* Automated execution via GitHub Actions CI on push and pull request events.

### 2.2 Out of Scope
* Cloud infrastructure, load/stress testing at enterprise scale, and third-party API testing.
* Mobile OS compatibility and commercial penetration testing.

---

## 3. Test Plan Strategy

### 3.1 Unit Testing
Automated `pytest` tests located in `tests/unit/`, targeting individual pure functions and isolated services (priority calculation, workload calculation, DFS cycle detection, scheduler constraints, bcrypt password hashing, JWT claim/expiry verification).

### 3.2 Integration Testing
Automated `pytest` tests located in `tests/integration/`, verifying interaction across Auth, Authorization, Business Services, Repositories, and an isolated temporary/in-memory SQLite database (including User A vs. User B ownership isolation).

### 3.3 System Testing
End-to-end verification in `tests/system/` and manual walkthrough of the Streamlit multi-page application (login -> manage courses/tasks -> link dependencies -> generate schedule -> logout -> re-login; admin dashboard privacy check).

### 3.4 Functional Testing
Black-box verification of `FR-01` through `FR-11` acceptance criteria using valid, invalid, and boundary inputs.

### 3.5 Non-Functional Testing
Verification of input reliability (`NFR-04`), relational data integrity (`NFR-05`), clean local setup portability (`NFR-06`), per-user privacy (`NFR-08`), and execution speed (< 1 second for up to 200 tasks).

### 3.6 Regression Testing
Full `pytest` suite re-run automatically on every GitHub `push` and `pull_request` via GitHub Actions CI after any bug fix or feature update.

---

## 4. Test Environment

### 4.1 Hardware Environment
* Local development PC (Windows 10/11, dual-core+ CPU, 4 GB+ RAM).
* GitHub Actions cloud runner (`ubuntu-latest`) for CI runs.

### 4.2 Software Environment and Toolchain
* Python 3.11+ (virtual environment `.venv`)
* `pytest` and `pytest-cov`
* SQLite 3 (`sqlite3` standard library with `PRAGMA foreign_keys = ON`)
* `streamlit`, `PyJWT`, `bcrypt`, `python-dotenv`
* GitHub Actions (`.github/workflows/ci.yml`)

### 4.3 Test Data & Isolated CI Configuration
* Automated tests use **isolated `:memory:` or `pytest tmp_path` SQLite databases** created fresh per test/module.
* Tests **must never** read from, depend on, or modify the demonstration database (`database/data/study_buddy.db`).
* GitHub Actions CI supplies a **test-only `JWT_SECRET`** via workflow environment configuration (never a production secret committed to Git).
* Demo seed dataset (`2 students × 6–7 courses × 8–12 tasks + 1 admin`) is strictly for interactive demonstration only.

---

## 5. Schedule

| Phase | Activity | Target SDLC Stage | Status |
| :--- | :--- | :--- | :--- |
| 1 | Draft STS structure & test cases | Stage 4 (Draft Baseline) | Complete (Draft v0.9) |
| 2 | Implement `pytest` unit & integration suite | Stage 9 (`/STS`) | Pending |
| 3 | Configure GitHub Actions CI & execute tests (passing + deliberate failing run evidence) | Stage 10 (`/TEST`) | Pending |
| 4 | Fix defects, update Actual Results & finalize `STS.md` / `STS.pdf` | Stages 10–11 | Pending |

---

## 6. Control Activities
* **Defect Logging:** Any failed test is logged with root cause, affected requirement/module, and fix commit hash.
* **Traceability Updates:** Every added/modified requirement or test case updates the RTM (Section 8.18).
* **CI Gate:** Pull requests/commits must pass automated tests before final submission packaging.

---

## 7. Resources

### 7.1 Human
* Sandesh Makhija — Project Lead, Integration & Documentation
* Om Sagar — Development & Unit/Security Testing
* Aiman Bhatti — Documentation, QA & System Walkthrough

### 7.2 Hardware
* Team Windows PCs for local Streamlit execution and `pytest` runs; GitHub-hosted runner for CI.

### 7.3 Software
* Python 3.11+, VS Code / Editor, Git, GitHub, GitHub Actions, `pytest`, `pytest-cov`, SQLite 3, Modern Web Browser.

---

## 8. Test Case Design and Description

### 8.1 TC-01: User Registration & Duplicate Prevention
* **Test Case ID:** `TC-01`
* **Related Requirement ID:** `FR-08`
* **Test Case Title:** Register valid student account and reject duplicate identifier
* **Objective:** Verify valid registration hashes password with `bcrypt`, short passwords are rejected, and duplicate username/email fails.
* **Preconditions:** Empty isolated test DB initialized with schema.
* **Test Data:** `username="alice"`, `email="alice@test.edu"`, `password="StrongPass123"`, short password `"123"`.
* **Execution Steps:** (1) Register with valid data; (2) Query DB `password_hash` and assert plaintext not stored; (3) Attempt duplicate registration with same email; (4) Attempt registration with password `"123"`.
* **Expected Result:** Step 1 succeeds; hash verifies via `bcrypt` and differs from plaintext; steps 3 and 4 raise `ValidationError` / `ConflictError`.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.2 TC-02: User Login & JWT Issuance
* **Test Case ID:** `TC-02`
* **Related Requirement ID:** `FR-08`, `FR-09`
* **Test Case Title:** Valid login issues signed JWT with required claims; invalid login fails
* **Objective:** Confirm correct credentials return HS256 JWT with `sub`, `role`, `iat`, `exp`, and wrong password fails.
* **Preconditions:** User `"alice"` registered in test DB.
* **Test Data:** Valid password `"StrongPass123"`, wrong password `"WrongPass999"`.
* **Execution Steps:** (1) Call `login` with valid credentials; (2) Decode token and inspect claims & expiry window; (3) Call `login` with wrong password.
* **Expected Result:** Token contains valid `sub`, `role="student"`, `iat`, `exp`; wrong password raises `AuthenticationError`.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.3 TC-03: JWT Validation — Invalid, Expired, Missing & Tampered Tokens
* **Test Case ID:** `TC-03`
* **Related Requirement ID:** `FR-09`
* **Test Case Title:** Reject missing, malformed, expired, and invalid-signature JWTs
* **Objective:** Confirm protected services safely reject all invalid token variants without stack-trace leakage.
* **Preconditions:** Protected service wired with test `JWT_SECRET`.
* **Test Data:** `""`, `"not.a.jwt"`, expired token (`exp` in past), token signed with `"wrong-secret"`.
* **Execution Steps:** Pass each invalid token to `decode_and_verify_token` and a protected service call (`list_tasks`).
* **Expected Result:** All 4 cases raise `AuthenticationError` and return zero data.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.4 TC-04: Course & Task CRUD + Input Validation
* **Test Case ID:** `TC-04`
* **Related Requirement ID:** `FR-01`
* **Test Case Title:** Full CRUD lifecycle for courses and tasks with invalid input rejection
* **Objective:** Verify valid course/task records persist and invalid fields fail cleanly.
* **Preconditions:** Authenticated Student JWT obtained.
* **Test Data:** Course `("SE-301", "Software Engineering")`; Task `title="SRS Draft"`, `importance=5`, `effort=4.0`; invalid `importance=6`, `effort=-2.0`, empty title.
* **Execution Steps:** (1) Create course & task; (2) Read & verify persisted values; (3) Update task; (4) Attempt invalid task inputs; (5) Delete task.
* **Expected Result:** Valid CRUD succeeds; invalid inputs raise `ValidationError`.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.5 TC-05: Priority Calculation (Normal, Boundary & Invalid Inputs)
* **Test Case ID:** `TC-05`
* **Related Requirement ID:** `FR-02`
* **Test Case Title:** Verify U/I/E priority formula across normal, min/max, overdue, and invalid cases
* **Objective:** Ensure deterministic scores match SRS Section 4.2 formula and invalid ranges are rejected.
* **Preconditions:** `PriorityService` instantiated with fixed `reference_date`.
* **Test Data:** Overdue (`I=5, E=20`), Due in 15 days (`I=1, E=1`), Due today (`I=3, E=5`), Invalid (`I=0`, `I=6`, `E=-1`, `E=0`).
* **Execution Steps:** Execute `calculate_priority` for each test case and assert rounded output or raised `ValidationError`.
* **Expected Result:** Overdue max = `100.00`; invalid ranges raise `ValidationError`.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.6 TC-06: Workload Analysis (Totals, Overload, Empty & Zero Hours)
* **Test Case ID:** `TC-06`
* **Related Requirement ID:** `FR-03`
* **Test Case Title:** Calculate daily/weekly totals and flag overload accurately
* **Objective:** Verify workload calculation handles normal, overloaded, empty list, and `0` available hours.
* **Preconditions:** Test DB configured with weekday capacities.
* **Test Data:** Case A: 5h work / 6h cap; Case B: 5h work / 4h cap; Case C: 0 tasks / 0h cap; Case D: 2h work / 0h cap.
* **Execution Steps:** Call `analyze_day` and `analyze_week` for each case.
* **Expected Result:** Case A not overloaded; Case B overloaded; Case C not overloaded (0 total); Case D overloaded.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.7 TC-07: Deadline & Conflict Detection (All 4 Conflict Types)
* **Test Case ID:** `TC-07`
* **Related Requirement ID:** `FR-04`
* **Test Case Title:** Detect overloaded day, clustering, insufficient prep time, and dependency deadline conflict
* **Objective:** Verify each conflict detector fires accurately on violating fixtures.
* **Preconditions:** Isolated user with crafted tasks, capacities, and dependency.
* **Test Data:** 3 tasks within 48h; 10h task due tomorrow with 3h capacity; prereq due after dependent task.
* **Execution Steps:** Run `detect_conflicts(token, reference_date)` and inspect returned categories.
* **Expected Result:** All 4 conflict categories are reported with linked task IDs.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.8 TC-08: Task Dependencies — Completion Guard & Cycle Rejection
* **Test Case ID:** `TC-08`
* **Related Requirement ID:** `FR-06`
* **Test Case Title:** Block early completion, self-dependency, and circular chains
* **Objective:** Confirm prerequisite rules and DFS cycle detection protect graph validity.
* **Preconditions:** Tasks A, B, C owned by same student.
* **Test Data:** Edges `B -> A`, `C -> B`; invalid `A -> A` and `A -> C`.
* **Execution Steps:** (1) Add `B->A` & `C->B`; (2) Try marking B `Completed` while A is `Pending`; (3) Mark A `Completed`, then mark B `Completed`; (4) Attempt `A->A` and `A->C`.
* **Expected Result:** Step 2 blocked; step 3 succeeds; step 4 raises `ConflictError`.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.9 TC-09: Heuristic Study Schedule Generation
* **Test Case ID:** `TC-09`
* **Related Requirement ID:** `FR-05`
* **Test Case Title:** Respect daily capacity, remaining effort, dependencies, and report unschedulable tasks
* **Objective:** Verify generated schedule never violates constraints and never silently drops tasks.
* **Preconditions:** Student with 2h/day capacity, 1.5h preferred session length, prerequisite chain, and one oversized/overdue task.
* **Test Data:** Task A (2h, prereq), Task B (2h, depends on A), Task C (10h, due tomorrow).
* **Execution Steps:** Run `generate_schedule(token, start_date, 7)` and verify daily sums, per-task sums, ordering, and unschedulable rows.
* **Expected Result:** No day > 2.0h; no task exceeds remaining effort; A scheduled before B; unscheduled portion of C appears in `schedule_unschedulable`.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.10 TC-10: Progress Analytics Calculation
* **Test Case ID:** `TC-10`
* **Related Requirement ID:** `FR-07`
* **Test Case Title:** Compute live progress KPIs dynamically from database records
* **Objective:** Verify zero static/hardcoded values and safe zero-division handling.
* **Preconditions:** New student with 0 tasks, then 4 tasks added (1 completed, 1 overdue pending, 2 upcoming).
* **Test Data:** 4 realistic tasks with known effort totals.
* **Execution Steps:** Fetch `get_student_metrics` with 0 tasks, then after adding/completing tasks.
* **Expected Result:** 0 tasks -> `0.0%` completion; 4 tasks (1 done) -> `25.0%`, overdue = `1`, remaining effort exact.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `Medium`

### 8.11 TC-11: Cross-User Data Isolation (Integration Security Test)
* **Test Case ID:** `TC-11`
* **Related Requirement ID:** `FR-10`, `NFR-08`
* **Test Case Title:** User B cannot read, update, or delete User A's courses or tasks
* **Objective:** Verify strict ownership checks across service and repository layers.
* **Preconditions:** Two distinct student accounts (User A, User B) registered with valid JWTs.
* **Test Data:** Course and Task created by User A (`task_a_id`).
* **Execution Steps:** Using User B's JWT, attempt to read, update, delete `task_a_id`, and link User B's task to `task_a_id`.
* **Expected Result:** User A can read/update own record; every User B cross-tenant attempt is rejected (`NotFoundError`/`AuthorizationError`).
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.12 TC-12: Role-Based Authorization (Student vs. Admin)
* **Test Case ID:** `TC-12`
* **Related Requirement ID:** `FR-10`, `NFR-08`
* **Test Case Title:** Student blocked from Admin actions; Admin cannot read private student coursework
* **Objective:** Verify RBAC enforcement and privacy-preserving admin scope.
* **Preconditions:** Active Student JWT and active Admin JWT.
* **Test Data:** Student and Admin tokens.
* **Execution Steps:** (1) Call `admin_service.list_accounts` with Student token; (2) Inspect `admin_service.get_system_summary` output with Admin token.
* **Expected Result:** Step 1 raises `AuthorizationError`; step 2 returns aggregate counts only (zero course/task titles).
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.13 TC-13: End-to-End Task Priority Persistence (Integration)
* **Test Case ID:** `TC-13`
* **Related Requirement ID:** `FR-01`, `FR-02`, `FR-09`
* **Test Case Title:** Register -> Login -> Create Task -> Persist Calculated Priority -> Retrieve
* **Objective:** Verify full vertical slice persistence across Auth, Service, Priority, and SQLite Repository layers.
* **Preconditions:** Clean isolated test DB.
* **Test Data:** New student credentials, course, and task payload.
* **Execution Steps:** Register, log in, obtain JWT, create course/task, retrieve from DB via `task_repo`, compare stored `priority_score` with formula output.
* **Expected Result:** Persisted task values and computed `priority_score` match exactly.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.14 TC-14: Logout & Session State Clearing
* **Test Case ID:** `TC-14`
* **Related Requirement ID:** `FR-11`
* **Test Case Title:** Logout removes stored JWT and blocks subsequent protected calls
* **Objective:** Confirm logout clears auth state rather than merely hiding dashboard UI.
* **Preconditions:** Active session dict containing `jwt_token`, `user_role`, `username`.
* **Test Data:** Active session state.
* **Execution Steps:** Invoke `clear_session(session_state)` and attempt protected call with post-logout token (`session_state.get("jwt_token")`).
* **Expected Result:** Auth keys removed; subsequent protected call fails with `AuthenticationError`.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.15 TC-15: GitHub Actions CI Workflow Execution
* **Test Case ID:** `TC-15`
* **Related Requirement ID:** `NFR-06`, `NFR-07`
* **Test Case Title:** Automated CI executes isolated `pytest` suite on push/PR
* **Objective:** Verify CI installs dependencies, injects test-only `JWT_SECRET`, and reports test pass/fail accurately.
* **Preconditions:** `.github/workflows/ci.yml` pushed to GitHub repository.
* **Test Data:** Passing commit and separate deliberately failing test branch/commit (optional evidence).
* **Execution Steps:** Push code to GitHub, inspect GitHub Actions run logs, verify green pass (and red fail on deliberate break test).
* **Expected Result:** CI completes cleanly with isolated test DB and verified screenshots/links captured.
* **Actual Result:** *Pending execution*
* **Status:** `Not Run`
* **Priority:** `High`

### 8.16 Preliminary Requirements Traceability Matrix (RTM)

| Req ID | SDS Component | Source Module | Test Case(s) | Status |
| :--- | :--- | :--- | :--- | :--- |
| FR-01 | CourseService, TaskService | `services/course_service.py`, `services/task_service.py` | TC-04, TC-13 | Not Run |
| FR-02 | PriorityService | `services/priority_service.py` | TC-05, TC-13 | Not Run |
| FR-03 | WorkloadService | `services/workload_service.py` | TC-06 | Not Run |
| FR-04 | ConflictService | `services/conflict_service.py` | TC-07 | Not Run |
| FR-05 | SchedulerService | `services/scheduler_service.py` | TC-09 | Not Run |
| FR-06 | DependencyService | `services/dependency_service.py` | TC-08 | Not Run |
| FR-07 | AnalyticsService | `services/analytics_service.py` | TC-10 | Not Run |
| FR-08 | AuthService | `auth/auth_service.py` | TC-01, TC-02 | Not Run |
| FR-09 | JWTHandler, AuthorizationGuard | `auth/jwt_handler.py`, `auth/authorization.py` | TC-02, TC-03, TC-13 | Not Run |
| FR-10 | UI Pages, AdminService | `ui/pages/*`, `services/admin_service.py` | TC-11, TC-12 | Not Run |
| FR-11 | SessionManager | `ui/components/session_manager.py` | TC-14 | Not Run |
| NFR-06 | Portability / CI | `README.md`, `.github/workflows/ci.yml` | TC-15 | Not Run |
| NFR-08 | Data Isolation | `repositories/*`, `auth/authorization.py` | TC-11, TC-12 | Not Run |

---

## 9. Status Reporting
After Stage 10 test execution, this section will record:
* Total Test Cases Planned vs. Executed
* Pass / Fail / Blocked counts
* Code coverage percentage (`pytest-cov`)
* GitHub Actions CI run links & status screenshot references

---

## 10. Major Deliverables
1. Finalized `STS.md` and `STS.pdf` with verified execution results.
2. Automated `tests/unit/` and `tests/integration/` suites (`pytest`).
3. GitHub Actions CI workflow (`.github/workflows/ci.yml`) and run evidence.
4. Verified Requirements Traceability Matrix.

---

## 11. Risks and Assumptions

### 11.1 Risks
* **Streamlit UI automation complexity:** Mitigated by keeping business/auth logic strictly inside testable Python services and running targeted system walkthroughs on Streamlit pages.
* **Accidentally modifying demo DB during tests:** Mitigated by fixture-injected `:memory:` / `tmp_path` DB paths.

### 11.2 Assumptions
* GitHub Actions runner supports Python 3.11+ and installs dependencies from `requirements.txt`.
* Test-only `JWT_SECRET` is configured inside workflow env rather than hardcoded in source files.

---

## 12. Exit Criteria
Testing is complete and ready for Stage 11 (`/AUDIT`) only when:
1. All `High` priority test cases (`TC-01` to `TC-09`, `TC-11` to `TC-15`) execute with verified `Pass` status.
2. Zero cross-user data leakage or authorization bypass defects remain open.
3. GitHub Actions CI passes cleanly on the latest commit.
4. All Actual Results and RTM statuses reflect real verified outputs (zero placeholders).
