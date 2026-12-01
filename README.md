# FigureTrail

Answer numerical questions about public reports with traceable evidence. Find the values, identify their units and periods, calculate a percentage ratio or change, and show the source cells behind the result.

The design combines retrieval, structured LLM selection and deterministic calculation with `Decimal`. The model selects evidence; source data and application code supply the operands and result.

## Project status

**Active development — implementation and local checks reviewed on 24 November 2026.**

| Component | Status |
|---|---|
| Data references | 10 FinQA cases verified: cells, units, periods, formulas and results |
| Prepared corpus | 20 contexts, 186 chunks and 243 original cells; offline preparation verified |
| Search bundle | SQLite/FTS5 plus an aligned 186 × 768 matrix; 184 distinct cached document embeddings |
| Reproducibility | Isolated Python environment, locked dependencies and repeatable checks |
| API | Health, report listing, analysis submission and saved-result lookup with typed OpenAPI contracts |
| Frontend | Evidence workspace at `/`: question/scope, calculations, source excerpts, saved lookup and explicit failure states |
| Provider connection | Gemini SDK connection verified: one structured response and one 768-dimension embedding |
| Source-case pilot | Three matching operation/cell selections; 0.950 s median; one observed missing-period abstention |
| Native tool check | One validated `read_evidence` request and local execution; model request took 1.302 s |
| Retrieval | Lexical/semantic comparison measured on ten development questions; complete proof@5: 9/10 and 10/10 |
| Numerical analysis | Fixed CLI workflow with source validation, Decimal calculation and initial evaluation; provider latency/timeouts remain limitations |
| Tools and operations | Provider/analysis journals, local allowances and bounded agent events implemented; fuller observability planned |
| Delivery tracking | [Repository issues](https://github.com/FekherJ/FigureTrail/issues): B01–B09 closed/Done; B10 implemented with C01/C02 development evidence, broader comparison pending; B11 offline robustness verified, live cases pending; B12–B13 pending |

Existing checks validate reference data, the HTTP foundation, a controlled LLM source-selection pilot and retrieval evidence coverage. Initial fixed-workflow evaluation is documented below, including provider failures. All ten questions are curated development cases; reserved-case performance remains unmeasured. B08 evaluation is implemented and measured on these development cases: lexical 8/10 correct, semantic 6/10 in the matched paced pair. Semantic proof coverage is higher, while provider failures and unit-context limits remain. B09's evidence UI is implemented. B10 adds explicit agent mode and limited C01/C02 evidence; broader comparison remains pending.

## How the application fits together

The target workflow is **question → retrieve report evidence → LLM selects cells and an operation → Python validates and calculates → result with sources**.

The backend lives in `app/` and runs as one local Python service. FastAPI handlers receive HTTP requests; corpus/index storage and retrieval already have shared modules. The shared analysis service now connects them to generation, validation and calculation. The same backend serves a plain HTML/CSS/JavaScript workspace at `/`. Gemini runs remotely and is called by Python; its API key stays out of the browser.

The backend exposes health, report listing, fixed/agent analysis and saved-result lookup. HTTP, CLI and evaluation paths reuse the same analysis service. The browser calls these same endpoints; it does not calculate answers or hold a provider key. See the [architecture](docs/architecture/ARCHITECTURE.md) for the target design.

![Evidence workspace displaying a saved live result](docs/verification/assets/b09-live-result.png)

*Saved live analysis reopened without a new model request.*

## Setup and run

Verified environment: **Windows, Python 3.14.5, uv 0.11.14**. Run commands from the repository root.

```powershell
python3.14.exe -m venv .venv --without-pip
uv sync --locked --no-build
uv run --locked python -B -X utf8 scripts/check_environment.py
uv run --locked python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

`.venv/` isolates the project's Python interpreter and packages. It is separate from a `.env` configuration file; this project does not automatically load `.env` files. `uv run` uses the project environment without manual activation. In VS Code, select `.venv\Scripts\python.exe` as the interpreter.

`uv.lock` records resolved versions. `--locked` prevents implicit lockfile changes; `--no-build` uses prebuilt distributions. The first download requires internet access. The examples use PowerShell, the verified Windows shell; it launches the application and does not determine its architecture.

In the commands below, `python -m` runs a Python module, `-B` skips bytecode-cache files, and `-X utf8` selects UTF-8 text handling. `--live` is the provider scripts' explicit opt-in for real hosted requests; offline checks do not require it.

In another terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

```json
{"status":"ok","corpus_version":null}
```

This example is a fresh checkout without an index. With a valid prepared/index bundle, startup loads it and health returns its corpus hash. Partial or invalid bundles fail startup. Health reports process availability, not provider readiness or answer quality. The schema is available at `/openapi.json`, with interactive documentation at `/docs`. The server listens on `127.0.0.1`; press **Ctrl+C** to stop it. This foundation requires no provider key.

## Use the evidence workspace

After starting the server, open `http://127.0.0.1:8000/`. Enter a question, search all reports or choose one, then submit. The page shows the server's result/formula, original values and periods, linked source cells, expandable excerpts and execution details. New submissions use the configured backend model API.

Use **Open a saved analysis** or a `?run=<execution-id>` bookmark to read an existing local result without model requests. Provider errors, missing evidence and unfinalized runs are shown explicitly. Source text is displayed as text, including HTML-like content. Dates are shown as the period only when their year matches the recorded period year; full context remains in execution details.

The page requires no Node runtime, frontend build or browser provider key. It uses the same local origin as FastAPI and works on desktop/mobile. No original PDF viewer, document upload, conversation state or agent UI is included. With no prepared index, the page still loads and explains report unavailability. See [verification and screenshots](docs/verification/B09_EVIDENCE_INTERFACE.md).

## Check the provider connection

Configure `GEMINI_API_KEY` in your local environment using [Google's key setup instructions](https://ai.google.dev/gemini-api/docs/api-key). Keep its value out of commands, Git and screenshots. The check reads this variable explicitly; `.env` files are not loaded automatically.

```powershell
uv run --locked python -B -X utf8 -m scripts.check_provider --live
```

This explicit live command makes at most two model requests: a small JSON response and one text embedding. It uses a 20-second transport timeout, a 64-token generation ceiling and no automatic retries. The first failure stops the check. Without `--live`, it refuses to send requests. Local records go under the ignored `data/local/provider-checks/` directory. No billing settings are changed. [Observed free-tier quotas](docs/verification/B03_ACCOUNT_LIMITS.md) are recorded separately; actual charges remain unverified.

On 25 October 2026, both checks passed: **1.015 seconds** for the structured response and **0.376 seconds** for the embedding. These are single-request connection measurements, not report-analysis or RAG benchmarks. See the [results and limitations](docs/verification/B03_PROVIDER_CONNECTION.md).

## Run the controlled source-case pilot

After preparing the source data below and configuring the key, these explicit live commands repeat the Canada-production case and check a missing-period variant:

```powershell
uv run --locked python -B -X utf8 -m scripts.run_source_case --live --repetitions 3
uv run --locked python -B -X utf8 -m scripts.run_source_case --live --scenario missing-period
```

Gemini proposes the operation and ordered cell IDs; Python validates and resolves source values. The original-table context is supplied directly, so this is a feasibility test before retrieval. The evaluator reads expected references after the requests. This historical pilot checks selection only; the current B06 service also performs numerical calculation.

Observed: three matching selections of Canada 60 / total 243 MMBoe, with a **0.950-second median**, and one `insufficient_evidence` response for 2035. These results cover one development example and one negative variant. See the [pilot evidence](docs/verification/B03_SOURCE_CASE.md).

The shared provider module records calls in the ignored `data/local/runs.sqlite`. It reserves allowances before requests against a €25 local limit, retains unknown usage and disables automatic retries. Allowances are conservative estimates, not provider charges or a guaranteed billing cap. Full commands, decisions and troubleshooting are in the [implementation log](docs/verification/IMPLEMENTATION_LOG.md).

## Check a native tool call

The B03 compatibility command exposes one allowed `read_evidence` function for the supplied report:

```powershell
uv run --locked python -B -X utf8 -m scripts.check_tool_call --live
```

Gemini chooses cell IDs in a native function call. Python validates the name and arguments, then reads the original source values. The command makes at most one model request and one local read. It does not continue the conversation or run an agent loop. Observed: the correct Canada/total cells, values 60 and 243, and a 1.302-second model request. See the [verification and limits](docs/verification/B03_TOOL_CALL.md).

## Prepare the data

[FinQA](https://github.com/czyssrs/FinQA) supplies public text and tables with evaluation annotations. On a fresh checkout, download the raw file and generate separate exports:

```powershell
New-Item -ItemType Directory -Force -Path data/raw | Out-Null
Invoke-WebRequest -UseBasicParsing -Uri 'https://raw.githubusercontent.com/czyssrs/FinQA/0f16e2867befa6840783e58be38c9efb9229d742/dataset/dev.json' -OutFile data/raw/finqa-dev.json
uv run --locked python -B -X utf8 scripts/inspect_finqa.py --case all
```

If the raw file already exists, keep it and run the export command. Its hash is checked before processing. A source change requires a provenance review.

Source exports contain only `filename`, `pre_text`, `post_text`, `table` and `table_ori`. Questions, answers, programs and annotated evidence remain in evaluation references. All ten cases are development cases. The original report PDFs have not been inspected.

## Prepare the corpus

The [pinned source selection](data/finqa-corpus-selection.json) includes the ten reviewed contexts and ten additional contexts. Build the source-only artifact and verify it without model requests:

```powershell
uv run --locked python -B -X utf8 -m scripts.prepare_corpus
uv run --locked python -B -X utf8 -m scripts.prepare_corpus --check
```

Verified output: 20 report contexts, 186 chunks and 243 cells. Original tables are authoritative; normalized dash-to-2014 conflicts are recorded separately and retain missing values. Chunks preserve headers and adjacent context, with links to full parent sources. Generated artifacts are ignored by Git. The completed SQLite/vector bundle is built in the next section; the API loads the current validated bundle at startup. See the [verification report](docs/verification/B04_CORPUS_PREPARATION.md).

## Build and verify the search bundle

After corpus preparation, configure `GEMINI_API_KEY` for the first live build:

```powershell
uv run --locked python -B -X utf8 -m scripts.build_index --live
uv run --locked python -B -X utf8 -m scripts.build_index --check
```

The builder embeds each distinct chunk input once, caches completed vectors and publishes SQLite/FTS5, a float32 matrix and a versioned manifest only after validation. The first build is paced and may take several minutes. Missing vectors require `--live`; `uv run --locked python -m scripts.build_index` rebuilds from cache without a key or hosted requests. Repeating `--live` also reuses existing vectors.

Verified: 186 aligned rows, 768 dimensions, 184 distinct inputs and a cached rebuild at 0.394 s internally with zero requests. A Windows progress-file interruption was fixed and resumed; its extra request is retained in the [build evidence](docs/verification/B04_INDEX_BUILD.md). Usage/charges remain unknown where unreported. Generated bundles, caches and journals are ignored by Git. Run one builder at a time and preserve `data/local/runs.sqlite`.

## Search and compare retrieval

After building the index, lexical search runs locally without a provider key:

```powershell
uv run --locked python -B -X utf8 -m scripts.search "What percentage of Devon production comes from Canada?" --k 5
uv run --locked python -B -X utf8 -m evals.retrieval
```

The CLI returns source excerpts, scores and cell IDs. Lexical search matches words using SQLite FTS5/BM25; semantic search compares a question embedding with the document vectors. Lower BM25 scores and higher cosine scores rank first. Repeated `--report-id` options apply explicit known report groups before top-k; otherwise the full corpus is searched.

For the ten-question semantic comparison, configure `GEMINI_API_KEY` and explicitly allow missing query embeddings once, then replay from cache:

```powershell
uv run --locked python -B -X utf8 -m evals.retrieval --mode compare --live
uv run --locked python -B -X utf8 -m evals.retrieval --mode compare
```

The first command plans at most ten missing query embeddings; document embeddings are reused. The second requires all query inputs cached and sends zero model requests. Search and retrieval-evaluation commands explicitly close each SDK client they create, including on failure. The [CI workflow](.github/workflows/ci.yml) runs the offline checks on pushes and pull requests; the [first hosted run](https://github.com/FekherJ/FigureTrail/actions/runs/41318662604) passed all 58 tests. The [hosted deliberate-failure run](https://github.com/FekherJ/FigureTrail/actions/runs/41332322419) failed as intended; the [restored-green run](https://github.com/FekherJ/FigureTrail/actions/runs/41332673328) passed all 58 tests, completing hosted CI acceptance. See [CI verification](docs/verification/CI_WORKFLOW.md). Add `--method semantic --live` to the search command for a new question; subsequent identical questions can omit `--live` and the key. Query vectors are cached separately in ignored `data/local/query-embeddings.sqlite`; all live calls retain the shared provider journal and allowance controls.

Measured on ten development questions over all 186 chunks: lexical recall@5 **95%**, complete proof **9/10**; semantic recall@5 **100%**, complete proof **10/10**, with a **0.423 s** median including live query embedding. Semantic at k=5 is the provisional B06 choice; lexical does better at k=3. Cached replay reproduced every ranking and score without requests. Complete proof means both operand cells are present, not that an answer is correct. See [comparison, difficult cases and limits](docs/verification/B05_RETRIEVAL.md) and [machine-readable evidence](docs/verification/B05_RETRIEVAL_RESULTS.json).

## Run a fixed analysis

The fixed workflow retrieves five candidate chunks, asks Gemini for two source cell IDs and an operation, validates source context, then calculates with Decimal. After the documented setup and cache creation, configure `GEMINI_API_KEY` and explicitly enable hosted requests:

```powershell
uv run --locked python -B -X utf8 -m scripts.analyze "In Devon's estimated 2008 production table, what percentage of total production in MMBoe comes from Canada?" --live
```

Each execution uses one retrieval and at most one generation; a new semantic question may also need an embedding. Use `--method lexical` for local word-based retrieval, or repeated `--report-id` options for explicit known report groups. Without `--live`, the command refuses requests. Results and evidence are saved in the `analyses` table of ignored `data/local/runs.sqlite`; provider requests retain the existing shared budget journal. Source cells, units/scales, explicit periods and positive denominators are checked. Unsupported or ambiguous context produces no numerical answer.

New analysis records use `fixed-execution-v1`: a named SHA-256 manifest of all top-level `app/*.py` files plus `pyproject.toml`, `uv.lock` and `.python-version`, with an owned snapshot of workflow/retrieval/embedding/provider/pacing settings and installed runtime versions. Prompt, corpus and index identities remain separate. Historical records retain their original fingerprints and read contract; no migration is performed. Restart after code or dependency edits: file hashes identify on-disk content, not code already imported into a running process. See [execution-identity verification](docs/verification/B08_EXECUTION_IDENTITY.md).

Current examples include **24.69%** for Canada's estimated production share and **−7.44%** for a signed revenue change. The initial ten-case campaign produced **5 correct answers, 1 conservative abstention and 4 provider HTTP 504s**; both negative checks returned the expected outcome. After removing exact duplicated source context, two bounded follow-ups succeeded in **15.1 s and 19.2 s**. These follow-ups do not replace the original failures or establish a full current-version score. Provider responsiveness and reliability remain limitations.

The current evaluator plans either retrieval variant without requests; `--live` explicitly allows at most twelve generations and any missing query embeddings. Every live rerun consumes quota and is recorded. See [workflow verification and supported formats](docs/verification/B06_FIXED_WORKFLOW.md) and [full measured evidence](docs/verification/B06_FIXED_WORKFLOW_RESULTS.json). The analysis API and evidence interface are implemented.

## Evaluate the fixed workflow

Print read-only allowance plans first:

```powershell
uv run --locked python -B -X utf8 -m evals.analysis --method lexical
uv run --locked python -B -X utf8 -m evals.analysis --method semantic
```

Add `--live` only to run a campaign whose worst-case reservations fit the local limit. Missing semantic query embeddings are included in the plan. Generation pacing uses recent shared-journal history at 12 RPM; a 429 stops the remaining cases without automatic retries. Run one campaign at a time. Saved reports can be compared offline with `--compare-results LEXICAL_JSON SEMANTIC_JSON`; cases, data, prompts, code, settings and scoring/pacing policies must match except for retrieval method.

Measured on the same ten development positives and two negatives:

| Paced variant | Correct answers | Complete proof@5 | Correct negative outcomes | Positive provider failures |
|---|---:|---:|---:|---:|
| Lexical | 8/10 | 9/10 | 2/2 | 0 |
| Semantic | 6/10 | 10/10 | 1/2 | 2 HTTP 503 |

The first unpaced semantic run's five 429s and one 503 are retained separately. The paced pair had no 429s; 503 failures remain. Higher evidence coverage did not produce better answers in this sample. Median positive-attempt latency was 1.109/1.602 s, including failures and excluding campaign pacing; the semantic batch also waited 13.461 s for quota headroom. No reserved-case accuracy or general latency guarantee is claimed. The API keeps its existing provisional semantic default. See [protocol, failures and detailed error analysis](docs/verification/B08_WORKFLOW_EVALUATION.md).

Actual case counts remain ten development positives and two negatives; the optional larger split is deferred. The cumulative local allowance is EUR 15.5512000; actual billing is unknown. A full further twelve-generation campaign currently exceeds the remaining worst-case allowance, so do not bypass the plan/guard.

## Use the analysis API

After the corpus/index build, configure `GEMINI_API_KEY` in the server environment and restart the server. Run one worker without reload:

```powershell
uv run --locked python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

`GET /reports` lists known report groups. In another terminal, submit an explicit hosted inference request:

```powershell
$body = @{
    question = "In Devon's estimated 2008 production table, what percentage of total production in MMBoe comes from Canada?"
    report_ids = @('DVN/2007')
    mode = 'fixed'
} | ConvertTo-Json
$analysis = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/analyses -ContentType 'application/json' -Body $body
$analysis.calculation
Invoke-RestMethod "http://127.0.0.1:8000/analyses/$($analysis.run_id)"
```

Omit `report_ids`, or set it to `null`, to search the full corpus. Fixed semantic k=5 remains default. Explicit `mode: "agent"` selects the bounded loop. Fixed permits one missing query embedding and at most one generation; agent mode permits four generations and two searches, potentially creating query embeddings, through the shared journal. It is the explicit live operation; GET routes and startup make no AI calls. Stored-result lookup returns recorded evidence and versions without rerunning inference. `/docs` describes strict inputs, typed results and errors.

Questions are limited to 2000 characters and JSON bodies to 32,768 bytes. Unknown scope/mode/fields return 422 before provider initialization. Completed non-answer states use HTTP 200; technical failures use 5xx, and concurrent/budget-blocked work uses 409. Browser Origin must match the local server origin. No public authentication or arbitrary ingestion is implemented.

The API bounds its analysis wait to 60 seconds and passes remaining time to pacing and SDK calls. If a worker outlives that wait, the response carries its run ID and the only analysis slot remains occupied until it stops; lookup may briefly show `started`. Python cannot forcibly cancel an already submitted remote request. See [API contracts, verification and limits](docs/verification/B07_API.md).

## Run the bounded agent

Gemini selects one native action at a time: `search_evidence`, `read_evidence`, then validated `calculate` or structured abstention. Python enforces original scope, read-cell access and shared source validation. Ceilings: four generations, six tools and two searches.

```powershell
uv run --locked python -B -X utf8 -m scripts.analyze "In Devon's estimated 2008 production table, what percentage of total production in MMBoe comes from Canada?" --mode agent --live
uv run --locked python -B -X utf8 -m evals.agent --case-id C01
```

The first command is live. The second only prints a worst-case paired plan; add `--live` only for an affordable declared campaign. Without case IDs it plans all ten development questions, currently above the allowance. API clients may set `mode: "agent"`; the browser form remains fixed, while saved agent runs can be opened through lookup.

C01 retains an agent 504 and a successful separate follow-up. Fixed succeeds twice; the successful agent takes 17.88 s versus 3.19 s for fixed. This is one repeated question, not a broad quality comparison. Fixed remains default; broader B10 comparison is pending. See [implementation, trace and limits](docs/verification/B10_BOUNDED_AGENT.md).

The later C02 pilot returned correct 2.89% in fixed mode but an agent HTTP 504; remaining live pilots stopped. Version 2 now previews table headers/rows rather than repeated introductions. This preview change is verified offline; its live impact is unmeasured. See [selected comparison and preview fix](docs/verification/B10_COMPARISON.md).

## Run checks

After preparing the data:

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check app scripts/check_environment.py scripts/check_provider.py scripts/run_source_case.py scripts/check_tool_call.py scripts/prepare_corpus.py scripts/build_index.py tests/test_provider_connection.py tests/test_source_case.py tests/test_tool_call.py tests/test_corpus.py tests/test_index.py scripts/search.py evals/retrieval.py tests/test_retrieval.py scripts/analyze.py evals/analysis.py tests/test_analysis.py tests/test_analysis_evaluation.py tests/test_api.py tests/test_cli_lifecycle.py evals/agent.py tests/test_agent.py tests/test_agent_evaluation.py tests/test_robustness.py tests/browser_robustness.py
uv run --locked python -B -X utf8 scripts/inspect_finqa.py --case all --check
uv run --locked python -B -X utf8 -m unittest discover -s tests -v
```

Verified results: **10 valid cases and 3 passing negative tests**. The tests reject the wrong year, confusion between ratios and percentages, and answers leaked into source exports. The verifier rejects Python's `-O` mode because it disables assertions.

All **92 offline tests** pass locally. Twenty API tests cover typed results, read-only lookup, validation, local request restrictions, single-analysis concurrency, deadlines and simulated provider/storage failures. One starts a real local Uvicorn HTTP server with simulated SDK responses. Two UI-serving tests cover key-free assets, fresh-checkout behavior and file boundaries. Twelve separate Edge interaction checks cover rendering, saved lookup, failures, hostile HTML, waiting and mobile layout; see [UI verification](docs/verification/B09_EVIDENCE_INTERFACE.md). Fixed-analysis tests cover source arithmetic, units/periods/scales, accessible cells, outcomes, durable records and failure-aware scoring. Four execution-identity tests cover code/dependency changes, effective settings, secret exclusion, legacy lookup and missing-input rejection before model work. Evaluator tests also cover evidence/unit/year scoring, nonfinite values, matched reports, read-only plans, unknown costs, generation pacing and storage/quota stopping. Retrieval tests cover literal query handling, scope before top-k, cosine/cache behavior, invalid requests, evaluator separation and failure-aware metrics. A filesystem or SQLite storage error stops the retrieval campaign: the triggering entry is failed and every remaining query/method entry is blocked without another search. Blocked entries remain in metric denominators; `blocked` is reported separately as a subset of the existing non-passing `failures` count. Index checks cover cached rebuild/resume, file-lock recovery, pacing/restart history, cache corruption and mismatched SQLite/FTS/vector rows and configuration. Corpus checks cover source isolation, deduplication, original values/context, repeatable artifacts and rejection of inconsistent input/output. Native-tool tests also cover eleven response/execution cases and a simulated quota failure. The provider tests additionally simulate quota errors on both SDK endpoints and verify credential exclusion, retained unknown usage, source/plan boundaries, invented cells and a budget block before network access. CLI lifecycle tests verify SDK cleanup on success, provider/pacing setup failures, provider errors and storage failures, plus operation without a client for lexical/cached paths. Ruff checks lint across the codebase and formatting in the application, current preparation/provider/index/search/evaluation commands and their tests. FinQA verification also runs with the Python standard library alone. These checks are separate from live development retrieval/workflow evaluations and future reserved-case measurements.

## Continuous integration

[CI](.github/workflows/ci.yml) defines one Ubuntu 24.04 job: pinned Python/uv, locked dependency installation, hash-verified FinQA setup, source-only exports, lint, formatting and offline tests. It uses no model credentials and makes no hosted inference calls. An isolated local Ubuntu run passed all 58 tests; an intentionally failing temporary test returned exit code 1. The [GitHub-hosted run](https://github.com/FekherJ/FigureTrail/actions/runs/41318662604) passed all 58 tests; the [hosted deliberate-failure run](https://github.com/FekherJ/FigureTrail/actions/runs/41332322419) failed as intended; the [restored-green run](https://github.com/FekherJ/FigureTrail/actions/runs/41332673328) passed all 58 tests, completing hosted CI acceptance; see [verification and acceptance steps](docs/verification/CI_WORKFLOW.md).

The later [identity baseline run](https://github.com/FekherJ/FigureTrail/actions/runs/42684643190) passes all 62 tests. The [published B08 baseline](https://github.com/FekherJ/FigureTrail/actions/runs/42689851809) passes all 72 tests. The [published B09 run](https://github.com/FekherJ/FigureTrail/actions/runs/43271600822) passes 74 tests. The [published B10 run](https://github.com/FekherJ/FigureTrail/actions/runs/45240820878) passes 88 tests. The [published preview run](https://github.com/FekherJ/FigureTrail/actions/runs/45464954673) passes 89 tests. B11 now passes 92 tests locally; its hosted result awaits publication.

## Repository layout

```text
app/                    HTTP, contracts, retrieval, fixed service, calculator, storage and Gemini
app/static/             Same-origin evidence workspace: HTML, CSS, JavaScript and icon
prompts/                Versioned model instructions
scripts/                Data preparation, search/analysis commands and provider checks
tests/                  Automated tests
evals/                  Question fixtures, separate references and retrieval/workflow evaluators
data/                   Pinned source selection, local sources, provenance and license notice
docs/architecture/      Design, contracts and technical decisions
docs/Backlog/           B01–B13 roadmap and reference cases
docs/verification/      Verification reports, results and limitations
```

Downloads, generated exports, execution records and `.venv/` are excluded from Git. Application modules are added with their first working feature.

Architecture, backlog, curated verification evidence and `AGENTS.md` are shared engineering documents. Keep personal notes and non-public documents in the ignored `private/` directory or `*.local.md` files. Generated document exports belong in ignored `output/` or `outputs/` directories; temporary work belongs in `tmp/` or `work/`. Ignore rules do not remove files already tracked by Git.

## Explicit robustness browser check

The standard offline suite includes three source/permission integration tests. The ten-scenario catalog also maps existing guardrail tests and one separate real-browser check; it is not ten live-model trials.

With Microsoft Edge installed, run the optional browser check using temporary tooling:

```powershell
uv run --locked --with playwright==1.65.0 python -B -X utf8 tests/browser_robustness.py
```

This serves temporary synthetic data on localhost, displays a saved result generated by simulated SDK responses and checks that hostile question/source/row-label HTML stays inactive. It makes no hosted model requests and changes no project data or dependency files. Playwright downloads require internet on first use; it is not a project dependency or part of CI. See [B11 evidence](docs/verification/B11_ROBUSTNESS.md) for limits.

## Design principles

- **Evidence before calculation:** validate cell references, units and periods, then calculate deterministically.
- **Independent evaluation:** keep annotations and verification reports out of the inference corpus.
- **Measured comparisons:** compare lexical retrieval, semantic retrieval and a bounded agent under the same conditions.
- **Controlled execution:** enforce tool permissions and record call limits, costs, errors and versions.

Use clear, concise English for project documentation, diagrams, comments, diagnostics and GitHub issues. Preserve original source quotations and technical identifiers. Do not rewrite source evidence to improve its wording.

The B03 pilot uses Google's Gemini Developer API: `gemini-3.5-flash-lite` for generation and `gemini-embedding-2` for embeddings, starting on the free tier. See the [provider decision](docs/architecture/PROVIDER_SELECTION.md). Model access, SDK compatibility, the source-selection contract, one-case latency and the provider allowance journal are verified. [Free-tier project quotas](docs/verification/B03_ACCOUNT_LIMITS.md) are recorded from AI Studio. The [bounded native tool check](docs/verification/B03_TOOL_CALL.md) also passed. B03–B07 functionality is complete within documented limits; broader reliability checks remain planned.

## Next milestone

B01–B09 functionality is complete at the documented scope: B08 measures ten development positives/two negatives, and B09 exposes the fixed workflow through an evidence interface. B10's agent loop is implemented with limited C01/C02 evidence; broader comparison remains pending. B11 is the active item: offline guardrail checks pass; live injection behavior remains unmeasured. Fixed stays default. Provider reliability, broader source coverage and report-disjoint reserved validation remain open before release. The [backlog](docs/Backlog/BACKLOG.md) contains the acceptance criteria and dependencies.

## Documentation

- [Robustness scenarios, missing-evidence variants and browser check](docs/verification/B11_ROBUSTNESS.md)

- [Selected agent comparison and preview fix](docs/verification/B10_COMPARISON.md)
- [Bounded agent and paired pilot](docs/verification/B10_BOUNDED_AGENT.md)
- [Evidence interface and browser verification](docs/verification/B09_EVIDENCE_INTERFACE.md)
- [End-to-end evaluation comparison](docs/verification/B08_WORKFLOW_EVALUATION.md)
- [Fixed workflow, domain limits and live results](docs/verification/B06_FIXED_WORKFLOW.md)
- [Retrieval comparison and difficult cases](docs/verification/B05_RETRIEVAL.md)
- [Architecture and contracts](docs/architecture/ARCHITECTURE.md)
- [Hosted provider and model selection](docs/architecture/PROVIDER_SELECTION.md)
- [Provider connection verification](docs/verification/B03_PROVIDER_CONNECTION.md)
- [Source-case verification](docs/verification/B03_SOURCE_CASE.md) and [implementation log with commands](docs/verification/IMPLEMENTATION_LOG.md)
- [Engineering standards](docs/architecture/AI_PROJECT_BLUEPRINT.md) and [standards review](docs/verification/AI_PROJECT_BLUEPRINT_REVIEW.md)
- [Roadmap and acceptance criteria](docs/Backlog/BACKLOG.md)
- [Data verification](docs/verification/B01_DATA_VERIFICATION.md), [exact results](docs/verification/B01_VERIFICATION_RESULTS.json) and [environment verification](docs/verification/B02_ENVIRONMENT.md)
- [Repository review](docs/verification/STRUCTURE_REVIEW.md) and [contribution instructions](AGENTS.md)
- [FinQA provenance](data/FINQA_PROVENANCE.md) and [license notice](data/FINQA_LICENSE.txt)

The FinQA notice applies to the relevant data. A general license for FigureTrail code has not yet been selected.
