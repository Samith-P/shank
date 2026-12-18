# SHANK CORP • Local assessment build

Employees can check a policy at a given date, calculate their own claims, and inspect the source of an answer. The delivery is suitable for a synthetic local demonstration. The broader accuracy and security requirements remain unproven.

## Reproduce

Use the Windows instructions in README.md. Run the following from the project root with the configured Python environment.

    python -m pytest -q
    python -m pytest tests/evaluate.py -qs
    python -m pytest tests/confirmation.py -qs

The last two commands print metrics. Pytest success for these commands only means the evaluation completed. Recorded runs are preserved under reports. New runs write to ignored var files. Evaluation uses a temporary database copy and the FastAPI test client. Use a fresh seed to avoid interference from reviewer changes. The optional verify-install.ps1 script builds an isolated copy under var using cached assets, a new virtual environment and a new database. It leaves the copy for inspection.

## Expanded release

All 25 documents round-tripped with 408 passages including 200 worked cases. Two scanned pages passed OCR checks. The additional cases are in data/cases.yaml. Citations are checked against live text and access rights. Shared notes spanning multiple recognized categories require approval by an independent reviewer in each department. Administrators can disable accounts and revoke their sessions. The Stop control signals the active model subprocess for the current session.

The expanded suite passed 101 tests. These include API checks for cross-account reads, 40 restricted document checks across eight identities, joint review, restricted grants, forged session cancellation, scoped totals, and an API loop of 50 injection variations and 30 benign prompts. Template variations are correlated. Human penetration testing has not been performed.

| Expanded release checks | Result |
|---|---|
| Original regression cases | 60/60, p50 89.84 ms, p95 271.05 ms, max 370.51 ms |
| Repeated 15-question set | 15/15 expected fragments, 7 model outputs, 15/15 with each answer line cited |
| Additional 20 questions, default | 19/20, p50 62.6 ms, p95 83.6 ms, max 87.8 ms |
| Same 20, Qwen requested | 19/20, 15 model outputs, p50 2254.9 ms, p95 2868.8 ms, max 3113.1 ms |
| Retrieval on 20 questions | Recall@1 95%, Recall@5 100%, MRR 0.975, nDCG@10 0.982 |

Run python -m pytest -qs tests/audit_sample.py to repeat the 20-question check. Both modes missed the expected course refund evidence, which ranked second. All returned text in this sample matched cited lines. Three answers on the 15-case regression cite two distinct passages, so the original single-quote check counts 12/15. Both fields are retained. These checks use assistant-authored phrase and source labels. They cannot establish independent semantic accuracy. The additional 20 cases overlap some earlier topics. See reports/expanded-*.json. The following measurements describe the prior build.

## Earlier measurements on the development laptop

| Check | Observed | Interpretation |
|---|---|---|
| Seed | 100 employees, 5 departments, 25 files, 208 passages | All generated passages matched after parsing, including 2 OCR pages |
| Automated checks | 87 passed | 7 API scenarios plus 50 templated filter attacks and 30 benign strings |
| First 60 cases, original build | 57/60 | Original default route, preserved in evaluation.json |
| Current default route, repeated cases | 60/60 | Regression only. Median 30.24 ms, p95 55.88 ms, max 90.32 ms |
| New 15 cases, first Qwen run | 9/15 | Below the 85% minimum. Some accurate quotations omitted the requested information |
| Same 15 after completeness check | 12/15 | 9/12 short answers and 3/3 full-passage fallbacks. Below target |
| Retrieval on those 15 | Recall@1 80%, Recall@5 93.3%, MRR 0.867, nDCG@10 0.884 | One binary relevant passage per question, checked by document and expected phrase |
| Repeated Qwen-enabled requests | Median 3.416 s, p95 and max 4.121 s | All 15 returned within 5 s. Only 12 met the answer check |
| Exact passage containment on repeat | 15/15 | This checks text inclusion only. It cannot establish semantic correctness |

The original 60 questions cover 15 policy, 8 historical, 8 two-part, 8 SQL, 6 mixed and 15 refusal cases. Both datasets are assistant-authored. The 15-case sample is a separate, narrower set of policy questions. Preserve both first-run results when presenting subsequent fixes. Timing includes the API call and excludes browser rendering, startup and opening citations. No independent human review, formal attack campaign, full peak RAM study or external judge was performed. The three remaining examples returned badge activation instead of lost-badge procedure, accrual instead of early-return instructions and probability instead of lost-deal logging. Check the source before relying on answers.

## Architecture and security

Browser → revocable cookie session → policy filter → SQLite personal aggregate or local hybrid search → optional constrained model → passage validation → access check → answer and citation. The application runs without a hosted provider. No paid fallback or API key is configured.

- The CPU embedding model is Xenova/bge-small-en-v1.5 in ONNX format. It produces 384-dimensional vectors. Cosine similarity, lexical overlap and heading signals rank the permitted passages. Year selection is enforced in SQL. OCR uses PyMuPDF with English Tesseract data.
- Qwen2.5-0.5B-Instruct Q4_K_M runs as a local llama.cpp b6500 subprocess with a 1024-token context, three CPU threads and an eight-second model timeout. The Python wheel was incompatible with this machine. The exact asset checksums and download locations are in setup.ps1. No model binaries are redistributed.
- The quotes-v1 prompt treats text as data. Grammar limits each source to one whole sentence. If the result is incomplete by lexical checks, unavailable or late, the application retains the original evidence. Stop cancels the browser request and signals an active model job. Model input files are temporary and local.
- Login uses bcrypt and an eight-hour HTTP-only session. Session tokens are hashed in SQLite. Mutations require a custom header and same-origin browser requests. Reviewers cannot approve their own submissions. Named grants, shared publication, private uploads and row ownership are enforced on the server. Retiring or narrowing a source blocks further access through dependent history. Prior disclosures cannot be erased.
- The travel filing question follows an HR reference to Finance and requires both sources. Other multi-part questions are primarily independent lookups. Follow-ups accept a year or grade. The generated manifest records seed-time provenance. SQLite holds live publication decisions.
- The browser walkthrough used an isolated copy. Employee sign-in, a Qwen answer of 24 days, the 2026 page 1 citation, the historical follow-up of 20 days, an approved claims total of INR 1700, a payroll refusal and logout were observed.

## Release boundaries

The corpus has eight worked cases per file, with shorter sections than full enterprise manuals. Live uploads accept limited UTF-8 text only. Department checks rely on keywords and review. Broad multi-hop reasoning, organization-wide reporting, robust PII classification, independent semantic grading, peak RAM measurement and production hardening remain incomplete. The application serializes database transactions, including inference, and is intended for a single local reviewer. No public deployment. Use fictional inputs only. OneDrive may sync the working directory independently of the application.
