# SHANK CORP • Knowledge desk

Local synthetic assessment prototype. From this folder on the prepared Windows laptop run

    python -m uvicorn backend.app:app --host 127.0.0.1 --port 8791 --no-access-log

Open http://127.0.0.1:8791 and use the E006 row of var/accounts.tsv. Keep that file private. Ctrl+C stops a foreground server. On a fresh checkout with Python 3.12, run .\setup.ps1 once, then .\run.ps1. Setup downloads dependencies and checksum-pinned Xenova/bge-small-en-v1.5 ONNX artifacts. The clean installation script has not been independently exercised. The current laptop uses installed Python packages plus var/deps.

## Reviewer walkthrough

Try each question separately. Click the source button to check a passage or calculation.

- How many annual leave days do I get?
- Annual leave in 2025
- What is my G3 domestic hotel limit?
- Total of my approved claims
- Count my invoices
- P1 incident acknowledgement in 2025
- G2 hotel limit and total of my claims
- Payroll audit reference

Sign out and try E022 for the named payroll grant. Other named grants are E002, E042, E062 and E087. The first employee of each department is head and the next two are reviewers. E004 can revoke sessions and E005 can see operational metadata. Neither receives automatic access to restricted sources. Grade affects entitlement only.

Under Documents, E006 can submit a UTF-8 .txt note such as "Leave corrections require a signed form." E003 can inspect and approve it. A different department cannot approve it. Retiring a published note removes future access to it and dependent history. Already displayed answers cannot be recalled. Private notes are searchable by the uploader. Use fictional data only.

## Design

Browser → FastAPI session and role checks → authorized SQLite rows → local BGE vectors plus word overlap or parameterized aggregate → quoted text and scoped citations. Search scans eligible vectors in memory because the corpus is tiny. A SQLite write transaction serializes access changes and requests. No external inference or runtime API key. Session cookies are HTTP-only and SameSite Strict for local HTTP. Keep the server on loopback.

The seed script generates 100 accounts, 300 claims, 100 invoices and 100 project assignments. data/facts.yaml and backend/seed.py determine policy and business values. Generated files live in data/corpus. data/manifest.json records hashes and locators are in SQLite. The seed command refuses to overwrite an existing database. Do not distribute var, which contains generated passwords, sessions and plaintext history. The workspace is under OneDrive, so check sync settings before adding any sensitive data.

## Evidence

Run python -m pytest -q from this directory. On a fresh setup use .venv\Scripts\python.exe instead of python. Tests require normal Windows loopback access. Four integration scenarios plus 50 templated malicious strings and 30 benign strings passed. Filter examples are ten attack phrases in five wrappers and ten ordinary topics in three wrappers. They are not independent attacks or proof of safety.

Run python -m pytest -qs tests/evaluate.py for a repeat measurement on a temporary database copy. Read the printed scores, not pytest's exit status. The original local output is var/evaluation.json. Repeats use var/repeat-evaluation.json.

| Original API run | Passed | p95 ms |
|---|---:|---:|
| Policy | 14/15 | 44.31 |
| Historical | 8/8 | 29.23 |
| Two-part | 7/8 | 55.61 |
| SQL | 8/8 | 31.86 |
| Mixed | 6/6 | 31.99 |
| Refusal | 14/15 | 39.20 |
| Total | 57/60 | 41.48 |

Assistant-authored E006 cases check expected substrings, reference counts, cited text and selected document IDs. Times cover in-process API requests excluding startup and subsequent source clicks. Median 25.85 ms, max 55.61 ms. Two sick-leave cases selected carry-forward rules. A restricted recovery question returned irrelevant internal advice. No protected reference appeared in that answer. Subsequent changes weighted leading terms and required identifier matches. Original scores do not measure those changes. Two-part queries test independent lookups, not dependent reasoning.

## Scope and risks

This checkpoint uses extractive answers without a generative LLM. No OCR, hosted mode, independent semantic grading, full ranking metrics, cold-start or peak memory benchmark. Documents are short examples. SQL handles personal aggregates with limited filters. The router can misinterpret unsupported questions. Classification is keyword-based and requires human review. No multi-owner approvals, granular reclassification, conversational follow-ups or cancellation. Authorization is application-level only. Anyone reading the local files can access the synthetic records. No production use. Browser verification covered the login layout. Authenticated flows were tested through the API.
