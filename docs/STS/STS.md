# Software Test Specification (STS)
## Study Buddy — Multi-User Academic Workload Planning Application

**Document Version:** 1.1 (Final — Automated Suite, CI & Live UI Verified)  
**Date:** December 24, 2026  
**Prepared By:** Sandesh Makhija, Om Sagar, Aiman Bhatti  
**Course:** Software Engineering Semester Project  
**Reference Baselines:** SRS v1.2 (`docs/SRS/SRS.md`), SDS v1.1 (`docs/SDS/SDS.md`)  
**Status:** Executed — 15/15 Test Cases Passed (73/73 Automated Tests, 80% Coverage, CI & Live UI Verified)  

> **Important Note:** All automated unit, integration, security/access-control, and GitHub Actions CI results reflect actual execution outputs (Python 3.15.2 / `pytest 9.2.0` locally and Python 3.12 on GitHub Actions). Live browser UI session-clearing (`TC-14`) was verified manually on December 24, 2026.

### Revision History

| Version | Date | Author(s) | Description of Changes |
| :--- | :--- | :--- | :--- |
| 0.9 | 2026-12-21 | Sandesh Makhija, Om Sagar, Aiman Bhatti | Initial STS draft structure matching instructor STS TOC with planned unit, integration, security, and system test cases (all marked `Not Run`). |
| 1.0 | 2026-12-24 | Sandesh Makhija, Om Sagar, Aiman Bhatti | Synced with SRS v1.2 / SDS v1.1; recorded real pytest results (73/73 passed, 80% coverage), bidirectional BR-01 checks, and 3 GitHub Actions CI run links (Push Pass, PR Fail, PR Fix Pass). TC-14 live UI check remains Not Run pending walkthrough. |
| 1.1 | 2026-12-24 | Sandesh Makhija, Om Sagar, Aiman Bhatti | Completed live browser system-test walkthrough (login, CRUD/priority, BR-01 rules, workload/schedule/analytics, isolation/admin, and Sign Out + refresh); updated `TC-14` and `FR-11` RTM row to `Pass` (15/15). |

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
* **Actual Result:** Verified via `pytest`: `tests/unit/test_auth_and_jwt.py` (`test_hash_password_uses_salted_bcrypt_and_verifies`, `test_register_student_validates_inputs_and_blocks_duplicates`, 5 parametrized `test_register_student_rejects_invalid_fields` cases) and `test_flow1_register_login_jwt_and_access_protected_workflow` all **PASSED** (`auth_service.py`: 88% cov).
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: `test_login_succeeds_with_username_or_email_and_rejects_bad_creds`, `test_jwt_claims_and_expiry_are_correct`, and `test_flow1_register_login_jwt_and_access_protected_workflow` all **PASSED** (`jwt_handler.py`: 80% cov).
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: 5 parametrized `test_missing_and_malformed_tokens_are_rejected` cases, `test_expired_token_is_rejected`, `test_tampered_and_wrong_secret_tokens_are_rejected` (1 expected `InsecureKeyLengthWarning` for deliberate 41-byte `HS512` forgery test), and `test_flow3_protected_operations_reject_missing_expired_and_tampered_tokens` all **PASSED**.
* **Status:** `Pass`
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
* **Actual Result:** Verified at service/integration layer via `pytest`: `test_flow1`, `test_flow2`, `test_flow4`, and `test_ownership_checks_block_cross_user_record_access` all **PASSED** (`course_service.py`: 90% cov, `task_service.py`: 82% cov). UI form-level checks are included in the live browser walkthrough.
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: `tests/unit/test_priority.py` (17/17 cases covering normal weighted formula, min/max & effort cap, monotonicity, invalid importance/effort/deadline, and ranking) all **PASSED** (`priority_service.py`: 98% cov).
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: `tests/unit/test_workload.py` (15/15 cases covering due vs. scheduled modes, overload detection, empty tasks, 0h availability, weekly totals, and invalid inputs) all **PASSED** (`workload_service.py`: 71% cov).
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: `tests/unit/test_conflicts_analytics.py` (`test_detects_all_four_conflict_categories`, `test_no_conflicts_when_schedule_has_ample_capacity`) **PASSED** (`conflict_service.py`: 89% cov).
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: `tests/unit/test_dependencies.py` (4/4: forward BR-01 completion block, reverse BR-01 reopen block on both `update_status`/`update_task`, self-dependency & DFS cycle rejection, cross-user isolation) and `test_flow5_dependency_completion_and_reopen_rules_end_to_end` **PASSED** (`dependency_service.py`: 89% cov).
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: `tests/unit/test_scheduler.py` (7/7 cases: daily capacity/remaining effort/session cap, prerequisite ordering, unschedulable reporting, 0h capacity, invalid horizon) and `test_flow6_generate_schedule_respects_capacity_prereqs_and_unschedulable` **PASSED** (`scheduler_service.py`: 93% cov).
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: `test_analytics_metrics_empty_and_populated`, `test_flow1`, and `test_flow5` **PASSED** (`analytics_service.py`: 75% cov).
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: `test_ownership_checks_block_cross_user_record_access`, `test_cross_user_dependency_link_and_remove_blocked`, and `test_flow2_cross_user_isolation_for_course_and_task` all **PASSED**.
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: `tests/unit/test_authorization.py` (`test_require_auth_returns_context_and_rejects_deactivated_user`, `test_role_restrictions_enforce_student_and_admin_boundaries`, `test_admin_self_deactivation_and_demotion_blocked`) **PASSED** (`authorization.py`: 97% cov, `admin_service.py`: 61% cov).
* **Status:** `Pass`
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
* **Actual Result:** Verified via `pytest`: `test_flow4_task_priority_calculation_persists_and_retrieves` **PASSED** (persisted SQLite `priority_score` matches calculated score).
* **Status:** `Pass`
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
* **Actual Result:** Verified both automatically (`test_logout_notice_returns_metadata_dict` **PASSED** in `auth_service.py`) and live in browser on December 24, 2026: clicking **Sign Out** returns to the login screen, and refreshing (`F5`) keeps the session cleared with no dashboard access.
* **Status:** `Pass`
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
* **Actual Result:** Verified live on GitHub Actions (`Study Buddy CI`, `.github/workflows/ci.yml`, Python 3.12, isolated `:memory:` DB & test-only `JWT_SECRET`): Passing push on `main` (Run ID `51413978520`, commit `95b41ea`, `45s`), deliberately failing PR `ci-fail-demo` (Run ID `51417296707`), and passing PR fix (Run ID `51418085157`).
* **Status:** `Pass`
* **Priority:** `High`

