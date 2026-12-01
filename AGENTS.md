# FigureTrail — Engineering instructions

## References and scope

- Read [README](README.md), [architecture](docs/architecture/ARCHITECTURE.md), [engineering standards](docs/architecture/AI_PROJECT_BLUEPRINT.md) and [backlog](docs/Backlog/BACKLOG.md) before changes.
- Keep the existing `docs/architecture/`, `docs/Backlog/` and `docs/verification/` names and case. Use repository-relative runtime paths.
- Preserve existing work. Add modules, dependencies and services only when required by the current issue. The target directory tree is not a scaffolding checklist.
- Write project documentation, diagrams, comments, diagnostic messages and GitHub issues in clear, concise US English. Use English document filenames. Preserve original source quotations, legal notices and technical identifiers.
- Document product behavior, contracts, decisions, verification evidence and operational limits in an impersonal, technical style. Distinguish implemented capabilities from design targets.
- Follow B01–B13 dependencies and priorities: LLM/RAG, API/architecture and evaluations first; bounded tools, security and observability next.

## Coding principles

Apply all four principles from the single [karpathy-guidelines skill](https://github.com/multica-ai/andrej-karpathy-skills/blob/2c606141936f1eeef17fa3043a72095b4765b9c2/skills/karpathy-guidelines/SKILL.md), maintained by multica-ai and inspired by Andrej Karpathy's observations. Reviewed on 1 November 2026 at upstream commit `2c606141936f1eeef17fa3043a72095b4765b9c2`. The rules below adapt that guidance to this repository; they do not imply that Karpathy authored or endorsed this project. For trivial changes, use proportionate checks. These principles supplement the project requirements and the user's current instructions.

### 1. Think before coding

- Read the relevant implementation, callers, tests and project constraints before proposing changes. State consequential assumptions and uncertainty rather than silently choosing an interpretation.
- Explain materially different interpretations and tradeoffs. Recommend the simpler adequate approach and challenge unnecessary scope.
- Ask a focused question when unresolved ambiguity affects correctness or requires a user decision; continue independent, authorized work. Do not turn routine implementation choices into approval requests.

### 2. Simplicity first

- Implement only the behavior needed for the current request. Avoid speculative features, single-use abstractions and unrequested configuration or extension points.
- Reuse existing code and standard-library/platform capabilities before adding dependencies. Every helper or wrapper must have a concrete responsibility or verification need; test injection and shared budget/security enforcement are valid needs.
- Do not add branches for impossible states. Retain validation and error handling for real input, provider, filesystem, database and numerical failures, supported by the application's trust boundaries.
- If a substantially shorter implementation is equally clear, correct and testable, prefer it. Review complexity as an experienced maintainer would, rather than optimizing line counts at the expense of safeguards.

### 3. Surgical changes

- Limit edits to what the request requires. Preserve surrounding behavior, comments, formatting and existing style; do not perform unrelated refactors or cosmetic cleanup.
- Remove imports, variables or helpers made unused by the current change. Report pre-existing dead code separately rather than deleting it during unrelated work.
- Every changed line must have a reason tied to the request. Preserve user edits, historical measurements and private materials; review the final diff before handing it back.

### 4. Goal-driven execution

- Define observable acceptance criteria before implementation. For multi-step work, state a short sequence pairing each step with its verification.
- Reproduce a bug with a focused failing check before fixing it; test invalid inputs when adding validation. For refactors, compare behavior and run relevant checks before and after.
- Work through failures until the defined criteria are met or a concrete blocker is identified. Keep checks meaningful and proportionate; documentation-only changes do not require new behavioral tests.
- Report actual commands, results and remaining uncertainty. Passing offline tests does not establish live-model accuracy, provider reliability, production readiness or complete compliance with these principles.

## Communication and handoff

- Before each implementation step, explain the active backlog item, its purpose, the affected components and how the result will be verified in plain English.
- Explain unfamiliar tools and commands briefly before using them. Prefer the standard README commands; explain additional flags when needed. Distinguish shell syntax, the Python virtual environment and configuration variables.
- Distinguish working application features, isolated experiments and planned components. Relate implementation choices to the documented architecture without creating unused layers or folders.
- Close each meaningful step with what changed, the observed result, relevant limits and one next step. Explain a transition to another backlog item before starting it.

## Current baseline

- B01: ten development cases verified against supplied FinQA text/tables. See [data verification](docs/verification/B01_DATA_VERIFICATION.md). These checks do not establish model or retrieval performance.
- B02: environment, `/health`, published foundation and GitHub setup verified; final review completed on 25 October. Issue #2 is closed/completed and its board item is Done. See [runtime verification](docs/verification/B02_ENVIRONMENT.md) and the current status table in the backlog.
- B03 is complete: it uses Gemini Developer API, `gemini-3.5-flash-lite` and `gemini-embedding-2`, starting free. SDK 2.33.0, the connection check and [source-case pilot](docs/verification/B03_SOURCE_CASE.md) are verified: three matching selections at a 0.950 s median and one missing-period abstention. Shared SDK calls and local allowances live in `app/llm.py`; the B06 calculator and fixed service are now verified within documented source-format limits. [Free-tier account quotas](docs/verification/B03_ACCOUNT_LIMITS.md) were recorded from the supplied AI Studio screenshot on 25 October; the [native tool check](docs/verification/B03_TOOL_CALL.md) passed with one request, one validated local read and a 1.302 s model duration. B04 is complete. Do not make paid calls before dated prices, cost limits and credentials are configured for that issue.

- B04 is complete: [index verification](docs/verification/B04_INDEX_BUILD.md) confirms 20 contexts, 186 chunks, 243 original cells, SQLite/FTS5 and an aligned 186 × 768 matrix. There are 184 distinct cached inputs. B05 retrieval is complete; the API loads the validated current index at startup when both pointers are available; partial/corrupt bundles fail startup. The earlier preparation report is a historical intermediate snapshot.

- B05 is complete: [retrieval verification](docs/verification/B05_RETRIEVAL.md) measures lexical recall@5 95% / complete proof 9/10 and semantic recall@5 100% / complete proof 10/10 on ten development questions. All 186 chunks are eligible; references are read only after candidates are retrieved. Semantic k=5 is the B06 default; the search CLI defaults to local lexical search. Twenty-six tests passed at the B05 snapshot; the current suite has 89. The cached replay made zero requests. B06 functionality is now complete; B07 analysis API is implemented; B08's development comparison is complete; B09 is complete locally; B10 is next.

- B06 is implemented: `app/service.py`, `app/calculator.py`, `prompts/analysis_selection.md` and `scripts/analyze.py`. [Verification](docs/verification/B06_FIXED_WORKFLOW.md) retains the initial 5/10 correct answers, one abstention and four 504s; two v2 follow-ups succeeded at 15.1/19.2 s. Do not describe provider latency/reliability as solved. The B06 snapshot passed 34 offline tests. B07 API integration is implemented.

- B07 is implemented: `/reports`, fixed `POST /analyses`, read-only `GET /analyses/{run_id}`, loaded-corpus health and typed OpenAPI contracts. [API verification](docs/verification/B07_API.md): 51 offline tests, including 17 API tests and real local HTTP with simulated SDK responses. All 14 old analyses read correctly with no SDK initialization; the 215 calls and 14 analyses are unchanged. Run one worker on 127.0.0.1 without reload. Retain the analysis slot until the worker exits after an HTTP timeout; never claim that a remote call was forcibly cancelled. B08's development comparison is complete; B09 is complete locally; B10 is next.

- CI is defined in `.github/workflows/ci.yml`: one credential-free Ubuntu job with locked setup, hash-pinned FinQA inputs and offline checks. Keep workflow formatting scope aligned with README. Hosted-run acceptance is tracked in `docs/verification/CI_WORKFLOW.md`; local Linux validation alone is not a hosted result.

- B08 preparation: `app/service.py:execution_identity()` records `fixed-execution-v1`, named application/dependency hashes and an owned effective-settings/runtime snapshot before search/generation. Historical records are not migrated. Preserve separate prompt/corpus/index identities; restart after source/dependency edits. [Verification](docs/verification/B08_EXECUTION_IDENTITY.md): 62 offline tests, 14 old analyses readable, journal unchanged. B08's measured development comparison is now complete; B09 is complete locally; B10 is next.

- B08 comparison, verified 9 November: `evals/analysis.py` plans read-only by default, runs lexical/semantic only with `--live`, scores after execution and compares matched saved reports. [Evidence](docs/verification/B08_WORKFLOW_EVALUATION.md): ten development positives/two negatives per method, paced lexical 8/10 vs semantic 6/10; 503 failures remain. Keep failed unpaced runs, unknown costs and quota/storage blocks. Sequential evaluator pacing is 12 generation RPM based on journal history; it is not cross-process reservation or an HTTP rate limiter. Current tests: 72. Do not bypass allowance failures; prepare reserved report groups before B13. No broader accuracy or solved provider reliability is claimed.

- B09, verified 10 November: `app/static/` is served at `/` and `/static/` by `app/main.py`. Same-origin JS uses existing JSON routes; source strings use textContent, saved lookup/bookmarks use GET only, new work requires explicit POST. Preserve backend values/precision; use a context date as the displayed period only when its year matches the recorded year. [Verification](docs/verification/B09_EVIDENCE_INTERFACE.md): 74 offline tests, twelve Edge browser checks, real saved-result preview and unchanged project journals. Browser checks are task-local, not a CI browser job. No UI framework/dependency/build step. B10 is next.

- B10, 23 November: `app/agent.py` / `prompts/agent.md` implement explicit native search/read/calculate mode: four generations, six tools and two searches maximum. Scope/method are immutable; only read evidence permits calculation using the original question. SDK Content/signatures stay in memory; sanitized events/calls are saved. Shared generation pacing lives in `app/llm.py`. `evals/agent.py` plans read-only and rejects oversized campaigns before client initialization. [Evidence](docs/verification/B10_BOUNDED_AGENT.md): 88 offline tests, C01 504 and successful explicit follow-up. Fixed stays default. Broader comparison is pending; B10 stays open/In progress. Browser form remains fixed; API/CLI agent mode is explicit. Do not present one repeated question as broad accuracy.

- B10 follow-up, 24 November: published d1434b1 CI run 45240820878/job 137924659753 passes 88 tests. C02 adds a correct fixed 2.89% and agent HTTP 504; the declared stop rule prevented C07/C10/retries. `bounded-agent-v2` changes only search previews: kind plus table Columns/Row lines capped at 400; text remains 200. Retrieval, permissions, prompts, calculator and limits are unchanged. All 89 offline tests pass, including the preview/read-boundary regression. [Evidence](docs/verification/B10_COMPARISON.md) separates the v1 live failure from the offline v2 correction; do not claim the preview change cures 504s or improves live accuracy. Broader comparison stays pending and fixed stays default.

## Development and verification

- Use Python 3.14.5 and the project `.venv/`. Manage dependencies in `pyproject.toml` and preserve exact resolutions in `uv.lock`; use locked installs. Follow README commands with ordinary `git` and `uv` executables.
- Prefer standard-library functionality and small readable functions. Keep one local Python application; introduce abstractions only for a demonstrated requirement.
- Keep comments concise and focused on non-obvious decisions, constraints and trust boundaries. Preserve useful function parameter/return docstrings. Keep beginner walkthroughs in the ignored private workflow guide rather than adding line-by-line explanations to application code.
- Run checks proportionate to the change. Preserve executable checks for data separation, numeric conventions and trust boundaries. Do not rewrite numerical fixtures or measured results to make a check pass.
- Ruff lint covers the codebase; formatting covers `app/`, environment/provider/source-case/tool/corpus/index/search/analysis/evaluation commands and their tests. Avoid unrelated reformatting of verified reference tooling.
- The offline FinQA verifier uses assertions and rejects `-O`. Runtime API/provider/domain validation must use explicit validation and exceptions.
- Record actual commands, results, limitations and relevant versions. Keep failures in evaluation denominators and distinguish simulated from live model calls.
- Maintain [IMPLEMENTATION_LOG.md](docs/verification/IMPLEMENTATION_LOG.md) after each meaningful step: purpose, changed files, actual commands, observed results, failures/fixes and next work. Keep secrets and private career information out of the log. Identify reconstructed history rather than inventing an exact transcript.
- Keep shared Git history intact. Leave changes reviewable and keep generated data, environments, credentials and execution traces out of commits.

## Data and trust boundaries

- Raw FinQA contains annotations. It is preparation input only, never application inference input.
- Source-only exports allow exactly `filename`, `pre_text`, `post_text`, `table` and `table_ori`. Preserve complete context, numbers, headers, units and periods.
- `evals/` and `docs/verification/` contain reference answers and evidence coordinates. Exclude both from inference ingestion, corpus construction and model context.
- The evaluator forwards only the question and explicit user scope to the shared analysis service. Never derive retrieval filters or supplied evidence from gold annotations.
- Validate stable cell/source IDs and resolve operands from source data. Calculate approved operations using `Decimal`; never execute generated Python, SQL or `eval`.
- B03 cell IDs use `filename#table[row][column]` with zero-based coordinates against `table_ori`. The source-case pilot uses the original table explicitly; preserve this meaning when preparing the corpus.
- Prepared inference tables use original values in both `table` and `table_ori`; keep normalization audits outside inference artifacts. Load prepared JSON through its fingerprint/schema/cell/chunk checks and build indexes only from that source-only artifact.
- Preserve source attribution, license notices and provenance. Record and resolve table-normalization conflicts before indexing; retain report groups when splitting evaluation cases.

## Operational limits

- Bind the service to localhost for the current release scope. No unrestricted URL/file ingestion, shell tools, arbitrary PDF/OCR pipeline or distributed deployment is required.
- Use `app/llm.py` for every SDK request; all provider, source-case and native-tool commands share it. It records calls in `data/local/runs.sqlite`, reserves allowances against a €25 local limit and retains unknown usage. Do not bypass or reset that journal. Keep actual billing unknown unless verified. Apply deadlines, output-token bounds, retry limits and usage accounting to every request; the HTTP analysis wait is bounded, but running threads and already submitted remote calls cannot be forcibly stopped. Preserve cooperative stage checks and retain the active slot until the worker exits.
- Keep cumulative hosted-AI spending strictly below €30. Preparation, evaluations, errors and retries count toward this limit. Local estimates are not a guaranteed provider billing cap.
- Build indexes from the validated prepared artifact. Use the current-version pointers and `app/storage.py` loader; reject corpus/model/file/row mismatches. Reuse the content-addressed embedding cache; missing vectors require `--live`, and cache-only builds/checks must make no model requests. Run one builder at a time.
- Pacing uses 80 RPM and a 24,000/minute byte-based allowance proxy; actual embedding usage remains unknown. Local file-write retries are bounded and separate from disabled SDK/network retries. Preserve returned vectors before progress-record updates.
- Retrieval uses `app/retrieval.py` and the validated index loader. Keep explicit scope before top-k and references out of search inputs. In retrieval evaluation, filesystem/SQLite storage errors stop further searches across the entire campaign; retain unattempted query/method entries as blocked in scoring denominators. Query embeddings use `data/local/query-embeddings.sqlite`; document cache/bundles remain immutable. The CLI/evaluator require `--live` for missing query vectors. Retain failures in evidence metrics and distinguish retrieval coverage from answer correctness.
- Fixed analysis makes one search and at most one generation. Preserve the same shared service for CLI/API/evaluations; keep reference loading in evaluators after execution. Save accepted runs in the journal's `analyses` table without overwriting `calls`. Unknown cells fail; unknown units, scales or periods cannot become numerical successes. Keep the current conservative source-format policy explicit, and preserve baseline failures when comparing variants.
- Introduce the agent only after the fixed baseline is measured. Initial ceiling: four generation calls and six tool calls, including at most two searches; enforce limits in code.
- Minimize provider payloads, redact secrets from traces and escape displayed source content. Guardrails supplement explicit permissions and boundary validation.

## B11 offline baseline — 24 November 2026

B11 is active/In progress; B10 stays open/Ready with broader comparison pending. The published preview baseline d3d1c7e passes hosted CI (89 tests). Local B11 has 92 passing tests and a separate Edge rendering check. See [robustness evidence](docs/verification/B11_ROBUSTNESS.md). New source-only synthetic variants and scenario recipes live under `evals/cases/`; never ingest them into the production corpus. Their simulated SDK responses verify code controls, not live model injection resistance. Both missing components are removed so subtraction cannot reconstruct the requested value; scope tests retain a duplicate outside the permitted report. No production code, data, budget settings or dependencies changed. Keep live trials and final B11 acceptance pending; do not infer that scripted abstention proves model behavior. README/CI formatting now includes both robustness scripts (36 files total). The optional browser script requires temporary Playwright and installed Edge, and is excluded from unittest discovery and CI execution.
