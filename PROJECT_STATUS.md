# Project Status — Study Buddy

**Last Updated:** December 24, 2026  
**Team:** Sandesh Makhija, Om Sagar, Aiman Bhatti  
**Repository:** https://github.com/Sandesh-mak/Study-buddy

## Approved Requirements
* Multi-user academic workload planner covering `FR-01`–`FR-11` and `NFR-06` / `NFR-08` (see `docs/SRS/SRS.md` v1.2).
* Bidirectional prerequisite guard (`BR-01`: block completion with incomplete prerequisite and block reopening a completed prerequisite while a dependent remains `Completed`) and cycle rejection (`BR-02`).

## Selected Technology Stack
* **Language & UI:** Python (3.11+ baseline; verified locally on Python 3.15.2 and on CI with Python 3.12), Streamlit
* **Database:** SQLite (`DATABASE_PATH` local file, `:memory:` isolated test DB)
* **Security:** Salted `bcrypt` password hashing, `HS256` JWT authentication, role-based & ownership guards
* **Testing & CI:** `pytest 9.2.0`, `pytest-cov 7.1.0`, GitHub Actions (`.github/workflows/ci.yml`)

## Current SDLC Stage
* **Stage 11 — Final Documentation, Verification & Delivery Packaging**

## Completed Tasks
* Database schema, repositories, config helper, seed script (`scripts/init_db.py`), auth/JWT/RBAC layers, core services, and role-based Streamlit dashboards implemented.
* Automated test suite complete: **73/73 tests passed** (67 unit + 6 integration workflows), **80% coverage** (`1,087` statements, `215` missed), `1` expected `InsecureKeyLengthWarning` in the deliberate `HS512` forgery test.
* Git repository initialized on `main` with logical commits; `.env`, `*.db`, `.coverage`, `.venv/`, `.pytest_cache/`, and `__pycache__/` ignored.
* GitHub Actions CI (`Study Buddy CI`) verified on `main` push (`51413978520`, Passed), `ci-fail-demo` PR failure (`51417296707`, Failed as expected), and PR fix (`51418085157`, Passed).
* `.github/workflows/ci.yml` and `tests/conftest.py` aligned from `DB_PATH` to `DATABASE_PATH` and `TEST_DATABASE_PATH` to match `utils/config.py` and `.env.example`.
* `docs/SRS/SRS.md` synced to `v1.2`, `docs/SDS/SDS.md` synced to `v1.1`, `docs/STS/STS.md` updated to `v1.0` (`14/15` `Pass`, `TC-14` left `Not Run` pending live UI check), and `README.md` completed.

## Pending Tasks
* Complete 5-minute live browser walkthrough (including `TC-14` **Sign Out** session clearing), flip `TC-14` in `docs/STS/STS.md` to `Pass`, and capture UI screenshots if needed.
* Attach saved GitHub Actions CI screenshots (`Study Buddy CI`) and export final PDFs (`SRS.pdf`, `SDS.pdf`, `STS.pdf`).
* Run final audit check (confirm no secrets / `.env` / `*.db` in repo or ZIP) and package final submission ZIP.

## Known Issues
* Minor expected PyJWT warning (`InsecureKeyLengthWarning`) during `test_tampered_and_wrong_secret_tokens_are_rejected` due to a deliberate 41-byte `HS512` forgery test (the app uses `HS256`).

## Important Decisions
* Local-first SQLite with strict `user_id` scoping in repositories and metadata-only Admin dashboard (`NFR-08`).
* Test-only `JWT_SECRET` supplied inside `.github/workflows/ci.yml`; no real secrets committed to Git.
* Separate commits and pushes used so GitHub Actions records individual verification runs.

## Next Step
* Perform the 5-minute live browser system-test walkthrough to verify `TC-14`, update `docs/STS/STS.md`, export PDFs, and build the clean submission ZIP.