### 8.16 Requirements Traceability Matrix (RTM)

| Req ID | SDS Component | Source Module | Test Case(s) | Status |
| :--- | :--- | :--- | :--- | :--- |
| FR-01 | CourseService, TaskService | `services/course_service.py`, `services/task_service.py` | TC-04, TC-13 | Pass |
| FR-02 | PriorityService | `services/priority_service.py` | TC-05, TC-13 | Pass |
| FR-03 | WorkloadService | `services/workload_service.py` | TC-06 | Pass |
| FR-04 | ConflictService | `services/conflict_service.py` | TC-07 | Pass |
| FR-05 | SchedulerService | `services/scheduler_service.py` | TC-09 | Pass |
| FR-06 | DependencyService | `services/dependency_service.py` | TC-08 | Pass |
| FR-07 | AnalyticsService | `services/analytics_service.py` | TC-10 | Pass |
| FR-08 | AuthService | `auth/auth_service.py` | TC-01, TC-02 | Pass |
| FR-09 | JWTHandler, AuthorizationGuard | `auth/jwt_handler.py`, `auth/authorization.py` | TC-02, TC-03, TC-13 | Pass |
| FR-10 | UI Pages, AdminService | `ui/pages/*`, `services/admin_service.py` | TC-11, TC-12 | Pass |
| FR-11 | SessionManager, AuthService | `auth/auth_service.py`, `ui/components/session_manager.py` | TC-14 | Pass |
| NFR-06 | Portability / CI | `README.md`, `.github/workflows/ci.yml` | TC-15 | Pass |
| NFR-08 | Data Isolation | `repositories/*`, `auth/authorization.py` | TC-11, TC-12 | Pass |

---

## 9. Status Reporting

### 9.1 Execution Summary (December 24, 2026)

