# SHANK CORP • Knowledge desk

Local synthetic assessment prototype. From this folder on the prepared Windows laptop run

    python -m uvicorn backend.app:app --host 127.0.0.1 --port 8791 --no-access-log

Open http://127.0.0.1:8791 and use the E006 row of var/accounts.tsv. Keep that file private. Ctrl+C stops a foreground server. On a fresh Windows x64 checkout with Python 3.12 and curl, run .\setup.ps1 once, then .\run.ps1. Setup needs internet for packages and checksum-pinned assets. Inference is local. The prepared laptop uses system Python plus var/deps. See RELEASE.md for the updated measurements.

## Reviewer walkthrough

The current build includes 25 sources with 208 rules and guidance passages plus 200 worked cases. Keep data/cases.yaml with data/facts.yaml. Run python -m backend.seed --refresh on a previous installation after stopping the app to regenerate the seed documents and index. This preserves accounts, notes and publication status but rewrites the generated files.

For joint approval, use E006 to submit a text note containing "Leave changes affecting an expense require a second review." Select Joint review. Approve as E003 and check that the document is still pending. Approve as E022 and verify publication. E004 can suspend or restore accounts. The Stop button requests server cancellation during generation.

Try each question separately. Click the source button to check a passage or calculation.

- How many annual leave days do I get?
- Annual leave in 2025
- What is my G3 domestic hotel limit?
- Total of my approved claims
- Count my invoices
- P1 incident acknowledgement in 2025
- G2 hotel limit and total of my claims
- Payroll audit reference
- What is the deadline to submit a travel claim?
- My hotel limit for 3 nights

Check the local Qwen option for the first question and then type "What about 2025?" in the composer. Inspect the handbook citations for both answers. Use New question to clear the follow-up reference.

Sign out and try E022 for the named payroll grant. Other named grants are E002, E042, E062 and E087. The first employee of each department is head and the next two are reviewers. E004 can revoke sessions and E005 can see operational metadata. Neither receives automatic access to restricted sources. Grade affects entitlement only.

Under Documents, E006 can submit a UTF-8 .txt note such as "Leave corrections require a signed form." E003 can inspect and approve it. A different department cannot approve it. Retiring a published note removes future access to it and dependent history. Already displayed answers cannot be recalled. Private notes are searchable by the uploader. Use fictional data only.

## Design

Browser → FastAPI session and role checks → authorized SQLite rows → local BGE vectors plus word overlap or parameterized aggregate → quoted text and scoped citations. Search scans eligible vectors in memory because the corpus is tiny. A SQLite write transaction serializes access changes and requests. No external inference or runtime API key. Session cookies are HTTP-only and SameSite Strict for local HTTP. Keep the server on loopback.

The seed script generates 100 accounts, 300 claims, 100 invoices and 100 project assignments. data/facts.yaml and backend/seed.py determine policy and business values. Generated files live in data/corpus. data/manifest.json records hashes and locators are in SQLite. The seed command refuses to overwrite an existing database. Do not distribute var, which contains generated passwords, sessions and plaintext history. The workspace is under OneDrive, so check sync settings before adding any sensitive data.

## Evidence

Run python -m pytest -q from this directory. On a fresh setup use .venv\Scripts\python.exe instead of python. Tests require normal Windows loopback access. The expanded suite passed 101 tests. Filter examples are ten attack phrases in five wrappers and ten ordinary topics in three wrappers. They are not independent attacks or proof of safety.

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

The default response quotes full passages. Optional local generation selects one sentence per matched source when suitable. A verbatim quote may miss the intended answer. Classification is keyword-based and requires human review. Only plain text uploads are supported. Approving a shared note with the same filename in the same department replaces the previous shared note after all required approvals. Restricting an internal document preserves access for one selected colleague and removes it for everyone else, including the reviewer. Authorization is application-level only. Anyone reading local files can access the synthetic records. Use this on loopback with fictional data only.