| Metric | Value | Notes |
| :--- | :--- | :--- |
| Test Cases Planned (`TC-01`–`TC-15`) | 15 | Derived from `SRS v1.2` and `SDS v1.1` |
| Test Cases Passed | 15 | `TC-01`–`TC-13` (automated `pytest`), `TC-14` (live UI walkthrough), and `TC-15` (GitHub Actions CI) |
| Test Cases Not Run | 0 | All planned test cases executed |
| Test Cases Failed | 0 | Zero open defects in automated suite |
| Automated `pytest` Tests Collected | 73 | 67 unit tests + 6 end-to-end integration workflow tests |
| Automated `pytest` Result | **73 passed, 0 failed, 1 warning** | Runtime `20.00s` (Python 3.15.2, `pytest 9.2.0`, `cov 7.1.0`) |
| Known Warning | `InsecureKeyLengthWarning` (PyJWT) | Expected inside `test_tampered_and_wrong_secret_tokens_are_rejected` (deliberate 41-byte `HS512` forgery test; app uses `HS256`) |
| Overall Line Coverage (`auth`, `services`, `repositories`) | **80%** | 1,087 statements, 215 missed |

### 9.2 Code Coverage Breakdown (`pytest-cov`)

| Module | Stmts | Miss | Cover |
| :--- | ---: | ---: | ---: |
| `auth/auth_service.py` | 64 | 8 | 88% |
| `auth/authorization.py` | 29 | 1 | 97% |
| `auth/jwt_handler.py` | 56 | 11 | 80% |
| `repositories/availability_repo.py` | 29 | 10 | 66% |
| `repositories/course_repo.py` | 41 | 12 | 71% |
| `repositories/dependency_repo.py` | 36 | 12 | 67% |
| `repositories/schedule_repo.py` | 34 | 9 | 74% |
| `repositories/task_repo.py` | 59 | 21 | 64% |
| `repositories/user_repo.py` | 60 | 23 | 62% |
| `services/admin_service.py` | 41 | 16 | 61% |
| `services/analytics_service.py` | 51 | 13 | 75% |
| `services/conflict_service.py` | 83 | 9 | 89% |
| `services/course_service.py` | 39 | 4 | 90% |
| `services/dependency_service.py` | 57 | 6 | 89% |
| `services/priority_service.py` | 66 | 1 | 98% |
| `services/scheduler_service.py` | 121 | 8 | 93% |
| `services/task_service.py` | 113 | 20 | 82% |
| `services/workload_service.py` | 108 | 31 | 71% |
| **TOTAL** | **1,087** | **215** | **80%** |

### 9.3 GitHub Actions CI Evidence (`Sandesh-mak/Study-buddy`)

| Run ID | Trigger / Scenario | Result | Evidence Link |
| :--- | :--- | :--- | :--- |
| `51413978520` | Push to `main` (commit `95b41ea`, `45s`) | **Passed** | https://github.com/Sandesh-mak/Study-buddy/actions/runs/51413978520 |
| `51417296707` | Pull Request (`ci-fail-demo`, deliberate failing test) | **Failed (Expected)** | https://github.com/Sandesh-mak/Study-buddy/actions/runs/51417296707 |
| `51418085157` | Pull Request (`ci-fail-demo`, demo test removed) | **Passed** | https://github.com/Sandesh-mak/Study-buddy/actions/runs/51418085157 |

*Repository:* https://github.com/Sandesh-mak/Study-buddy  
*Note:* Attach saved GitHub Actions screenshots (`Study Buddy CI`) before exporting the final `STS.pdf`.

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
Current exit-criteria status as of December 24, 2026:
1. `High` priority test cases: **15/15 executed and `Pass`** (`TC-01`–`TC-15`, including live browser verification of `TC-14` **Sign Out** session clearing).
2. Zero cross-user data leakage or authorization bypass defects remain open (`TC-11`, `TC-12` passed).
3. GitHub Actions CI passes cleanly on `main` (`51413978520`), detects deliberate failure on PR (`51417296707`), and turns green after fix (`51418085157`).
4. All automated Actual Results, coverage figures, and RTM statuses reflect real verified outputs; attach CI/UI screenshots and flip `TC-14` after live browser verification.
