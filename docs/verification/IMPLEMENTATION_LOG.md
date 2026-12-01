# Implementation and reproduction log

**Updated: 25 October 2026. Current step: B03 source-case pilot verified; quota and tool-call checks pending.**

This file records completed work, commands, decisions, observed results and the next handoff. Earlier milestones are summarized from saved verification reports; a complete historical shell transcript is not available. Current source files and linked evidence provide the implementation details. Append new verified steps here rather than inventing missing history.

Commands use PowerShell from the repository root. They contain no credential values. Commands marked **live** send provider requests; reading saved evidence and running offline tests do not. Reproduction commands use `uv run --locked`; the latest execution used the same environment directly through `.venv\Scripts\python.exe` and `.venv\Scripts\ruff.exe`.

## 1. Completed milestones

| Date | Work | Verified evidence |
|---|---|---|
| 24 October | B01: inspect FinQA, separate sources/references, review ten two-cell examples, record periods/units and duplicate contexts | [B01 report](B01_DATA_VERIFICATION.md); ten valid cases and three negative tests |
| 24 October | B02: isolated Python, locked dependencies, FastAPI health/OpenAPI, SQLite FTS5 and NumPy checks | [B02 report](B02_ENVIRONMENT.md) |
| 25 October | Standardize authored repository content and GitHub issues in clear US English; verify issue import | [Structure review](STRUCTURE_REVIEW.md); latest published foundation commit `d5c26ca` |
| 25 October | Select Gemini generation/embedding models using official capabilities, prices and limits | [Provider decision](../architecture/PROVIDER_SELECTION.md) |
| 25 October | Configure local key; install SDK; test structured generation and one embedding | [Connection report](B03_PROVIDER_CONNECTION.md) |
| 25 October | Centralize SDK requests, add selection contract/prompt, SQLite call journal and source-case runner | [Source-case report](B03_SOURCE_CASE.md) and [snapshot](B03_SOURCE_CASE_RESULTS.json) |

The current provider and source-case changes are local. No new commit/push or GitHub status change was made during these two implementation steps. The repository backlog is now [BACKLOG.md](../Backlog/BACKLOG.md); the old French filename is historical. Issue import does not provide recurring Markdown synchronization.

## 2. Inspect and restore the environment

Read [engineering instructions](../../AGENTS.md), [README](../../README.md), [architecture](../architecture/ARCHITECTURE.md), [standards](../architecture/AI_PROJECT_BLUEPRINT.md) and the backlog before editing.

```powershell
git status --short
git log -1 --format='%h %s'
uv sync --locked --no-build
uv run --locked python -B -X utf8 scripts/check_environment.py
```

For a fresh environment only, create it first if `.venv` is missing:

```powershell
python3.14.exe -m venv .venv --without-pip
```

Verified runtime: Windows, Python 3.14.5, uv 0.11.14 and Google GenAI SDK 2.33.0. The latest locked synchronization installed 33 packages; the lockfile includes 34 entries including the project. Existing application dependency versions were preserved.

Dependency-change history, **already completed; do not repeat for ordinary setup**:

```powershell
uv add google-genai --no-build --link-mode copy
uv lock --offline
uv sync --locked --offline --no-build --link-mode copy
```

The first SDK install without `--link-mode copy` failed because the execution sandbox blocked a Windows package launcher. uv rolled that dependency change back. The successful install ran outside that restricted sandbox. `pyproject.toml` was then bounded to `google-genai>=2.33,<3`; `httpx>=0.28,<1` was declared for offline transport tests. `uv lock --offline` recorded the final constraints. Use the committed lockfile on another machine; `--offline` requires cached packages.

An execution-only `UV_CACHE_DIR` override was used to work around sandbox cache permissions. It is not a project setting and is unnecessary on a normal working environment. No custom SDK, agent framework or additional service was introduced.

## 3. Prepare and verify the public data

If `data/raw/finqa-dev.json` is absent:

```powershell
New-Item -ItemType Directory -Force -Path data/raw | Out-Null
Invoke-WebRequest -UseBasicParsing -Uri 'https://raw.githubusercontent.com/czyssrs/FinQA/main/dataset/dev.json' -OutFile data/raw/finqa-dev.json
```

Preserve an existing raw file. Generate exports only if needed, then verify:

```powershell
uv run --locked python -B -X utf8 scripts/inspect_finqa.py --case all
uv run --locked python -B -X utf8 scripts/inspect_finqa.py --case all --check
```

Ten source exports and ten reference exports are separate. Source inputs allow only `filename`, `pre_text`, `post_text`, `table` and `table_ori`. Raw annotations and everything in `evals/` or verification reports stay out of model context. The raw-file hash, numerical conventions and reviewed operands are checked by the existing verifier. See [provenance](../../data/FINQA_PROVENANCE.md).

## 4. Configure the local key

Create a key in Google AI Studio as described in [Google's instructions](https://ai.google.dev/gemini-api/docs/api-key). Start without enabling paid billing. The key was created and configured before the connection tests; its value was never supplied in chat or committed.

For initial Windows configuration, run the first line by itself, paste the key at the hidden prompt, and press Enter:

```powershell
$figuretrailKey = Read-Host "Paste your Gemini API key" -AsSecureString
```

Then run:

```powershell
$env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new('', $figuretrailKey).Password
[Environment]::SetEnvironmentVariable('GEMINI_API_KEY', $env:GEMINI_API_KEY, 'User')
Remove-Variable figuretrailKey
-not [string]::IsNullOrWhiteSpace($env:GEMINI_API_KEY)
```

Expected: `True`, confirming presence only. It does not validate authentication. For an already saved key in an existing terminal that has not inherited it:

```powershell
$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'User')
```

The application explicitly reads `GEMINI_API_KEY`. No `.env` loader is installed. Do not display the key, paste it into a command, include it in an AI prompt or send a screenshot containing it.

## 5. Connection checks and the SDK retry decision

Two authenticated GET requests to Google's documented `/v1beta/models/{model}` endpoints confirmed both selected IDs. They made no generation/embedding requests. The generation metadata advertised `generateContent`; the embedding metadata advertised `embedContent`.

The first live command originally ran as:

```powershell
& '.venv\Scripts\python.exe' -B -X utf8 scripts/check_provider.py --live
```

Observed: one JSON response `{"status":"ready"}` in 1.015 s and one normalized 768-dimension text embedding in 0.376 s. These historical values remain in the connection snapshot.

After moving shared code into `app/llm.py`, use module execution so Python resolves application imports from the repository root:

```powershell
uv run --locked python -B -X utf8 -m scripts.check_provider --live
```

This is an optional **live** connection recheck, not needed to read the existing proof. The refactored version was exercised with offline responses; it was not rerun live during the source-case step.

An offline HTTP 429 test caught an unwanted repeat in the SDK's Interactions adapter: client initialization changed zero attempts to one, and that adapter interpreted the value as a retry count. The implementation uses the supported `generateContent`/`embedContent` paths with **one total attempt**. Offline tests verify one request per error on both paths. No private SDK internals are patched. Recheck this after SDK upgrades.

## 6. Source-case implementation

| File | Responsibility |
|---|---|
| [app/llm.py](../../app/llm.py) | SDK client, shared generation/embedding requests, limits, sanitized errors and cumulative SQLite allowances |
| [app/schemas.py](../../app/schemas.py) | Strict source/plan schemas, original-table IDs and numeric source resolution |
| [cell_selection.md](../../prompts/cell_selection.md) | Versioned instructions for an operation and ordered cell references or abstention |
| [run_source_case.py](../../scripts/run_source_case.py) | Controlled request, source-reference validation and separate post-call reference comparison |
| [check_provider.py](../../scripts/check_provider.py) | Two-request connection diagnostic using the shared module |
| [test_source_case.py](../../tests/test_source_case.py) | Source leakage, invalid states/IDs and a budget block before network access |
| [test_provider_connection.py](../../tests/test_provider_connection.py) | SDK quota failures, no retries, retained unknown usage and credential exclusion |

The source-case pipeline is:

1. Load the existing source-only JSON and validate its five fields and table shape.
2. Render the original table with stable zero-based IDs, preserving headers and all accompanying text. The known normalized dash/`2014` conflict is not rewritten.
3. Load the versioned instruction file. Keep question/source data separate from trusted instructions.
4. Reserve a local allowance and record the call before sending it.
5. Request a schema-bound `CellSelection`, at most 1,000 output tokens, minimal thinking, no automatic tool execution and no retries.
6. Validate the JSON and state-dependent fields. Resolve each selected ID within the supplied original table and require a finite decimal source value.
7. Read the reviewed expected operation and cells **after** the requests; compare outside inference.
8. Save sanitized call metadata and a local result summary, then publish a deliberate evidence snapshot.

`ready` means a proposed selection is available for validation. It is not the final analysis state `success`. The model never provides the numeric operands or result. Runtime calculation and complete unit/period checks remain B06 work.

## 7. Exact live source-case commands and observations

Executed on 25 October 2026 after the offline suite passed:

```powershell
& '.venv\Scripts\python.exe' -B -X utf8 -m scripts.run_source_case --live --repetitions 3
& '.venv\Scripts\python.exe' -B -X utf8 -m scripts.run_source_case --live --scenario missing-period
```

Equivalent locked reproduction commands, both **live**:

```powershell
uv run --locked python -B -X utf8 -m scripts.run_source_case --live --repetitions 3
uv run --locked python -B -X utf8 -m scripts.run_source_case --live --scenario missing-period
```

Observed:

- Canada question: all three runs selected `ratio_percent`, `table[3][4]` then `table[5][4]`. Python resolved 60 and 243 MMBoe from source cells.
- Generation times: 1.056, 0.950 and 0.876 s; median 0.950 s, meeting the written five-second pilot target.
- Missing-period question: `insufficient_evidence`, null operation and no cells in 0.961 s.
- Four live requests; all expected outcomes matched. This is one answerable development example repeated three times plus one negative variant. No benchmark accuracy, retrieval quality or generalization score is established.

No option without `--live` sends a request. The default source-case repetition count is one; the maximum is three. Each completed provider call has its own `run_id`/`call_id`. The runner records unexpected model/reference outcomes rather than replacing them with the reference answer.

## 8. Spending, traces and their limits

`data/local/runs.sqlite` records calls across commands. Each request reserves €1 for generation or €0.01 for an embedding against a €25 local allowance cap. Reservation is atomic and the transaction closes before network access. Unknown usage and interrupted calls retain their allowance. A blocked reservation sends no request and records the block.

The four source-case calls reported 9,631 total tokens. Pricing every token at the highest published generation rate gives a conservative paid equivalent of $0.0240775. The local accounting multiplies such estimates by a planning factor of €2/USD, not a verified exchange rate. The journal currently holds **€0.0681550** in allowances, including €0.02 assigned to earlier connection requests. These are not actual charges. Free-tier eligibility, tax, conversion and provider reporting require separate checks; no billing setting was changed.

The shared module records model/SDK versions, hashes, output, errors, duration, token counters and allowances. Unknown counters stay `null`. It excludes credentials, arbitrary exception messages, raw response bodies and private chain of thought. Input text is represented in the call journal by hashes; the public question appears in the pilot summary.

Transport timeout: 20 s. The source-case command supplies a 60 s deadline and remaining-time request bounds; these are not a guarantee of strict wall-clock cancellation across all transport stages. Full API failure handling and cancellation remain implementation work.

Generated traces remain ignored by Git. Do not delete or reset the journal to bypass the spending limit. Selected sanitized evidence lives in `docs/verification/`; reference answers and these reports are excluded from future corpus ingestion.

## 9. Offline verification and inspection

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check app scripts/check_environment.py scripts/check_provider.py scripts/run_source_case.py tests/test_provider_connection.py tests/test_source_case.py
uv run --locked python -B -X utf8 -m unittest discover -s tests -v
uv run --locked python -B -X utf8 scripts/inspect_finqa.py --case all --check
git diff --check
git status --short
```

The execution used the corresponding `.venv\Scripts\ruff.exe` and `.venv\Scripts\python.exe` commands. Seven offline tests passed before the live pilot. Tests include two SDK endpoint subcases plus the existing B01 guards. A Windows cleanup failure in the initial new test was corrected by explicitly closing SQLite connections; the test suite then passed.

After the pilot, Ruff lint and formatting of nine selected files passed, the lockfile check passed, and the provider test passed again with an additional unknown-usage allowance assertion. Documentation checks validated 98 local links with exact filename case. Code/prompt hashes matched the measured snapshots and all four model inputs were reconstructed from current source files. Twenty-two protected raw/source/reference/license artifacts matched their earlier hashes. Git whitespace checks passed; the journal and generated pilot summaries were confirmed ignored. No further live requests were used for these checks.

README, backlog, architecture, provider decision, contribution instructions and related verification documents were aligned with the implemented scope. Historical statements in the first B01 case and structure review were identified as earlier snapshots and given current B03 status, preserving their original numerical evidence.

The no-live safeguard was checked with this command; it exited with an explicit opt-in error before sending anything:

```powershell
& '.venv\Scripts\python.exe' -B -X utf8 -m scripts.run_source_case
```

Read the saved results without any API call:

```powershell
Get-Content -LiteralPath docs/verification/B03_SOURCE_CASE.md
Get-Content -LiteralPath docs/verification/B03_SOURCE_CASE_RESULTS.json
```

## 10. Continue with an AI coding assistant

The next assistant can use this handoff, together with the actual repository files:

> Read AGENTS.md, README.md, docs/architecture/ARCHITECTURE.md, docs/architecture/PROVIDER_SELECTION.md, docs/Backlog/BACKLOG.md and this implementation log. Inspect the current Git diff before editing. B03 has a verified provider connection, centralized SDK requests, a SQLite allowance journal, three matching source selections at a 0.95 s median and one observed missing-period abstention. Verify the remaining account quota and tool-call compatibility requirements without building the B10 agent early. Keep source/reference separation, explicit live opt-in, call limits, unknown usage, existing numerical fixtures and the sub-€30 project ceiling. Keep credentials private; read the configured key only in memory for authorized provider requests. Leave changes reviewable, preserve billing settings and keep B03 open until its remaining criteria have evidence. Add only what the current backlog item needs. Update this log with actual commands, results and failures after each meaningful step.

Next work: inspect actual project quotas, run a bounded tool-call compatibility check, complete remaining B03 verification and then build the annotation-free corpus in B04. The indexed corpus, retrieval comparison, numerical analysis service, UI, API analysis endpoints and bounded agent remain planned.

## 11. Backlog review and GitHub alignment — 25 October 2026

Requested scope: review/update the backlog; the user will commit and push. No application code, model configuration or data changed during this review, and no provider request was sent.

B02's saved evidence met all acceptance criteria. The published foundation revision `d5c26caaa74713aa472f90658981ab8e5f92c589` was confirmed on GitHub; the health/environment-check code was unchanged from it. Current dependency/FTS5/NumPy checks passed. An in-process ASGI check verified health and OpenAPI without opening a network listener. Its first inline invocation failed due to PowerShell quoting; rerunning it as a temporary Python script passed. A PowerShell-safe equivalent is:

```powershell
@'
import asyncio
import httpx
from app.main import app

async def check():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        health = await client.get("/health")
        if health.status_code != 200 or health.json() != {"status": "ok", "corpus_version": None}:
            raise RuntimeError("Health contract failed")
        schema = await client.get("/openapi.json")
        if schema.status_code != 200 or set(schema.json()["paths"]) != {"/health"}:
            raise RuntimeError("OpenAPI contract failed")
        print("Health and OpenAPI checks passed")

asyncio.run(check())
'@ | uv run --locked python -B -X utf8 -
```

Read-only commands used for the review:

```powershell
git status --short
git log -1 --format='%H %s'
git diff HEAD -- app/main.py scripts/check_environment.py
uv run --locked python -B -X utf8 scripts/check_environment.py
gh api repos/FekherJ/FigureTrail/commits/main --jq .sha
gh issue list --repo FekherJ/FigureTrail --state all --limit 100 --json number,title,state,body
gh project item-list 2 --owner FekherJ --format json
gh project field-list 2 --owner FekherJ --format json
```

The GitHub integration had previously lacked write permission, so the review used the already authenticated `gh` connection. B02's prepared JSON patch included its reviewed body, `state: closed` and `state_reason: completed`; B03's prepared Markdown body was generated from its local backlog section, preserving the historical source link and keeping unpublished evidence paths as inline repository paths. The mutation record is below. The two payload filenames stand for task-local files, not repository files or commands to run during setup; recreate them from reviewed content if repeating this operation.

```powershell
gh api --method PATCH repos/FekherJ/FigureTrail/issues/2 --input prepared-b02-patch.json
gh issue edit 3 --repo FekherJ/FigureTrail --body-file prepared-b03-body.md
gh project item-edit --id PVTI_lAHOBWzpAs4BolTFzhDR8FA --project-id PVT_kwHOBWzpAs4BolTF --field-id PVTSSF_lAHOBWzpAs4BolTFzhnEubk --single-select-option-id 98236657
gh project item-edit --id PVTI_lAHOBWzpAs4BolTFzhDR8IE --project-id PVT_kwHOBWzpAs4BolTF --field-id PVTSSF_lAHOBWzpAs4BolTFzhnEubk --single-select-option-id 47fc9ee4
```

Result, confirmed by rereading issue bodies/states and board fields:

- B01 and B02: closed / Done. B02's final review was recorded in its issue and report.
- B03: open / In progress; five completed checklist items and two remaining: actual model-specific quotas, then a bounded tool-call compatibility check. The mixed access/quota/tools item was split to show partial completion accurately.
- B04–B06: open / Ready, preserving the board's existing planning choices.
- B07–B13: open / Backlog.
- All thirteen issue and board-item identities were retained; the other eleven issues/items were preserved. Local/GitHub B03 checklist text and check marks match after normalizing Windows line endings.

Local backlog, README, instructions and B02 status notes were aligned. Historical import snapshots retain their original observations. Issue changes are already live; provider/pilot files and these local documentation changes await the user's commit/push. This is a one-time synchronization; a push does not automatically update GitHub issue bodies or board status.

Final review checks: 100 local Markdown links validated, 22 protected artifacts unchanged, and the four measured source requests/code/prompt hashes still reconstructible. Git whitespace checks passed. No application code or model request was needed for the backlog alignment.

## 12. Architecture walkthrough and contribution guidance - 25 October 2026

Reviewed the README, architecture, blueprint, backlog, HTTP entry point, dependency configuration and contributor instructions after a request to clarify the project and development workflow.

- The backend foundation is `app/`; only `/health` is exposed today. The provider/source-case experiments run through scripts and are not yet integrated into an analysis endpoint.
- The target frontend is one HTML/CSS/JavaScript page served by FastAPI in B09. The analysis service, retrieval, calculator and corpus access will be added with their working features. The current flat modules express responsibilities without requiring separate deployments or empty controller/service/repository directories.
- `.venv/` isolates Python dependencies. A `.env` file is a separate configuration convention and is not currently loaded. The provider reads `GEMINI_API_KEY` from the process environment; no credential value was read or displayed during this review.
- PowerShell is the current Windows shell. It is independent of the Python virtual environment and application architecture. A Unix shell is optional and is not required for the current verified setup.
- Added a communication section to `AGENTS.md`: explain each step's purpose and place in the architecture, unfamiliar commands, implemented versus planned behavior, verification and the next step.

Repository checks used ordinary Git operations:

```powershell
git status --short
git log -1 --format='%H %s'
```

Before these documentation edits, the working tree was clean at `f3be9ea2fbac4f8395689e07d276d5ee1e40b0ca` (`feat: add Gemini source-selection pilot and usage tracking`). The sandbox initially could not access the installed Git executable; the read succeeded with the permitted execution context. This was an assistant execution constraint, not a change to project commands. The temporary PowerShell documentation patch was blocked by the machine's script execution policy before it changed files. A Python helper applied the reviewed text instead; no execution policy was changed. The final documentation diff was checked with `git diff --check` and reviewed for scope.

No runtime code, dependencies, data, model settings or backlog status changed. No live model request, billing change, commit or push was made. Next technical work remains the two B03 checks: actual account quotas and bounded tool-call compatibility.

## 13. README consistency review - 25 October 2026

Compared the README with the current HTTP entry point, shared Gemini module, provider/source-case scripts, dependency configuration, architecture and backlog.

The existing measurements, model configuration, setup commands and B03 status were consistent with the implementation. Updated the README to show the planned frontend explicitly, explain the target workflow and current script/API boundary, distinguish `.venv` from `.env`, describe PowerShell and command flags, include `prompts/` and the provider module in the repository overview, and identify the remaining B03 work before B04.

Verification: all local README links resolve with matching case, existing command targets and the implemented `/health` contract were checked against code, and `git diff --check` passed. This review did not repeat runtime tests or live model calls; existing measurement dates and scope remain unchanged. No application code, dependency, data, credentials or backlog state changed. Earlier AGENTS/log edits were preserved; no commit or push was made.

Git commands used for this review:

```powershell
git status --short
git diff --stat
git diff --check
git diff -- README.md
```

## 14. Focused code comments - 25 October 2026

Added comments only around non-obvious decisions in `app/llm.py` and `app/schemas.py`: one-attempt SDK calls, atomic allowance reservations, safe error metadata, local output validation, explicit tool control, normalized embeddings, source-only fields, original-table coordinates and source-derived operands. Existing explanations in the pilot/data scripts were retained; self-explanatory health code was left unchanged. AGENTS now records the preference for sparse comments that explain decisions and boundaries.

A temporary standard-library review helper compared the Python syntax trees and all non-comment tokens before and after the edits. Both were identical in both modules. Ruff lint, formatting and Git whitespace checks passed:

```powershell
uv run --locked --offline ruff check app/llm.py app/schemas.py
uv run --locked --offline ruff format --check app/llm.py app/schemas.py
git diff --check
git diff -- app/llm.py app/schemas.py
```

The three-file pilot fingerprint changed from `668d9ca89a4fabae1139494140c8325198935c32df104dcff63599dc34a4aff2` to `8118671e0047a3ad583d855782fd373fbcafd77f613bca0891b6af7e1ed4ebad` because comments change source bytes. The original fingerprint matches the historical measured requests. Their JSON snapshot remains byte-for-byte unchanged; the pilot report now identifies the historical revision (`f3be9ea`) explicitly. No model measurements were repeated or relabeled as current.

No executable statements, contracts, dependencies, prompts or data changed. Existing README/AGENTS/log changes were preserved. No runtime test campaign, live provider request, commit or push was made. Next technical work remains the B03 quota and tool-call checks.

## 15. Account quota evidence - 25 October 2026

Transcribed the user-supplied Google AI Studio screenshot into `B03_ACCOUNT_LIMITS.md`. Project label: FigureTrail; displayed tier: free; reporting period: 28 days. The screenshot has no visible capture timestamp; the observation date records its receipt.

- Generation: 15 RPM, 250,000 input TPM, 500 RPD.
- Embedding: 100 RPM, 30,000 input TPM, 1,000 RPD.
- Values before each slash are peaks over the selected period, not remaining quota or today's usage.

Updated current local status in README, AGENTS, architecture, provider decision, backlog and verification notes. B03 now has six completed checklist items and one remaining: a bounded model-selected tool call with validated arguments. B03 remains open. The last GitHub alignment still had five completed tasks; no remote issue or board update was made during this screenshot review. A push does not automatically synchronize issue bodies.

Historical connection/pilot JSON snapshots and all current Python code, evaluation fixtures and prompts were preserved. The displayed free tier was observed later than those requests and does not establish their actual charges. No new runtime quota enforcement was implemented and no model request, billing change, commit or push was made.

Verified the local checklist count, local documentation links, protected artifact hashes and `git diff --check`. Review commands included:

```powershell
git status --short
git diff --check
git diff --stat
```

Next: verify one bounded native tool call through the shared provider module; the full B10 agent remains outside this compatibility check.

## 16. B03 native tool check and completion - 25 October 2026

Purpose: verify native function calling and validated execution before corpus/retrieval implementation. This is a single-request compatibility check, not the B10 agent.

Implemented:

- `app/llm.py`: shared bounded generation configuration, plus `request_tool` for exactly one native call to the configured function. The existing reservation/journal path is reused; AUTO mode exposes one function, and automatic SDK tool execution stays disabled.
- `app/schemas.py`: strict `EvidenceRead` arguments and a shared source-bound numeric-cell reader. Existing cell selection delegates to that reader; original values and coordinates are preserved.
- `scripts/check_tool_call.py` and `prompts/tool_call_check.md`: explicit live opt-in, one allowed `read_evidence` function, one model request and at most one local read, saved metadata and post-run reference comparison. No dynamic dispatch, calculation, retrieval or tool-result continuation.
- `tests/test_tool_call.py`: eleven simulated response/execution cases and one simulated quota failure. Existing data, budget, credential and source checks remain intact.

Offline commands:

```powershell
uv run --locked --offline ruff format app/llm.py app/schemas.py scripts/check_tool_call.py tests/test_tool_call.py
uv run --locked --offline ruff check .
uv run --locked --offline ruff format --check app scripts/check_environment.py scripts/check_provider.py scripts/run_source_case.py scripts/check_tool_call.py tests/test_provider_connection.py tests/test_source_case.py tests/test_tool_call.py
uv run --locked --offline python -B -X utf8 -m unittest discover -s tests -v
```

The first test run failed: the test expected `parametersJsonSchema`, while SDK 2.33.0 emits `parameters_json_schema`. A temporary fake-response inspection confirmed the actual SDK request. Correcting the test field name resolved the failures without changing provider behavior or relaxing validation. All nine tests and Ruff checks passed before the live call. These tests used fake credentials and an intercepted HTTP transport; no model requests occurred.

Actual live command, with the already configured user-level credential read only into the process environment:

```powershell
$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'User')
uv run --locked --offline python -B -X utf8 -m scripts.check_tool_call --live
```

Observed run `4003b7f3-68ff-4330-9652-2a3e733ee4d5`: one generation request, one native `read_evidence` call and one validated local read. The model selected `DVN/2007/page_58.pdf#table[3][4]` and `DVN/2007/page_58.pdf#table[5][4]`; Python returned original values 60 and 243. The cell set matched the reviewed reference, loaded only after execution. Model duration: 1.302 s; local check duration: 1.337 s, excluding client setup and post-run scoring. Usage: 2,250 input, 62 output, 2,312 total tokens; thoughts unknown. Paid-equivalent upper estimate: USD 0.00578; call allowance: EUR 0.01156. The six-row local journal totals EUR 0.0797150 in allowances, not actual charges. No billing settings changed and no additional live request was needed.

Evidence: `B03_TOOL_CALL.md` and `B03_TOOL_CALL_RESULTS.json`. The measured code/prompt fingerprints match the final files. Earlier connection/source-case result snapshots, all ten source exports, evaluation references, the health module and existing prompt were preserved (26 protected artifacts). Unknown charges remain unknown. The free-tier account observation is recorded separately.

Final offline commands:

```powershell
uv run --locked --offline python -B -X utf8 -m scripts.check_tool_call
uv run --locked --offline python -B -X utf8 scripts/inspect_finqa.py --case all --check
git diff --check
```

The first command intentionally returned exit code 2: without `--live`, the command refuses before creating a client. All ten reference cases passed. Local documentation checks validated 128 links and their case; no additional model calls occurred.

Updated README, AGENTS, architecture/blueprint, provider decision, local backlog and current verification notes. B03 has seven completed checklist items. The existing GitHub issue was patched with the reviewed completion body and `state: closed`, `state_reason: completed`; its existing board card was set to Done. Commands used the already authenticated GitHub CLI:

```powershell
gh issue view 3 --repo FekherJ/FigureTrail --json number,title,state,body,url
gh project item-list 2 --owner FekherJ --format json
gh project field-list 2 --owner FekherJ --format json
gh api --method PATCH repos/FekherJ/FigureTrail/issues/3 --input prepared-b03-completion.json
gh project item-edit --id PVTI_lAHOBWzpAs4BolTFzhDR8IE --project-id PVT_kwHOBWzpAs4BolTF --field-id $statusField.id --single-select-option-id $doneOption.id
gh api repos/FekherJ/FigureTrail/issues/3
gh project item-list 2 --owner FekherJ --format json
```

The prepared payload filename represents a temporary task-local file, not a setup input. `$statusField` and `$doneOption` were resolved from the current field listing. Readback confirmed the exact reviewed issue body, seven checked tasks, closed/completed and Done. All thirteen item identities and the other twelve board items were preserved. B04–B06 remain Ready; B04 has not started. The issue body identifies evidence paths awaiting publication; no unavailable main-branch links were presented as live. This is a one-time update, not recurring Markdown synchronization.

No dependency changes, commit or push were made. Next: B04, preparing a versioned annotation-free corpus with original cell IDs, table context, normalization-conflict handling and paced embedding preparation.

## 17. B04 offline corpus preparation - 25 October 2026

Purpose: prepare source-only data for RAG before indexing or embeddings. The starting Git checkpoint was `062b3e08bfc51f721faae4cd4db27c71b46015f2` with a clean working tree. This step made no model requests and did not alter the provider journal.

Added `app/corpus.py`, `scripts/prepare_corpus.py`, `tests/test_corpus.py` and `data/finqa-corpus-selection.json`. The source selection pins twenty filenames and the existing raw-file SHA-256. Preparation reads the raw dataset and that source-only selection; it does not load evals, verification reports or gold evidence. A separate post-build check uses references only to verify preservation of twenty B01 operands.

Selection includes the ten reviewed contexts, two prior distractors and eight additional contexts from distinct report groups. Additional candidates were ordered by a filename hash and checked against the existing shape contract. AES/2017/page_157 was excluded after its ragged multi-row original header failed validation; RE/2017/page_159 was excluded for an unsupported shape. Both exclusions are recorded. No padding, flattening or guessed coordinates were introduced. An early diagnostic invocation also clipped stdout and caused a broken-pipe exit; rerunning the audit with a bounded summary succeeded. These audits sent no network/model requests.

Transformation uses the original table in both prepared table fields. QA/retrieval annotations are dropped before source validation. Sources/cells/chunks have stable original identifiers; full parent context is retained, and row chunks include headers plus adjacent pre/post text. Numeric parsing retains original strings and recognizes conservative decimal/comma formats and an explicit leading dollar sign. Unknown forms remain null; missing dashes never become zero. No currency, unit or period metadata is guessed.

Initial preparation was reproducible, but post-build operand checking found dollar-prefixed original cells that the first numeric parser left unknown. Explicit leading-dollar parsing and focused format cases were added, then all tests and preparation were rerun. The final artifact preserves all twenty reviewed operands. Historical B01 source/reference files were not changed to fit the transformation. The first development artifact remains an ignored intermediate; the final version below is the verified preparation result.

Actual offline commands:

```powershell
uv run --locked --offline ruff format app/corpus.py scripts/prepare_corpus.py tests/test_corpus.py
uv run --locked --offline ruff check .
uv run --locked --offline python -B -X utf8 -m unittest discover -s tests -v
uv run --locked --offline python -B -X utf8 -m scripts.prepare_corpus
uv run --locked --offline python -B -X utf8 -m scripts.prepare_corpus --check
uv run --locked --offline ruff format --check app scripts/check_environment.py scripts/check_provider.py scripts/run_source_case.py scripts/check_tool_call.py scripts/prepare_corpus.py tests/test_provider_connection.py tests/test_source_case.py tests/test_tool_call.py tests/test_corpus.py
git diff --check
```

Final result: twenty source contexts/report groups, 243 original cells and 186 chunks. Sixty-four selected raw entries collapse to twenty sources, removing 44 repeated question copies. The 179 recorded original/normalized differences include 104 formatting, 33 text, 34 label and eight numeric conflicts. All eight numeric conflicts are normalized 2014 values replacing original dashes; preparation retains those dashes and null numeric values. The longest chunk is 2,048 characters, below the 6,000-character ceiling. The Canada row retains the 2008/MMBoe context despite its 2007 report path.

Corpus version: `32a94d8310f88e3987e833044c6131c808e4ac7da7391270aec098e59f062887`. The generated JSON is ignored under `data/corpus/prepared/`; the detailed transformation audit is separate under `data/local/corpus-preparation/`. Source contracts, fingerprints, regenerated cell/chunk records and counts are validated on load. Atomic same-directory writes reuse valid outputs and reject inconsistent existing artifacts. Check mode reproduces the expected artifact without writing. This is an intermediate preparation artifact; it is not a complete SQLite/vector bundle and is not loaded by the server.

All fourteen offline tests pass. New corpus checks cover field isolation, question/context deduplication, original values/IDs, period/unit context, supported/unknown numeric formats, reproducibility, tampering, wrong raw hashes, missing/ambiguous sources, ragged tables, oversized content and unexpected annotation fields even after fingerprint recomputation. Ruff lint and fourteen selected-file format checks pass. Post-build validation preserved all twenty B01 operands, verified 139 local links and their case, and confirmed 45 protected artifacts unchanged, including existing Python code, prompts, raw data, source exports, evaluation fixtures, historical results, dependencies, license and `runs.sqlite`.

Evidence: `B04_CORPUS_PREPARATION.md` and `B04_CORPUS_PREPARATION_RESULTS.json`. README, contributor instructions, architecture/blueprint, provenance and local backlog reflect the prepared state. The B04 checklist has two completed tasks and two remaining; SQLite/FTS5, embeddings, vector/chunk mappings and final corpus/index/vector alignment remain pending.

Updated the existing GitHub issue #4 body, kept it open, and moved its existing card to In progress. Commands used the authenticated CLI:

```powershell
gh issue view 4 --repo FekherJ/FigureTrail --json number,title,state,body,url
gh project item-list 2 --owner FekherJ --format json
gh project field-list 2 --owner FekherJ --format json
gh api --method PATCH repos/FekherJ/FigureTrail/issues/4 --input prepared-b04-progress.json
gh project item-edit --id PVTI_lAHOBWzpAs4BolTFzhDR8J8 --project-id PVT_kwHOBWzpAs4BolTF --field-id $statusField.id --single-select-option-id $inProgressOption.id
gh api repos/FekherJ/FigureTrail/issues/4
gh project item-list 2 --owner FekherJ --format json
```

The payload was a temporary reviewed body; status-field/option IDs were resolved from the current field listing. Readback confirmed the exact body and two checked/two pending tasks, thirteen preserved identities and twelve unchanged other board items. New evidence paths are identified as awaiting publication. This is a one-time update; pushes do not synchronize issue bodies automatically.

No dependency changes, live model calls, billing changes, commit or push were made. Next: continue B04 with SQLite/FTS5 and paced, cached document embeddings, then verify the complete index bundle before B05 retrieval measurements.

## 18. B04 SQLite and document embeddings - 25 October 2026

The user authorized the next B04 step, followed by documentation updates, and explicitly kept the Git commit for themselves. No assistant commit or push is authorized for this step.

Implemented a content-addressed SQLite embedding cache in `app/embeddings.py`, conservative single-builder pacing, and `app/storage.py` for a source-only SQLite/FTS5 database, float32 vector matrix and hashed index manifest. Added `scripts/build_index.py` and offline checks in `tests/test_index.py`. Prepared-corpus writes now maintain a validated current-version pointer; the corpus data/version remain unchanged. The provider embedding method accepts caller format metadata and records a byte-based input allowance, while preserving actual unknown usage and the existing budget journal.

Document formatting follows the current Google guidance: `title: none | text: ...`; expected query formatting is recorded separately as `task: search result | query: ...`. Each provider request contains one input. Identical formatted inputs share a cached vector. The SDK validates 768 finite, unit-length values before caching; loading checks the cache fingerprint and provenance. The index records row IDs, input keys, vector hashes and provider call/run IDs, and rejects mismatched files, shapes, row mappings, FTS records, schemas and corpus/model configuration. SQLite is opened read-only for validation; NumPy loading disables pickle.

All eighteen offline tests passed before the live campaign. Simulated checks include cached rebuilds without a provider, partial-failure resume, cache corruption, vector row swaps, wrong dimensions, NaN, mismatched FTS data, unexpected tables/model configuration and pacing/restart history. Pacing uses monotonic time, seeds recent embedding attempts from the journal and waits in at most one-second increments. It limits this builder to 80 requests and 24,000 byte-based input allowances per rolling minute. UTF-8 bytes plus 64 is a conservative pacing proxy, not measured tokens or a provider quota guarantee. Run one builder at a time; untracked account use can still affect provider quotas.

The campaign plan has 186 chunks and 184 unique formatted inputs, reserving at most EUR 1.84 for missing vectors against a starting local allowance of EUR 0.0797150. Input pacing allowances sum to 221,641; the maximum individual allowance is 2,132. The observed project limits remain 100 embedding RPM, 30,000 input TPM and 1,000 RPD. Actual usage/billing are not inferred from these planning values. Current published text-embedding prices were checked on 25 October: free tier available, paid Standard USD 0.20 per million input tokens; no billing settings changed.

Commands used before and to start the live campaign:

```powershell
uv run --locked --offline ruff format app/corpus.py app/llm.py app/embeddings.py app/storage.py scripts/prepare_corpus.py scripts/build_index.py tests/test_index.py
uv run --locked --offline ruff check .
uv run --locked --offline python -B -X utf8 -m unittest discover -s tests -v
uv run --locked --offline python -B -X utf8 -m scripts.prepare_corpus
uv run --locked --offline python -B -X utf8 -m scripts.prepare_corpus --check
uv run --locked --offline python -B -X utf8 -m scripts.build_index
$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'User')
uv run --locked --offline python -B -X utf8 -m scripts.build_index --live
```

The no-live command intentionally returned exit code 1 with 184 missing inputs and sent no requests. The live build uses run ID `052d922e-3717-4cd2-b8ef-0bee10d730ca`; its current authoritative progress/result is in `data/local/index-builds/052d922e-3717-4cd2-b8ef-0bee10d730ca.json`. Successful vectors are committed to `data/local/embeddings.sqlite` after each request; the existing provider journal is never reset. A provider failure stops the build and preserves completed vectors and all failed-call records. The completed result and final verification are recorded below after this campaign finishes. B04 remains open while the build is running.

### Completed build, recovery and handoff

The initial run stopped after 79 successful embedding responses because a Windows sharing violation prevented replacement of the progress JSON. Reading that file during the running build exposed the conflict. Seventy-eight vectors were already cached; one returned vector had not been saved because progress was written first. The provider journal retained all 79 requests. There were no provider errors.

The repair caches a returned vector before progress I/O and retries only local `PermissionError` replacements, five attempts with at most 0.5 seconds of explicit backoff. Network/SDK retries remain disabled. Two regression tests cover transient sharing violations and preservation of a vector when progress saving permanently fails. The full offline suite then passed all twenty tests; Ruff lint passed. No protected fixture or earlier measured result was rewritten.

The resumed live run `02469126-9545-4bd6-887d-16e5883e7889` reused 80 chunk rows and requested the remaining 106 inputs. It passed in 305.485 seconds, including 256.708 seconds of deliberate pacing. Across both live runs there were 185 provider requests for 184 distinct cached inputs, retaining the one response lost before the fix. Two duplicated inputs reuse vectors, so the final matrix has 186 rows at 768 dimensions. This is preparation evidence, not interactive retrieval latency or answer accuracy.

The cache-only run `fa5acab5-3ae3-40ea-9ad3-30c8dfae80e2`, with an empty process API-key variable, passed with 186 cache-hit rows and zero model requests in 0.394 seconds internally. It reproduced index `c0a8c69496f03a95e2049096228afaaec2f410547d14a384bc34b6e78f1225fb`. Its code fingerprint and the resumed run match the final implementation. Complete index checking and prepared-corpus checking passed without requests. The intermediate preparation check's `indexes_ready: false` describes that JSON artifact; the separate index command validates the complete bundle.

Project commands for reproducing the verified repair/build checks are below. An activated project environment or the README's locked `uv run` prefix resolves the same Python/dependencies; the process-only empty key does not remove the saved user variable.

```powershell
uv run --locked --offline ruff check .
uv run --locked --offline python -B -X utf8 -m unittest discover -s tests -v
$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'User')
uv run --locked --offline python -B -X utf8 -m scripts.build_index --live
$env:GEMINI_API_KEY = ''
uv run --locked --offline python -B -X utf8 -m scripts.build_index
uv run --locked --offline python -B -X utf8 -m scripts.build_index --check
uv run --locked --offline python -B -X utf8 -m scripts.prepare_corpus --check
```

All 185 new embedding usage counters are unknown and retain EUR 0.01 reservations. The journal now has 191 rows; all six earlier records are unchanged. Its cumulative local allowance is EUR 1.9297150, not an invoice. Actual charges remain unknown; no billing settings changed. The 36 protected source/configuration/reference/result artifacts are unchanged. All twenty B01 operand values remain present in the validated index. Exact file/code/mapping hashes, timing denominators and run IDs are in [the build evidence](B04_INDEX_BUILD.md) and its JSON result.

README, AGENTS, architecture, blueprint and the local backlog now distinguish the verified index from planned retrieval and analysis. The earlier corpus-preparation report is explicitly historical and its original JSON remains unchanged. The API still exposes only the HTTP foundation and has not loaded the bundle; `/health` retains `corpus_version: null`.

Updated the existing B04 issue and card using the authenticated CLI, with readback:

```powershell
gh project field-list 2 --owner FekherJ --format json
gh api repos/FekherJ/FigureTrail/issues/4
gh project item-list 2 --owner FekherJ --format json
gh api --method PATCH repos/FekherJ/FigureTrail/issues/4 --input prepared-b04-completion.json
gh project item-edit --id PVTI_lAHOBWzpAs4BolTFzhDR8J8 --project-id PVT_kwHOBWzpAs4BolTF --field-id $statusField.id --single-select-option-id $doneOption.id
gh api repos/FekherJ/FigureTrail/issues/4
gh project item-list 2 --owner FekherJ --format json
```

The payload name represents the reviewed temporary JSON, not a repository setup input; the Status/Done IDs came from the field listing. Readback confirmed the exact body, four completed tasks, closed/completed and Done. All thirteen identities and the other twelve board items are unchanged. B05–B06 remain Ready, B07–B13 Backlog. The issue explicitly says code/evidence await the user's commit/push. This is a one-time update; pushing Markdown does not synchronize GitHub issue bodies.

No dependency changes, commit, staging or push were made. B04 is complete. Next: B05, measured lexical and semantic retrieval under explicit user scope, without gold-derived filters.

Final documentation validation: 147 local Markdown links and their exact case passed.

Final handoff commands also passed:

```powershell
uv run --locked --offline ruff format --check app scripts/check_environment.py scripts/check_provider.py scripts/run_source_case.py scripts/check_tool_call.py scripts/prepare_corpus.py scripts/build_index.py tests/test_provider_connection.py tests/test_source_case.py tests/test_tool_call.py tests/test_corpus.py tests/test_index.py
git diff --check
git diff --cached --name-only
git rev-parse --short HEAD
git check-ignore data/local/runs.sqlite data/local/embeddings.sqlite data/corpus/current.json data/corpus/indexes/current.json data/raw/finqa-dev.json .venv .env
rg -l 'AIza[0-9A-Za-z_-]{30,}' app scripts tests docs README.md AGENTS.md
```

Ruff confirmed eighteen files already formatted. The diff has no whitespace errors, the staged-file list is empty and HEAD remains `062b3e0`. All seven generated/configuration paths above are ignored. The credential-pattern scan returned no matching files (ripgrep exit 1 means no matches); this is a narrow pattern check rather than proof that arbitrary secrets cannot exist. No further model requests were made during documentation/handoff checks.

## 19. Repository publishing and ignore review - 25 October 2026

Reviewed the existing ignore rules and all 67 tracked text files. The starting tree was clean at `9d4ff94`. Architecture, backlog, curated verification results and AGENTS.md remain shared engineering material. The personal explanatory PDF was created outside this repository and is not tracked. No tracked file required removal, and AGENTS.md itself was not changed.

Added narrow rules for root `private/`, `output/`, `outputs/`, `tmp/` and `work/` directories, `*.local.md` notes and the personal PDF's exact filename at any depth. Existing rules for environment files, credentials, Python caches, downloaded/generated data, database files, raw traces and editor files remain intact. No blanket `docs/`, Markdown or PDF exclusion was introduced; intentionally published technical PDF assets can still be tracked elsewhere. README documents the sharing convention.

Verified 26 excluded examples and 21 retained examples using Git's own matching engine with `--no-index -z --stdin`; the examples were path strings, not new files. The initial task-local matching check used newline-delimited stdin, which Windows translated into CRLF and Git treated as different filenames. Switching the check to NUL delimiters corrected that verification issue without changing the ignore policy. Confirmed that no already-tracked file matches the new exclusions. Environment examples, source code, prompts, tests, provenance/license, reference fixtures, engineering documents and a potential CI workflow remain eligible for sharing. Checked credential signatures and personal career/client identifiers across current tracked text; no matches were found in that narrow scan. This is a current-tree review, not an exhaustive secret scanner or a rewrite of repository history.

Commands used for inspection and verification:

```powershell
git status --short
git ls-files
git log -1 --format='%h %s'
git check-ignore --no-index -z --stdin
git ls-files --cached --ignored --exclude-standard
git diff --check
git diff --cached --name-only
```

The matching command received the reviewed included/excluded paths on stdin. Adding a path to .gitignore does not remove an already-tracked file or erase previously published versions. No index removal or history rewrite was needed. No application code, data, fixtures, dependency or historical result changed; no model requests, staging, commit or push were performed. B05 remains the next technical item. A software test-suite rerun was unnecessary for this ignore/documentation-only change; the relevant checks exercise actual Git behavior.

## 20. B05 — Measured evidence retrieval — 26 October 2026

Implemented shared lexical/semantic retrieval in `app/retrieval.py`, inspection in `scripts/search.py`, the question-only `evals/queries/finqa-b05.json` fixture and `evals/retrieval.py`. Reused SQLite FTS5/BM25, the validated B04 index, NumPy cosine search, embedding cache/pacer and shared Gemini provider journal. No dependency, prompt, HTTP route, calculator or agent was added. The query cache is separate from document embeddings.

Fixed primary k=5 and secondary k=1/3/5 before measurement. All ten questions have null scope and search all twenty contexts/186 chunks. The evaluator retrieves and saves candidates before reading references. Only explicit report scope filters search; scope precedes top-k. Literal quoted FTS terms and parameterized read-only SQL prevent questions supplying query operators/SQL. Semantic search uses Google's documented retrieval query prefix and the existing 768-dimension model configuration.

Actual project commands, using the existing locked environment (the tool runner resolved executable paths; ordinary executable names are shown):

```powershell
uv run --locked --offline ruff format app/retrieval.py scripts/search.py evals/retrieval.py tests/test_retrieval.py
uv run --locked --offline ruff check .
uv run --locked --offline python -B -X utf8 -m unittest discover -s tests -v
uv run --locked --offline python -B -X utf8 -m evals.retrieval
uv run --locked --offline python -B -X utf8 -m scripts.search "In Devon's estimated 2008 production table, what percentage of total production in MMBoe comes from Canada?" --k 3
$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')
uv run --locked --offline python -B -X utf8 -m evals.retrieval --mode compare --live
$env:GEMINI_API_KEY = ''
uv run --locked --offline python -B -X utf8 -m evals.retrieval --mode compare
```

`--offline` controls uv dependency resolution; `--live` independently permits application API requests. The API key was loaded without printing its value. Ruff formatted four new files; lint passed. All 26 tests passed on the first B05 test run, including six new retrieval tests with simulated vectors. These test boundaries and ranking/scoring mechanics, not hosted-model accuracy.

The lexical-only run recovered 19/20 cells and complete proofs for 9/10 questions at k=5. The live comparison made exactly ten successful query-embedding calls and no generation/document-embedding calls. Semantic recovered 20/20 cells and complete proofs for 10/10. Lexical did better at k=3: 8/10 complete proofs versus 7/10. Median totals in the live comparison were 0.003737 s lexical and 0.423049 s semantic. The no-key replay reproduced every hit, score and evidence metric with ten query-cache hits and zero new journal records; cached semantic median was 0.001247 s. This is one small development campaign, not end-to-end answer accuracy or a reserved benchmark.

Reviewed C03 (after 2014 versus Thereafter: lexical required row at rank seven) and C08 (semantic favors related margins/adjusted profit before reported profit at rank four). Additional k=20 inspection reused the same cached vectors after primary measurement; it did not change metrics or tune ranking. Selected semantic k=5 provisionally for B06 while keeping the local lexical baseline and explicit CLI method switch.

The journal grew from 191 to 201 rows; all previous JSON records remain unchanged. Ten €0.01 reservations increased cumulative local allowance to €2.0297150. Usage/actual charges remain unknown where unreported. No retries, generation requests, document re-embedding or billing change occurred. All 86 baseline files were unchanged before documentation edits, including raw data, source/reference fixtures, document cache, immutable bundles and lockfile. A task-local audit initially lacked permission to read a protected generated manifest; rerunning that read with sandbox escalation succeeded. This was an inspection issue, not a model/data failure.

Added `B05_RETRIEVAL.md` and `B05_RETRIEVAL_RESULTS.json`; updated README, AGENTS, architecture, blueprint and backlog. Historical verification JSON and reference values are preserved. The prior .gitignore/README/log changes are retained. The personal PDF remains under ignored `private/`. B06 is next: one retrieval, one structured generation, validated source cells and Decimal calculation. The API still exposes only health with no loaded corpus. No staging, commit or push was performed; the user retains those actions.

### B05 final handoff

Final lint passed and Ruff confirmed 22 files already formatted. One verification invocation was initially launched from the conversation workspace rather than the repository, so uv could not locate the project Ruff executable; rerunning from FigureTrail passed. This changed no application code or dependency. Git inspection also required sandbox escalation to access the installed executable; the escalated check succeeded.

Verified 159 local Markdown links, exact filename case, ignored query cache/traces/private PDF, and the PDF's unchanged hash. Exactly six baseline engineering documents changed for B05; the other 80 protected baseline files, including .gitignore's preexisting update, remain byte-for-byte unchanged. Seven new implementation/fixture/evidence files are present. The credential-pattern check found no matches in current tracked/new text; this is not an exhaustive secret-history scan. HEAD remains `9d4ff94` and the staging area is empty.

Updated the existing B05 issue and board item only, then read both back:

```powershell
gh api repos/FekherJ/FigureTrail/issues/5
gh project item-list 2 --owner FekherJ --format json
gh project field-list 2 --owner FekherJ --format json
gh api --method PATCH repos/FekherJ/FigureTrail/issues/5 --input <reviewed-payload.json>
gh project item-edit --id <existing-B05-item> --project-id <existing-project> --field-id <Status-field> --single-select-option-id <Done-option>
git diff --check
git diff --cached --name-only
git status --short
```

The payload contained the four completed tasks, actual measurements/limits and closed/completed state. Field/option/item IDs came from the current project listing. Readback confirms the exact issue body and Done status, all thirteen item identities and twelve unchanged other cards. B06 remains Ready. The issue explicitly distinguishes verified local work from files awaiting the user's commit/push. No comments, duplicate issues, staging, commit or push were created.

## 21. B06 — Fixed evidence-to-calculation workflow — 26 October 2026

Read the current backlog and confirmed B06 follows completed B03/B05. Added `app/service.py`, `app/calculator.py`, `prompts/analysis_selection.md`, `scripts/analyze.py`, `evals/analysis.py`, and two targeted test files. The CLI and evaluator reuse one shared function: one search, at most one generation, validated accessible source cells, compatible unit/scale/period checks and deterministic Decimal calculation. There is no analysis HTTP route, UI, agent, new dependency or parent-source expansion. Explicit periods and supported source-format limits are documented rather than inferred from gold references.

The shared journal gains an `analyses` table; prior provider `calls` rows remain intact. Accepted runs are saved before paid work, after retrieval/selection and at completion. Source evidence, errors, code/prompt/corpus/index/configuration versions and durations are retained. The provider keeps its budget reservations, disabled SDK retries and at-most-20-second generation transport timeout. Deadline and recording failures stop further requests; strict end-to-end cancellation during a new query embedding/pacing step is still unverified.

Commands used from the project with the locked environment:

```powershell
uv run --locked --offline ruff format app/calculator.py app/service.py scripts/analyze.py evals/analysis.py tests/test_analysis.py tests/test_analysis_evaluation.py
uv run --locked --offline ruff check .
uv run --locked --offline python -B -X utf8 -m unittest discover -s tests -v
$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')
uv run --locked --offline python -B -X utf8 -m evals.analysis --live
```

The first 33-test run found a new test-owned SQLite connection left open during Windows temporary-directory cleanup and a scale fixture missing the period needed to reach its intended check. Corrected the test connection with `closing` and restored period text. Runtime checks were not weakened. Later added one scoring test to preserve failures/abstentions in denominators; all 34 tests pass. Tests also check that changing ambient Decimal precision/rounding cannot alter results.

Before the live campaign, confirmed all ten B05 queries cached, full-corpus scope, dated model prices and a conservative maximum of twelve €1 generation reservations below the €25 local cap. No embedding requests were needed. Initial run `e3649473-c2ea-42f2-a965-a04a18cf0cf9` produced five correct answers, one code-enforced ambiguous-unit abstention and four HTTP 504s on the ten development cases. Median duration across all ten was 18.175062 s. The missing-2035-period and unsupported-CAGR checks returned expected non-answer states. No automatic retries were made. References were read only after service executions.

Inspected repeated table context in retrieved row chunks. Updated payload configuration from `fixed-analysis-v1` to `fixed-analysis-v2`: retain exact repeated text lines once per source while preserving all unique text/candidate cells. Original retrieved chunks remain unchanged for calculation checks/traces. Set calculator v2 to a fresh explicit Decimal context, 28 digits and internal ROUND_HALF_EVEN, with separate ROUND_HALF_UP display rounding. New offline checks verify preservation and deterministic arithmetic.

Two explicitly bounded follow-up calls were run through the same service, reusing cached C01 and C10 queries. Equivalent CLI reproduction commands are:

```powershell
uv run --locked python -B -X utf8 -m scripts.analyze "In Devon's estimated 2008 production table, what percentage of total production in MMBoe comes from Canada?" --live
uv run --locked python -B -X utf8 -m scripts.analyze "For Entergy Wholesale Commodities, what was the signed percentage change in net revenue from 2015 to 2016?" --live
```

The task-local bounded runner also recorded payload-size comparisons and saved the results in ignored `evals/results/local/analysis/b06-follow-up.json`; these CLI commands are equivalent reproductions, not an exact transcript of that runner. C01 returned 24.69% in 15.122317 s (6,965→4,313 payload characters); C10 returned −7.44% in 19.213437 s (10,064→3,640). Both match source cells/numeric references. These two successes do not replace the original four failures or establish a full v2 campaign score. Latency remains too high to claim a fast, consistently reliable demonstration; provider variability prevents a causal performance claim for compaction.

Audited 14 new generation requests, ten passed provider responses and four 504s with unknown usage. No embeddings or document/cache changes occurred. All 201 previous journal records remain exact; 215 call rows and fourteen saved analysis rows are present. Saved analyses contain no evaluator answer fields and match the recorded provider calls. Cumulative allowance is €6.1633250, not confirmed spending; unknown calls retain reservations. Actual charges remain unknown and billing was not changed. All 95 protected baseline files were unchanged before documentation edits, including historical results, fixtures, caches, source/index artifacts, lockfile and the private PDF.

Added `B06_FIXED_WORKFLOW.md` and its results JSON; updated README, AGENTS, architecture, blueprint and backlog. B06 functionality is verified with explicit domain/provider limits. B07 will expose the shared service through the API; B08 will broaden task and latency measurements. No staging, commit or push was performed; those remain with the user.

### B06 final handoff

Final lint passed and Ruff confirmed 28 files formatted. Verified 169 local Markdown links with exact filename case, six intentional current-document updates and nine new implementation/evidence files. The other 89 protected baseline files remain byte-for-byte unchanged. All 201 prior provider records and both embedding caches are unchanged. Fourteen saved analyses match their provider call records and contain no evaluation-answer fields. Three CLI guards (analysis without --live, unknown scope, evaluator without --live) were exercised without creating requests or analyses. The credential-pattern scan returned no current-text matches; it is not an exhaustive secret-history audit. HEAD remains `c4b918f`, and staging is empty.

Updated the existing B06 issue with four completed tasks, initial failures, bounded follow-ups and remaining latency/domain limits; closed it as completed. Marked B06 Done and the existing B07 card Ready. Readback verified the exact issue body, all thirteen item identities and eleven other cards unchanged. The B07 issue remains open with its implementation tasks pending. New code and evidence remain local pending the user's commit/push.

```powershell
gh api repos/FekherJ/FigureTrail/issues/6
gh project item-list 2 --owner FekherJ --format json
gh project field-list 2 --owner FekherJ --format json
gh api --method PATCH repos/FekherJ/FigureTrail/issues/6 --input <reviewed-payload.json>
gh project item-edit --id <existing-B06-item> --project-id <existing-project> --field-id <Status-field> --single-select-option-id <Done-option>
gh project item-edit --id <existing-B07-item> --project-id <existing-project> --field-id <Status-field> --single-select-option-id <Ready-option>
git diff --check
git diff --cached --name-only
git status --short
```

Payload/field/item names above describe the reviewed temporary JSON and existing project IDs, not new setup inputs. No duplicate issues, comments, commits, staging or push were created. The personal B01-B04 explanatory PDF remains unchanged and ignored. B07 has not been implemented during this step.

### B06 handoff resumed after usage-limit interruption

The earlier final-handoff command did not execute: automatic approval review could not complete after the Codex usage limit was reached. On the user's explicit resumption, completed that same log/private-reference handoff and rechecked preservation. No application source changed during the resumption. The current code and prompt hashes match both measured v2 follow-up executions.

Reran Ruff lint/format (28 formatted files) and all 34 offline tests; all passed. Rechecked 169 local Markdown links, prior journal records, source/cache/index/PDF preservation, empty staging and unchanged HEAD. Read back the existing closed/completed B06 issue and board statuses; B07 remains Ready and the board matches the prior verified snapshot. The shared journal remains at 215 calls and fourteen analyses, allowance EUR 6.1633250: zero additional model requests. No staging, commit or push was performed. The initial four 504s and unresolved 15-19-second follow-up latency remain in the public evidence.


## 22. B07 — Documented local API — 28 October 2026

Resumed after the usage-limit interruption. Inspection confirmed that the earlier attempt stopped during design/review, before B07 edits. HEAD was `9e9bc95` with a clean working tree. Saved a fresh baseline of 121 existing public/local files, all 215 provider-call rows and fourteen analysis rows, plus the existing B07 issue/board state. No prior work was reset.

Implemented report listing, fixed analysis submission, read-only result lookup, loaded-corpus health and typed OpenAPI responses. HTTP, CLI and evaluation continue to share `app/service.py`; arithmetic and source fixtures were not replaced. `app/main.py` handles lifespan loading, local Host/origin/JSON/body checks, one active execution and a 60-second HTTP analysis wait. `app/schemas.py` defines strict inputs and projected public results. `service.py` accepts the API run ID, persists stage outcomes and reads saved rows through read-only SQLite. `retrieval.py`, `embeddings.py` and `llm.py` propagate remaining time into pacing and embedding/generation transport bounds. Budget reservations, no automatic retries and retained unknown usage remain in the central provider module. No dependencies or lockfile changed.

Consulted the official FastAPI lifespan/response-model and Python asyncio timeout/shielding documentation. Inspected the installed Google GenAI 2.33.0 `EmbedContentConfig` schema and confirmed request-specific `http_options`. A fresh checkout with no pointers still starts health/docs; partial/corrupt bundles fail startup. The index is loaded once, so publishing a new version requires restart. No arbitrary path/URL ingestion or public-deployment authentication was added.

An accepted execution ID is retained on errors. A storage failure can prevent durable lookup and is reported explicitly. Deadline responses retain the only analysis slot until the worker actually exits; stage checks prevent late numerical success. Threads and already submitted remote requests cannot be forcibly cancelled. Lookup can temporarily return `started`, and a process crash can leave that state; automatic recovery is outside B07.

Added seventeen tests in `tests/test_api.py`: typed success/evidence, cache reuse, key-free/read-only GETs, invalid input and scope, malformed JSON, unknown UUID, Host/origin/JSON/body restrictions, domain abstentions, invalid model cells/output, 429/504/transport errors, budget blocks, storage failures, missing index/key, concurrency, expired pacing/reservations and late embedding/generation. One test starts Uvicorn on an ephemeral 127.0.0.1 port and exercises real HTTP with simulated SDK responses, then stops the server. All model responses in B07 verification are simulated; no live AI requests were made.

The first new test run found an incorrect expectation that absent generation usage was a single null. The existing provider correctly preserves a dictionary of null token counters. Corrected the test rather than changing accounting. Tightened pacing to stop sleeping at the remaining deadline and added an executable check. A PowerShell log-capture attempt rendered the dependency warning as a shell error; final checks used subprocess capture and verified actual native exit codes, without suppressing warnings.

Final commands ran from the repository root using the project executables:

```powershell
& .\.venv\Scripts\ruff.exe check .
& .\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -v
& .\.venv\Scripts\python.exe -B -X utf8 scripts/inspect_finqa.py --case all --check
& .\.venv\Scripts\python.exe -B -X utf8 -m scripts.prepare_corpus --check
& .\.venv\Scripts\python.exe -B -X utf8 -m scripts.build_index --check
```

Ruff format verification covered 29 current application/command/test files; its complete argument list and all six successful exit codes are in `B07_API_RESULTS.json`. The README's `uv run --locked ...` commands reproduce the same project environment. Temporary task-local Python helpers applied the reviewed edits, captured checks, compared protected hashes/journal records, checked existing-result projection and aligned tracking; the public JSON is the sanitized summary, not their full machine-specific transcript.

Observed: all 51 tests pass in 6.855 s, Ruff lint/format pass, all ten FinQA cases and three negative guards pass, prepared corpus and index checks pass. The installed Starlette emits a TestClient/httpx deprecation warning; the locked combination passes and was not upgraded as part of B07.

A separate check loaded the actual twenty report groups and read all fourteen B06 analyses through the API: seven successes, four failures, two insufficient-evidence states and one unsupported request. Their states/numbers matched stored records; no SDK client was initialized. All 215 call rows and fourteen analysis rows remain exact. Sources, prepared/index bundles, both embedding caches, historical evidence, dependencies and private files remain unchanged. The local allowance stays EUR 6.1633250, not confirmed spending; billing settings were not changed. B06's initial four 504s and 15-19-second follow-ups remain documented limitations.

Updated README, AGENTS, architecture, blueprint and backlog; added `B07_API.md` and `B07_API_RESULTS.json`. Updated the existing GitHub issue #7's four tasks and completion evidence, closed it as completed, and moved its existing card to Done and B08's existing card to Ready. Readback verified thirteen preserved item identities, eleven other cards unchanged and the B08 issue still open with its body unchanged. Evidence is explicitly local pending the user's commit/push. No duplicate issue, comment, staging, commit or push was created.

```powershell
gh api repos/FekherJ/FigureTrail/issues/7
gh project item-list 2 --owner FekherJ --format json
gh project field-list 2 --owner FekherJ --format json
gh api --method PATCH repos/FekherJ/FigureTrail/issues/7 --input <reviewed-payload.json>
gh project item-edit --id <existing-B07-item> --project-id <existing-project> --field-id <Status-field> --single-select-option-id <Done-option>
gh project item-edit --id <existing-B08-item> --project-id <existing-project> --field-id <Status-field> --single-select-option-id <Ready-option>
git diff --check
git diff --cached --name-only
git status --short
```

GitHub placeholders above denote the saved structured payload and existing read-back IDs, not new setup inputs. Next: B08 formalizes evaluations and measures an observed weakness. No B08 work or live campaign started here.


### B07 final handoff

Checked 184 local Markdown links with exact filename case: none missing. The final protected-file comparison permits twelve intentional existing-file changes and preserves the other 109 baseline files. Three new public files contain the API tests and verification report/JSON. All prior calls/analyses remain exact; staging is empty and HEAD is still `9e9bc95`. The limited current-public-text credential-pattern scan found no matches; it is not a complete secret/history audit. A final GitHub read matches the verified B07 Done / B08 Ready board and preserves the other cards. No B08 implementation, live AI call, commit or push followed the checks.


## 23. Selective code explanations — 28 October 2026

Added concise English comments at the main boundaries in nine application modules: RAG context and the shared workflow; corpus/chunks/cells and version pointers; embeddings, cache reuse and pacing; FTS5/BM25 versus cosine search; SQLite/vector row alignment; Pydantic contracts and Decimal results; SDK accounting/call IDs; and API middleware/thread/timeout handling. Clarified several existing comments, including the already implemented cosine search. Avoided line-by-line narration and new runtime/docstring/schema changes. Features, prompts and dependencies are unchanged, so README/backlog acceptance criteria and the dated B07 evidence were not rewritten.

Started from clean local commit `dc7ed5b`. Compared the complete Python syntax trees before/after for all nine modules, including literals and docstrings: identical. Code fingerprints naturally change because they hash file bytes, including comments; previous saved runs and their fingerprints remain historical records. Ruff lint passed across the repository, all ten application files passed formatting, and all 51 offline tests passed in 7.979 s. The existing TestClient/httpx deprecation warning remains visible. No live AI requests were made; source/index/cache/journal/private files and historical results retain their baseline hashes.

The task-local checker invoked the installed project Ruff and Python executables and captured native exit codes. Equivalent locked-environment commands are:

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check app
uv run --locked python -B -X utf8 -m unittest discover -s tests -v
git diff --check
git diff --cached --name-only
```

No new behavior-specific tests, dependencies or roadmap items were introduced for this comment-only change. The final diff is limited to the nine source modules and this log; staging remains empty. No commit/push or GitHub issue update was performed. B08 remains the next implementation item.


## 24. Code reading map — 28 October 2026

Created a private Markdown reading guide and a locally rendered sequence image. It distinguishes reading order from HTTP runtime order, follows the shared fixed workflow through search/cache, prompt construction, structured generation, source validation/calculation and saved lookup, and points to the relevant function names and existing tests/evaluator. Preparation and operational controls are summarized separately. Current capabilities, simulated tests and measured limitations remain distinct. The editable Mermaid source is included with the rendered image so Markdown preview does not require a Mermaid extension.

Verified named functions against Python syntax trees and all local links against exact filename case. Parsed/rendered the Mermaid with an existing local library using headless Edge and inspected the image. No packages were installed or document contents sent to an external service. Rendering setup needed a Windows file URL for its JavaScript import and the installed Edge channel instead of an unavailable Playwright browser. Checked the two illustrative cells against the current source-only corpus. The guide/image are ignored by Git. Application files, data, caches, historical results and existing edits are unchanged; no model requests or new application tests were needed for this documentation-only task. Existing regression results remain those recorded in section 23. No staging, commit, push or issue changes were performed.


## 25. Essential-sequence parameter documentation — 28 October 2026

Added focused docstrings to the twelve functions named in the reading map's essential sequence, plus their cache, budget, configuration, saved-lookup and SDK callback helpers: 24 functions and 79 explicit parameters across six application modules. Each function explains its role, inputs and return value; relevant failure/side-effect boundaries are stated. Documented object inputs, original cell versus retrieved-chunk data, report scope, run/call records, output schemas, absolute deadlines and cooperative-stop flags. Updated the private reading map with hover/navigation and signature conventions. Kept routine lines and unrelated functions unchanged and removed a few now-duplicate comments.

Verified documentation for every explicit parameter on the targeted functions. Python syntax trees match the baseline after excluding documentation strings, so signatures and executable logic are unchanged. FastAPI request/response contracts also match; only the two documented handlers' OpenAPI descriptions changed. Pydantic model classes/schema definitions were not altered. Code fingerprints naturally change with documentation bytes; historical records retain their measured versions.

Ruff lint passes and all ten application files pass formatting. All 51 offline tests passed in 7.143 s; provider responses were simulated. After the final prose/docstring-layout polish, repeated syntax/parameter, lint and formatting checks. Sources, corpus/index bundles, caches, journal, prior evidence, existing edits and the guide image are preserved. No live model requests, new dependencies or tests were needed. The existing TestClient/httpx warning remains visible. No staging, commit, push or GitHub issue update was performed; B08 remains next.

Reproduce the project checks with:

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check app
uv run --locked python -B -X utf8 -m unittest discover -s tests -v
git diff --check
```


## 26. Essential runtime line explanations — 29 October 2026

Resumed after a usage-limit interruption. The earlier attempt had saved a draft annotation plan and flagged 76 lines requiring explanations; it had not applied the new line annotations. A fresh resumption baseline confirmed clean local commit `2f09352`, containing the earlier comments/docs. Preserved that state and completed the audited plan rather than resetting work.

The user explicitly requested beginner explanations of every line in the essential sequence, replacing the earlier sparse-comment preference for that scope. Added line explanations across six runtime modules and direct helpers: API admission/execution/lookup, shared workflow, source payloads, query cache/retrieval, SDK/budget handling and deterministic context/calculation. Comments explain variable contents, arguments, dictionary fields, branches, comprehensions, resource cleanup, callbacks and time/stop controls. Existing purpose/parameter/return docstrings are unchanged. Blank lines and standalone closing punctuation are explained in the reading map's syntax key rather than receiving repetitive closing-bracket comments. The annotation audit covers 859 meaningful source lines; unrelated preparation implementations and tests are unchanged.

Updated AGENTS with the explicit scope of the newer comment preference and expanded the ignored private reading map with a short Python notation key. The existing sequence image remains valid and unchanged. Kept the current application layout and dependencies; no behavior, feature, model or configuration change was introduced.

Verification: complete Python syntax trees, including literals and docstrings, are identical to the fresh baseline after applying/formatting annotations. Ruff lint passes; all ten application files pass formatting. All 51 offline tests passed in 7.587 s with simulated provider responses. Checked all 22 private-guide links. The existing TestClient/httpx deprecation warning remains visible. Baseline fingerprints verify preservation of source data, bundles, caches, provider/analysis journals, historical evidence, private PDFs and the guide image. No live AI request, package installation, billing change, staging, commit, push or GitHub issue update occurred. Code fingerprints naturally change with comment bytes; previous execution fingerprints remain historical records. B08 remains the next implementation item.

Reproduce the project checks from the repository root:

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check app
uv run --locked python -B -X utf8 -m unittest discover -s tests -v
git diff --check
git diff --cached --name-only
```


## 27. Execute function reference — 30 October 2026

Created an ignored private Markdown reference explaining the current execute() function: inputs, SDK client/provider distinction, enclosing variables, retriever/cache/pacer setup, delegation to analyze(), named arguments and nested finally cleanup. Checked the explanation against the actual function and verified the three relative file links and Git exclusion. No application code changed; no model requests, new dependencies, staging, commit or push occurred. Application tests were not repeated for this documentation-only change.


## 28. Private workflow references — 30 October 2026

Added an ignored private workflow index and eight stage-based Markdown guides covering orchestration, retrieval/cache, source payload construction, provider calls/accounting, evidence validation/calculation, API/persistence, data preparation/index loading and evaluation. Linked the existing reading map and execute reference to the new guides. Source-derived signatures show actual parameter names and defaults; explanations distinguish implemented fixed behavior from planned agents and broader evaluation.

Verification: checked 73 relative file/directory links, balanced code fences and 15 signatures extracted from current source syntax trees. Git confirms all nine new documents are ignored. Before/after SHA-256 inventories confirm preservation of application code, prompts, tests, evaluation artifacts, data/indexes/caches/journal and existing private PDFs/assets. Only the two existing private navigation documents were intentionally extended. This is a documentation-only change; application tests were not repeated. No SDK/model calls, dependencies, staging, commit, push or backlog status changes occurred.


## 29. Consolidated private workflow explanation — 30 October 2026

Consolidated the full execute reference and eight stage explanations into the existing private workflow guide. It now contains the explanations directly, with an internal reading order and corrected source links, rather than requiring separate documents. Retained the original references and updated the reading map to identify the consolidated guide as self-contained. Verified all 47 links/anchors, balanced code fences, inclusion of all nine sections, and unchanged application/data/prompt/test/evaluation file fingerprints. No application behavior changed; no model calls or tests were run for this documentation-only change. No staging, commit or push.


## 30. Restore concise source comments — 30 October 2026

Read current GitHub main through the GitHub connector: commit `2f09352754b9ac9668267a9167ae2103d513809b` ("added comments"). Confirmed that the same immutable commit is available locally. All 31 tracked Python syntax trees, including docstrings, matched the current local files before restoration. Restored the six locally expanded modules exactly from that commit: calculator, embeddings, llm, main, retrieval and service. The entire app directory now matches the verified GitHub commit, retaining its essential comments and parameter/return docstrings.

Updated AGENTS to keep concise comments in code and beginner explanations in private guides. Corrected the private reading map's obsolete claim about line-by-line source annotations. The full workflow guide, original execute guide, other private references, PDFs and assets are preserved. Saved a recoverable copy of the verbose source outside the repository in the task workspace.

Verification: Ruff lint passed across the repository; all ten app files passed formatting; all 51 offline tests passed using simulated providers; git diff --check passed. The existing Starlette TestClient/httpx deprecation warning remains visible. Before/after fingerprints preserve other tracked files, source data, index bundles, caches, journals, tests, prompts, evaluation evidence and private documents except the intentionally updated reading map. Staging is unchanged. No model requests, package changes, commit, push or backlog status changes occurred. Existing saved execution fingerprints remain historical records.

Commands used (installed project executables, equivalent to the following locked environment commands):

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check app
uv run --locked python -B -X utf8 -m unittest discover -s tests -v
git diff --check
```


## 31. Private SDK/client/provider chart — 30 October 2026

Added the previously discussed Mermaid relationship chart beside the Gemini provider explanation in the private consolidated workflow guide, with a plain-text fallback. Checked insertion and balanced Markdown code fences. Documentation-only change; no application code, tests, data or other guides changed, and no model calls, staging, commit or push occurred.


## 32. Preview-compatible private chart — 30 October 2026

The supplied editor screenshot showed a blank Mermaid chart. Replaced that inline block in the private workflow guide with a relative PNG image reference, retaining Mermaid source as a separate private asset. Rendered locally using Windows System.Drawing, visually inspected the PNG for labels/arrows/contrast, and verified copied image bytes, PNG signature, relative asset existence and balanced code fences. No dependency or application change; no model calls or application tests were needed. No staging, commit or push.


## 33. Coding-principles adoption and project audit — 1 November 2026

Reviewed multica-ai/andrej-karpathy-skills at upstream commit `2c606141936f1eeef17fa3043a72095b4765b9c2` through the GitHub connector, including its single karpathy-guidelines skill and CLAUDE.md/README descriptions. Added all four principles to AGENTS as project-compatible instructions, preserving existing requirements and local edits. No global skill installation or dependency was needed. See [review](KARPATHY_GUIDELINES_REVIEW.md) and [structured evidence](KARPATHY_GUIDELINES_REVIEW_RESULTS.json).

Reviewed runtime/preparation/evaluation/test/configuration responsibilities and current documentation. The tracked inventory covers 86 files; all 31 Python files parsed and tracked JSON parsed successfully. Ruff lint passed; the README's full formatting scope passed for 29 files; all 51 offline tests passed in 15.426 s. Environment, ten-case source/export verification, reproducible corpus preparation and current index checks passed without writing those artifacts. Checked 184 existing Markdown targets with no missing links, plus the new review/instruction links. The existing TestClient/httpx warning remains visible.

A simulated two-query probe confirmed that retrieval evaluation continues after a SQLite storage error. Other findings concern incomplete execution fingerprints, stale documentation/CI claims and explicit SDK cleanup in two CLI paths. The audit distinguishes confirmed behavior, source observations, planned B08/B12 work and scope limits. No runtime fixes or wholesale refactors were applied. Existing application code, tests, prompts, data, bundles, caches, journals, evidence and private guides/PDFs remain unchanged. No live model request, package installation, staging, commit, push or issue/board update occurred. B08 remains the next implementation item; address the evaluator storage-stop finding before the next live retrieval campaign.

Commands are recorded in the structured evidence and the report. Tests used installed project executables equivalent to the documented locked-environment commands; artifact verification used --check only.


## 34. Retrieval evaluator storage-stop correction — 1 November 2026

Resolved audit finding F01 in the existing retrieve_cases() function. Filesystem/SQLite storage exceptions now fail the triggering entry with retrieval_storage_failed and stop all later searches across methods and questions. Remaining planned entries receive blocked/campaign_storage_failure with empty hits; completed results remain intact. score_results() retains every entry in its existing denominator and non-passing failures count, and adds a separate blocked subset count. Ordinary ValueError and ProviderError behavior is unchanged. A failure to write the final report can still prevent durable output; the evaluator cannot guarantee persistence on failed storage.

Added three regression tests before the fix. The initial nine-test retrieval run failed with nine reported failures (the cache test and eight storage-position subtests), reproducing extra searches and missing storage-specific error codes. After the fix, all nine retrieval tests pass. The position test covers filesystem and SQLite errors at each of four scheduled query/method positions, checks exact search counts and preserved case/method coverage, and verifies scoring denominators/blocked counts. The cache test exercises the real retriever with a failing cache put and simulated provider: only one search and one embedding attempt occur. A compatibility test confirms ordinary input/provider failures still allow later cases. Raw storage messages are excluded from result records.

Ruff lint and the README's 29-file formatting scope pass. All 54 offline tests pass in 8.122 s, including the existing local HTTP tests with simulated providers. The existing TestClient/httpx warning remains visible. Updated current test counts and the storage-stop contract in README/AGENTS, the B05 backlog follow-up, the audit resolution note and the private consolidated workflow guide. Historical B05/B07 measurements and the original audit JSON remain unchanged; B08 and audit F02–F04 remain outstanding.

Commands used via installed project executables, equivalent to:

```powershell
uv run --locked python -B -X utf8 -m unittest discover -s tests -p test_retrieval.py -v
uv run --locked ruff check .
uv run --locked ruff format --check evals/retrieval.py tests/test_retrieval.py
uv run --locked python -B -X utf8 -m unittest discover -s tests -v
git diff --check
```

Also ran the full formatting command from README. Before/after fingerprints preserve unrelated code, prompts, dependencies, data, corpus/index bundles, caches, provider/analysis journals, historical evidence and private PDFs/assets. Existing instruction/log edits were preserved. No live AI requests, dependency installation, staging, commit, push or GitHub issue/board change occurred.


## 35. CLI client ownership and current-state documentation — 1 November 2026

Rechecked audit F03/F04 against current files: both CLI paths still constructed GeminiProvider(create_client()) without explicit client cleanup, and the backlog/integration/CI statements remained stale. Added local client ownership and guarded finally cleanup in scripts/search.py and evals/retrieval.py, including failures during provider or pacer construction. Lexical and cached evaluator paths still create no SDK client. Retained the existing F01 campaign-storage-stop implementation and tests unchanged.

Added four offline CLI lifecycle tests before the fix. The initial run reported ten failing cleanup subtests: neither path called close on success, provider/pacer setup failure, provider failure or storage failure. After the fix all lifecycle checks pass, including two non-live search variants and three lexical/cached evaluator variants. Providers, SDK clients and search results are simulated; fixtures and evaluation outputs use temporary directories and a local test journal.

Corrected current backlog transitions to B08, architecture descriptions of implemented B06 evaluation/B07 integration, and blueprint CI claims. CI is explicitly planned; no workflow was created. Preserved dated measurements, historical verification JSON and original audit evidence; dated follow-ups mark F03/F04 resolved and F02 still open. Updated current test counts, README formatting scope and the private consolidated guide. No unrelated architecture or feature change was introduced.

Verification: repository Ruff lint passes; the expanded documented formatting scope passes for 30 files; all 58 offline tests pass in 8.538 s. The existing TestClient/httpx warning remains visible. Checked 119 links in changed Markdown and removed the identified stale phrases. Git diff --check passes. Before/after fingerprints preserve other application code, prior tests (including F01), dependencies, data, corpus/index bundles, caches, provider/analysis journals, historical reports/JSON and private PDFs/assets. Existing local edits and staging are preserved.

Commands used through installed project executables, equivalent to:

```powershell
uv run --locked python -B -X utf8 -m unittest discover -s tests -p test_cli_lifecycle.py -v
uv run --locked ruff check .
uv run --locked python -B -X utf8 -m unittest discover -s tests -v
git diff --check
```

Ran the complete formatting command from README, including tests/test_cli_lifecycle.py. No live AI calls, dependencies, staging, commit, push or GitHub issue/board changes occurred. B08 remains the next implementation item; the complete-execution-identity finding F02 remains open.


## 36. Minimal credential-free CI workflow — 1 November 2026

Added .github/workflows/ci.yml with one Ubuntu 24.04 job for pushes, pull requests and manual dispatch. Pins checkout/setup-uv commits, uv 0.11.14 and the project's Python 3.14.5; uses uv sync --locked --no-build. Token permissions are contents:read, checkout credentials are not persisted, caches are disabled, and model API keys are empty. No live model command is included. Downloads FinQA at immutable commit 0f16e2867befa6840783e58be38c9efb9229d742, verifies the existing SHA-256, generates only ignored source exports and runs the existing ten-case --check verifier. This avoids rewriting committed JSON reference bytes across operating systems. The job checks environment/FTS5/NumPy, lint, formatting, all offline tests and tracked-file/whitespace preservation.

Validation: actionlint 1.7.12 passed. Created an isolated Ubuntu 24.04 WSL checkout, downloaded a fresh Python runtime and installed all 33 locked distributions with a separate cache/environment, then executed the workflow run blocks verbatim. All ten data cases, environment checks, lint, 30-file formatting and 58 offline tests passed (14.313 s). A temporary deliberate failure produced 59 tests, one expected failure and exit code 1 through the same test command/shell; removed the probe and confirmed a clean tracked-file diff. A separate wrong-hash probe failed before raw/export files were written. Downloaded validation tools were verified against upstream checksums and confined to the task workspace; a task-owned Python launcher link created during setup was removed after checking its target.

The first local validation helper needed its step-name parser corrected before execution. The first Ubuntu suite then exposed a 150 ms deadline test expiring before generation began on slower mounted storage. Changed only the two test margins to 1.0 s, preserving cancellation/slot/result/latency assertions and leaving production deadlines/application code unchanged. The corrected Ubuntu run passed. Windows regression also passes: 58 tests in 9.946 s, lint and the documented formatting scope. The existing TestClient/httpx deprecation warning remains visible. Checked 97 relative Markdown links and workflow/README formatting-command alignment.

Updated README, blueprint, backlog, engineering instructions, source provenance and audit follow-up. [CI verification](CI_WORKFLOW.md) and [structured evidence](CI_WORKFLOW_RESULTS.json) distinguish local validation from hosted acceptance. GitHub-hosted green/red runs remain pending publication; no hosted run URL or success is claimed. Existing instructions to leave commits/pushes to the user remain in force. No GitHub write/issue/board operation, live AI request, application/dependency upgrade or project-journal mutation occurred. Historical reports/reference bytes, data/index/cache/journal files and private materials retain baseline fingerprints. Staging is unchanged; B08 remains next.

Actual local commands included checksum-verified Linux uv/actionlint executables and these project commands:

```text
actionlint -shellcheck= -pyflakes= .github/workflows/ci.yml
uv python install
uv sync --locked --no-build
uv run --locked python -B -X utf8 scripts/inspect_finqa.py --case all --check
uv run --locked python -B -X utf8 scripts/check_environment.py
uv run --locked ruff check .
uv run --locked python -B -X utf8 -m unittest discover -s tests -v
git diff --exit-code
git diff --check
```

The workflow's inline data preparation and full README formatting command were also executed. The deliberate failure and wrong-hash probes ran only in isolated task directories, not the project working tree.


## 37. GitHub-hosted CI success verified — 1 November 2026

After the user committed/pushed CI, verified run [41318662604](https://github.com/FekherJ/FigureTrail/actions/runs/41318662604) and job 124884022866 through GitHub read APIs/logs. Commit `d901156ba47e075c640b4d27231a376131a9109c`, push on main, attempt 1, conclusion success. Every job step succeeded. GitHub-hosted Ubuntu 24.04 installed Python 3.14.5/uv 0.11.14 and all 33 locked distributions, verified the pinned FinQA hash and ten cases, passed lint and 30-file formatting, and passed all 58 offline tests in 4.751 s. Tracked-file and whitespace checks passed. Logs confirm empty Gemini/Google API key variables, disabled uv caching and fresh environment/dependency setup. Job duration 17 s, workflow summary 20 s; these are not model-latency measurements. Existing TestClient/httpx warning remains visible.

Updated the CI report/structured evidence and current README/blueprint/backlog/audit status. Retained local Ubuntu/Windows measurements and the separate local deliberate-failure evidence. Hosted negative acceptance remains pending: no remote failure-test branch/run was created because the user chose to handle commits/pushes. The earlier instruction/code changes and historical records remain intact. This verification used read-only GitHub operations; the connector's combined-status view was empty for the push run, so the GitHub CLI read located it and connected workflow APIs supplied jobs/logs.

Documentation/evidence-only update: checked JSON, relative links and Git whitespace, with fingerprints preserving application/tests/workflow, dependency files, sources/indexes/caches/journals and private materials. No test rerun, live model request, staging, commit, push or issue update was needed or performed.


## 38. Prepare isolated hosted failure acceptance check — 1 November 2026

Rechecked hosted workflow history: only the successful main run 41318662604 exists; the hosted intentional-failure check is still outstanding. Created a separate local worktree and ci/verify-failure branch at the verified d901156 commit. Added one branch-only test which intentionally fails, with no application/data/model calls. Its lint and formatting checks pass; its focused unittest run exits 1 for the expected assertion. The main worktree/branch, its existing documentation edits, application/tests/workflow, private materials and data/journals remain intact. No staging, commit or push occurred; the user explicitly retains those steps.

Added ignored private instructions with exact publication and cleanup commands. Clarified CI structured evidence: run_status describes the completed green run; the overall status remains green_verified_red_pending. Preparation is not recorded as a hosted failed run. Recorded the pending branch/probe without fabricating run URLs. Hosted red and restored-green verification require user publication before they can be completed.

Verified worktree isolation, probe lint/format and expected exit code, JSON, main HEAD/branch, unchanged staging and preservation fingerprints; Git whitespace checks pass. This is the remaining CI acceptance step, not a new product feature or a B08 completion. No model request, dependency change or GitHub write operation was made.


## 39. Hosted failure propagation verified — 1 November 2026

The user published commit `95b596f15799adc601ca57ee94a477c716ed2736` on the isolated `ci/verify-failure` branch. Read-only GitHub run/job APIs and logs verify [run 41332322419](https://github.com/FekherJ/FigureTrail/actions/runs/41332322419), job 124924827061: setup, data, environment, lint and formatting passed; Run offline tests failed with 59 tests in 4.658 s, one deliberate assertion failure and exit code 1. The downstream reproducibility check was skipped. Model keys were empty. This establishes hosted failure propagation, not a product regression or model-quality measurement.

Removed only the temporary test in the separate validation worktree. Git diff against the original d901156 baseline confirms its remaining tracked content matches the original CI commit. Updated current CI status/evidence and ignored private cleanup commands; preserved historical local/hosted-green measurements. The restored-green run remains pending user commit/push. No staging, commit, push, remote configuration, application/dependency change or live AI call was performed. Main branch/HEAD, staging and unrelated tracked-file fingerprints are preserved; JSON and Git whitespace checks pass. No extra local suite run was needed: cleanup restores the already verified baseline and hosted green verification is the remaining check.


## 40. Hosted restoration and current project review — 1 November 2026

Verified the user's probe-removal commit `16e7ae95f138b6d5efb29ac3794a9665c6ca784d`, [run 41332673328](https://github.com/FekherJ/FigureTrail/actions/runs/41332673328), job 124925874875 via read-only GitHub metadata and logs. All hosted steps pass, including 58 tests in 4.695 s and tracked-file checks. The validation branch's tracked tree matches d901156. Hosted green/red/restored-green acceptance is complete; no merge is needed. Preserved prior measurements and recorded restoration separately.

Reviewed current backlog, architecture/blueprint, audit findings, README commands/status and the shared analysis/retrieval/provider/evaluation paths. Current runtime code, prompts, dependencies and tests match the audited main commit. Confirmed F02 is still open: analyze hashes only five modules and its configuration omits effective runtime settings. Updated README and current CI follow-ups, removed pending-restoration claims, and documented bounded F02 preparation under B08. Full B12 observability remains later; no runtime fix or new evaluation result is claimed.

Actual checks used installed project executables, equivalent to the README Ruff lint/format commands and python -B -X utf8 with unittest discover, scripts/check_environment.py, scripts/inspect_finqa.py --case all --check, -m scripts.prepare_corpus --check and -m scripts.build_index --check. All pass: 58 offline tests in 10.131 s; 30 formatted files; ten reviewed cases; validated 20-source/186-chunk/243-cell corpus and aligned 186-by-768 index. Parsed 32 tracked Python files/all tracked JSON and checked local Markdown links/whitespace. The TestClient/httpx deprecation warning remains visible. Model keys were empty for child checks. Before/after fingerprints preserve application/tests/prompts/workflow/dependencies, raw/reference data, source/index/cache/journal bytes and private materials except the explicitly updated CI instructions. Staging is unchanged; no commit, push, GitHub write, dependency installation or live model call occurred.


## 41. Fixed-workflow execution identity — 9 November 2026

Closed audit F02 as bounded B08 preparation. Added execution_identity() inside existing app/service.py: named hashes of all ten top-level application modules plus pyproject.toml, uv.lock and .python-version; canonical aggregate hash and owned effective workflow/retrieval/scope/embedding/pacing/provider/runtime settings. Records label the new format fixed-execution-v1. Prompt/corpus/index identities remain separate. No database migration or API contract change; historical records keep their original fields/hashes. Disk fingerprints require restart after source/dependency edits; they do not attest already loaded bytecode or deterministic hosted output.

Centralized existing SDK request settings in app/llm.py without changing defaults and explicitly pass the captured generation token ceiling. Lexical term truncation now reads its recorded configuration value instead of a repeated literal, retaining the existing 64-term default. Added four meaningful offline regression tests in tests/test_analysis.py. Corrected the initial legacy fixture to include public evidence rank/score and call summary fields; the corrected pre-fix run had two missing-identity/settings errors and one missing-lock rejection failure, while legacy lookup passed. All four pass after implementation, including code/dependency changes, settings reaching behavior, owned snapshots, secret exclusion, old reads and stop-before-search on missing uv.lock.

Actual commands: the focused identity unittest discovery, README Ruff lint/format, full offline unittest discovery, environment, ten-case --check, prepared-corpus --check and index --check commands. All 62 tests pass in 13.001 s; lint and 30-file formatting pass. All 14 real historical analyses read and validate through public_result() with SQLite mode=ro; journal bytes are unchanged. Existing TestClient/httpx warning remains visible. Child checks have empty model-key variables; no live requests, dependency installations or corpus/index rebuilds occurred.

Updated README, backlog readiness, architecture/blueprint, engineering instructions, audit current status and the ignored consolidated workflow guide. [Identity verification](B08_EXECUTION_IDENTITY.md) and [results](B08_EXECUTION_IDENTITY_RESULTS.json) distinguish this local 62-test result from prior hosted 58-test evidence. Broader B08 comparisons and all B12 event/export/UI work remain open. Before/after fingerprints preserve other code/tests, dependencies, raw/reference/source/index/cache/journal files, earlier measurement JSON/reports and private PDFs/assets; prior local edits and staging remain intact. Commits and pushes remain with the user.


## 42. Published identity baseline and B08 workflow comparison — 9 November 2026

Verified user commit b9cd10942217418380c72ceb76de251f0d82f296 and GitHub run 42684643190/job 129388061759 through read-only metadata/logs: all steps succeed, 62 tests in 7.280 s. Main was clean at task start. Extended the existing evals/analysis.py rather than adding a framework: key-free/read-only plans, explicit lexical/semantic live runs through shared analyze(), references loaded after execution, matched saved-report comparisons, proof/cell/unit/scale/year/numeric/abstention/error metrics, attempt and campaign/wait timings, known/unknown token/cost reporting. Shared existing generation/embedding reservation constants with app/llm.py and captured them in app/service.py configuration; values and provider request defaults are unchanged.

Regression-first scoring probes showed five false-positive/identity failures and a nonfinite-value error. Added ten tests beyond the original evaluator test; all eleven evaluator tests now pass. Coverage includes false-positive evidence/context scoring, NaN, negative identity, allowance plans without writes/credentials, reference separation, client cleanup, matched inputs, unknown counters/cost, storage/report-write stopping, quota stopping and history-based pacing. Full suite: 72 tests in 13.702 s, plus lint/30-file formatting, ten source cases, corpus/index checks and read-only plans. Existing TestClient/httpx warning remains visible. Offline checks clear model-key variables and do not send requests.

Live commands were explicit method-selected evals.analysis --live campaigns. Initial lexical run 84466ab4-21bc-4df0-bc51-d89f5603ac3b produced 8/10 correct and 2/2 negatives. Initial semantic df5cb57d-d398-4ba1-acb2-1b4645379ac8 produced 5/10 and 0/2 with one 503/five 429s. The batches were launched too close together without generation pacing; this execution error is preserved as evidence. Added 12-RPM shared-journal generation pacing and stop-on-429 with regression checks before further requests. No raw report or failure was overwritten. The first pacing-edit helper needed its formatted call-site match corrected before it wrote any project changes.

New matched paced pair: lexical b4afb150-a07c-4643-b8a0-7edcd946a52b is 8/10 correct, 9/10 complete proof and 2/2 negatives; semantic 947b3082-84ea-4483-9ce1-cf6c60b3bacd is 6/10 correct, 10/10 complete proof and 1/2 negatives. No paced 429s occurred; three semantic 503s remain. Comparison verifies common cases/references, source/index/prompt/application identities, runtime settings, scoring policy, evaluator hash and pacing. It does not establish general retriever superiority; API default stays unchanged. C07's correct 1063/1030 cell selection is refused for ambiguous units. C06's identical generation payload succeeded lexically and failed with semantic's 503, distinguishing provider behavior from evidence coverage.

This step made 48 generations and two query embeddings across four campaigns, all through the journal/allowance guard with no automatic retries. Current conservative allowance EUR 15.5512000, not actual billing. Existing 215 call rows, 14 analyses and ten query vectors retain hashes; new totals are 265/62/12. Failed unknown-usage calls retain reservations; no billing or budget reset occurred. No further full live campaign is started because remaining worst-case capacity is below twelve generation reservations.

Updated README/backlog, architecture/blueprint, engineering instructions, audit navigation, private workflow guide and hosted identity follow-up. [B08 report](B08_WORKFLOW_EVALUATION.md) and [structured evidence](B08_WORKFLOW_EVALUATION_RESULTS.json) retain all four protocols' outcomes and actual scope: ten development positives/two negatives, no reserved cases. Optional 20+10 expansion is deferred; report-disjoint reserved preparation remains required before B13. Local B08 comparison is complete; B09 is next. GitHub issues/board are unchanged. Before/after fingerprints preserve dependencies, other application/tests/prompts, raw/reference/source/index/document-cache data, earlier reports and private PDFs/assets. No staging, commit, push or dependency installation occurred; changes remain for user review/publication.


## 43. B09 evidence interface — 10 November 2026

Verified the user's pushed B08 commit 92db8b0a23c92b99216a78c1c7fb2fe111eb2cff and GitHub run 42689851809/job 129406396890: all steps succeed, 72 tests in 6.097 s. Added one same-origin workspace under app/static/ and root/static serving in app/main.py. No frontend framework/build, application dependency or JSON schema change. Question/scope submission, waiting/duplicate protection, original operands/units/periods/formula/evidence, technical details, saved lookup/bookmarks and explicit domain/technical/unfinalized states reuse existing API routes. All dynamic source strings use textContent; CSP and static-file containment supplement the boundary. No auto retry/polling or claim of forced cancellation; static serving is independent of the data root.

Two UI-serving regressions first failed with 404, then passed after implementation. All 74 offline tests pass in 13.026 s; lint and 30-file Python formatting, environment, ten-case --check, corpus --check and index --check pass. Model keys were empty during offline checks. Existing TestClient/httpx warning remains visible. The interruption occurred before browser-tool installation when automatic approval review could not run due to the account usage limit; that action was not executed until the resumed turn. Connected browser/node tools lacked Node, so verification used task-isolated Playwright 1.65.0 and installed headless Edge 157.0.4341.42, without changing the project lock/dependencies. The original temporary test server survived interruption; a restart found its occupied port, and the existing task server/fixtures were reused.

Twelve Edge desktop/mobile interaction checks pass: initial GET-only load, real HTTP submission with simulated SDK, values/formula/headers/excerpts, source links and bookmark reload, insufficient evidence, simulated 503, literal hostile HTML in question/source/labels, unknown/malformed IDs, intercepted 504 plus read-only unfinalized lookup, waiting/duplicate prevention, blank-question/labels, 390px no page overflow and lookup with reports unavailable. No JS/page errors or CSP violations. Browser fixtures use a temporary corpus/journal; provider responses are simulated and the 504/report-unavailable browser envelopes are explicitly intercepted. The task-local browser harness is separate from hosted CI.

A key-free real-data server rendered saved live B08 C01 execution ed53161d-972f-4ef6-a55f-9ebf61e9eb56 with only GET requests and unchanged journal bytes. Visual inspection caught a misleading date-first display: year 2008/estimate coexists with reserve-context date 2007-12-31. The UI now displays a date only if its year matches the period year; browser assertions verify 2008 estimate for both operands and preserve raw context under execution details. Original records/calculator/source values were not rewritten. Added a keyboard-focusable scroll region and reduced-motion handling; no full accessibility certification is claimed. The final browser suite and real-data period check pass after the correction. Temporary test/preview servers were stopped.

Updated README/status/preview, backlog, architecture/blueprint, engineering instructions, audit navigation, CI follow-up and private workflow guide. [B09 report](B09_EVIDENCE_INTERFACE.md), [structured results](B09_EVIDENCE_INTERFACE_RESULTS.json) and three curated screenshots distinguish real saved output from simulated UI fixtures. Sources, indexes, embedding caches, provider/analysis journals, historical evaluations and private PDFs/assets retain fingerprints; only the private guide is intentionally updated. No live model calls, billing/budget changes, project dependency installation, staging, commit, push or GitHub issue/board write occurred. Browser tooling remains in the task workspace. B09 is complete locally; B10 is next. Provider 503 and reserved-case/source-coverage limits remain open.

Actual checks used project executables equivalent to the README Ruff lint/format and unittest commands, scripts/check_environment.py, scripts/inspect_finqa.py --case all --check, -m scripts.prepare_corpus --check and -m scripts.build_index --check. Browser commands used uv run --no-project --python <project-python> --with playwright==1.65.0 python <task-check-script> with a separate UV_CACHE_DIR. Preview used a temporary one-worker localhost server with empty model keys; no server is left running by this step.

## 44. GitHub backlog alignment — 12 November 2026

The user reported that Project 2 still showed B08 Ready and B09 Backlog. Local Markdown changes had not synchronized external tracking. Verified published main commit 3df555442b7dd40940bcee4b5649d6d093ca68a1 (B09 evidence UI) and successful GitHub Actions run 43274318491. Read the existing thirteen Project items and Status options before editing.

Used authenticated GitHub CLI `gh project item-list 2 --owner FekherJ --format json --limit 30`, `gh project field-list 2 --owner FekherJ --format json`, and `gh project view 2 --owner FekherJ --format json`. Updated issues #8 and #9 with their current backlog sections via `gh issue edit <number> --repo FekherJ/FigureTrail --body-file <task-local-file>`, including checked tasks, immutable published evidence links and the deferred held-out evaluation. Closed each with `gh issue close <number> --repo FekherJ/FigureTrail --reason completed`. Set their existing Project Status fields to Done and B10 to Ready with `gh project item-edit --id <existing-item-id> --project-id <existing-project-id> --field-id <status-field-id> --single-select-option-id <existing-option-id>`.

Read back every Project item and issues #8/#9: B01–B09 Done, B10 Ready, B11–B13 Backlog; issues #8/#9 CLOSED with COMPLETED reason and updated checklists. No duplicate issues/cards or comments were created. Updated the local backlog tracking snapshot to match. No application changes, model calls, staging, commits or pushes. This remains a one-time synchronization rather than automatic Markdown-to-Project integration.

## 45. Project and backlog review - 23 November 2026

Read application/frontend, scripts, evaluators, test coverage, architecture/README/backlog and GitHub tracking. B01-B09 closed/Done, B10 open/Ready, B11-B13 Backlog; local main 3df555442b7dd40940bcee4b5649d6d093ca68a1 had only the two existing tracking-document edits. All 74 offline tests passed in 20.138 s; lint/30-file format, environment, ten cases, prepared corpus and index passed. Parsed 32 Python/27 JSON files and checked 248 local links. No model calls. Local journal contained 272 calls/67 analyses and EUR 16.6120700 allowance; actual billing unknown.

Read back the actual B09 CI run 43271600822/job 131369285450: 74 tests in 6.373 s and every step successful. Run 43274318491 is the successful Dependabot graph-update job, not the CI test job. The older section 44 identified it only as a successful Actions run; use 43271600822 for test evidence. B10 remained the next feature, beginning offline because full live campaign reservations exceed the remaining allowance.

## 46. B10 native-tool implementation and bounded pilot - 23 November 2026

Added app/agent.py and prompts/agent.md; strict tool contracts in app/schemas.py and native multi-turn requests in app/llm.py. The loop validates original report scope once, allows only retrieved chunks to be read and explicitly read cells to be calculated with the original question/shared calculator. Four generation calls, six tool calls and two searches are code-enforced. Model Content, native IDs and signatures continue in memory; no raw reasoning/signatures are recorded. Actions and outcomes are journaled before another generation. Deadline, cancellation, context, budget, provider and recording failures stop work. The existing journal-based generation pacer moved from evals.analysis into app.llm and remains imported by the evaluator, avoiding application dependencies on evals.

Explicit API mode=agent and scripts.analyze --mode agent --live share run_agent(); omission remains fixed/semantic. Public results add typed optional tool_events and all agent call summaries; old records remain readable. Browser submission remains fixed; saved agent lookup uses existing rendering. No framework, dependency, model/provider or billing change. evals.agent plans worst-case paired campaigns read-only, then runs only with --live and a fitting plan. Both modes receive identical original question/scope/retriever; references load after execution. Shared scoring now supports declared positive subsets and all agent calls, distinguishing agent union evidence from fixed top-k.

New tests first failed because app.agent did not exist, then passed after implementation. Added 14 tests: nine agent, four paired-evaluation and one API. Coverage includes mocked real SDK HTTP serialization, native IDs/signatures, forbidden text/tools/arguments/cells, scope, limits, cancellation, deadlines, budget/storage/provider failures, API lookup and read-only/budget-blocked planning. A temporary imported TestCase caused duplicate discovery; changed to a module import before reporting final counts. A new regression exposed literal top-five scoring after generalization; restored configured fixed top-k and retained explicit union scoring. The live protocols both used k=5, so scores are unaffected; original report bytes/hashes remain preserved.

Live protocol: python -B -X utf8 -m evals.agent --case-id C01 --live, executed twice as separate commands with fresh plans (at most five generations/two new embeddings per pair, EUR 5.02 worst-case each). Initial campaign 71869bee-f944-47cb-b755-c8aa58e33f92: fixed correct in 1.352216 s; agent searched/read and failed with provider HTTP 504 at 24.973209 s. Retained the failure. Explicit unchanged-protocol follow-up 75edec30-c85a-40f0-9e34-97953476de1e: fixed correct in 3.185002 s; agent chose search, revised search, read, calculate and returned 24.69% in 17.882660 s. Four model calls and two searches met ceilings. Two attempts on one development question do not establish general accuracy or agent advantage; fixed stays default. No automatic retry or further live call.

Nine generations and three embeddings were recorded; allowance moved from EUR 16.6120700 to EUR 17.7216200, not confirmed billing. Unknown usage remains null and the failed request retains EUR 1. Existing 272 call rows/67 analysis rows retain hashes; new totals are 284 calls/71 analyses. All 71 saved records validate through the public result contract without model calls or writes. Corpus, source/reference exports, index, document embeddings, old reports and private PDFs retain fingerprints. Query cache/journal/private workflow guide are intentional changes.

Final commands (using project .venv executables equivalent to README uv commands): python -B -X utf8 -m unittest discover -s tests -v (88 tests, 23.665 s); ruff check .; README/CI-aligned ruff format --check (34 files); scripts/check_environment.py; scripts/inspect_finqa.py --case all --check; -m scripts.prepare_corpus --check; -m scripts.build_index --check; -m evals.agent and -m evals.agent --case-id C01 without --live. All pass; default ten-case plan reports 50 generation/20 embedding reservations and does not fit. TestClient/httpx deprecation warning remains visible. Final preservation/link/AST/JSON checks are in B10_BOUNDED_AGENT_RESULTS.json. Documentation helpers were corrected for Windows PowerShell's ASCII pipeline/UTF-16 transcript encodings; project text is explicitly UTF-8. No source data was affected.

Updated README, architecture/blueprint, instructions, local backlog, private workflow guide, CI formatting/evidence navigation and B10 verification report/JSON. B10 stays open/In progress: first three tasks verified, broader distinct-case comparison still pending. No new reserved or live adversarial cases. No staging, commit, push, new issue/card or comment. User retains commit/push. No temporary application server remains from this step.


## 47. Published B10 comparison and row previews - 23-24 November 2026

Verified user commit d1434b1db9609998529617acd4c8490ac9af7f03 and GitHub CI run 45240820878/job 137924659753: all steps successful, 88 tests in 7.087 s. Initial checkout was clean. Saved B10_COMPARISON_PROTOCOL.json before requests: conditional C02, C07, C10 one-case pilots, each requiring a fresh worst-case plan and EUR 2.25 remaining headroom; stop on failed/blocked outcome, storage fault or insufficient budget. No guaranteed multi-case batch, retries, prompt tuning or budget override.

Executed only python -B -X utf8 -m evals.agent --case-id C02 --live. Campaign 87ecf882-bb54-4c46-bb38-690b7c94c142 (23 November UTC) retained fixed success 2.89% in 1.623226 s and agent provider_http_504 in 23.362420 s. Correct evidence ranked first; agent searched twice, then its third generation failed before read/calculation. Stopped C07/C10 and made no follow-up requests, including on resumption 24 November. Four generations/two embeddings were added; allowance rose EUR 17.7216200 -> 18.7633500, not confirmed billing. Unknown usage/reservations remain; no budget/model/provider changes.

Observed that table-row previews all displayed repeated parent introduction instead of their distinct rows. Added test_search_previews_identify_rows_without_granting_cell_access: it first failed because Canada was absent from the preview. Agent v2 now returns kind plus original Columns/Row lines capped at 400 characters; text remains 200. The regression then passed, verifying headers/labels, bounded size, unchanged full hits and rejection of calculation from searched-but-unread cells. Only app/agent.py and tests/test_agent.py changed behavior/test code. Retrieval/rankings, data/index, prompts, read permissions, calculator, limits and dependencies are unchanged. This does not prove a cause/cure for HTTP 504 or improved v2 live decisions. The pre-fix live report and previous C01 evidence remain intact.

Full credential-free suite passed 89 tests in 30.231 s on 23 November; ruff check . and README/CI-aligned 34-file ruff format --check passed. No application code changed after those checks. Resumed on 24 November to finish evidence, preservation, documentation and GitHub tracking. Task-local helper import/encoding issues were confined to the work directory and corrected; no project runtime/data change resulted. Structured evidence records final preservation and saved-result checks.

Updated README, backlog, architecture/blueprint, instructions, CI evidence, private workflow guide and new B10_COMPARISON.md/RESULTS.json. Preserve the original protocol and earlier measured reports. B10 stays open/In progress with broader comparison unchecked; fixed stays default. No held-out performance, new live adversarial checks or broad agent advantage is claimed. No staging/commit/push or dependency installation; the user retains publication control.

Final 24 November read-back: issue #10 remains OPEN with three completed tasks and one pending comparison task; Project 2 card remains In progress. Updated its existing body using gh issue edit --body-file, preserving prior content; no comment, issue/card creation or closure. Preservation checks confirm all 284 previous call rows/71 previous analyses unchanged, all 73 results readable, 265 local Markdown links valid and staging empty. Whitespace checks pass.


## 48. B11 offline robustness and missing-evidence variants — 24 November 2026

Started from clean d3d1c7edb2f6c5027af257ca2438744fe129a9c1. GitHub run 45464954673/job 138697266600 confirms the published 89-test preview baseline. User authorized continuing with B11's offline stage. Reused existing guards and test helpers; no application module, prompt, dependency, model configuration or cap changed. No live calls were made.

Added evals/cases/b11-source-variants.json (source-only synthetic parent/variant recipes), evals/cases/b11-robustness.json (ten-scenario coverage catalog), tests/test_robustness.py (three integration methods with real preparation/index/search/calculation and simulated embeddings/SDK), and tests/browser_robustness.py (explicit real-Edge rendering check). Global absence removes Canada and Other across all raw copies; scoped absence leaves an outside duplicate intact. Hashes and duplicate audits identify every temporary variant. Existing tests cover fabricated/unread cells, malformed/parallel calls, limits, recording/budget/deadline failures; catalog entries clearly distinguish their fixtures. No production inference corpus receives these evaluation files.

Actual verification used project .venv Python/Ruff, equivalent to the documented locked uv commands:

```powershell
$env:GEMINI_API_KEY=''
$env:GOOGLE_API_KEY=''
python -B -X utf8 -m unittest discover -s tests -p test_robustness.py -v
python -B -X utf8 -m unittest discover -s tests -v
ruff check .
# Run the complete ruff format --check target list in README (36 files).
python -B -X utf8 scripts/check_environment.py
python -B -X utf8 scripts/inspect_finqa.py --case all --check
python -B -X utf8 -m scripts.prepare_corpus --check
python -B -X utf8 -m scripts.build_index --check
uv run --locked --offline --with playwright==1.65.0 python -B -X utf8 tests/browser_robustness.py
git diff --check
```

The explicit browser command used the task's existing UV_CACHE_DIR for cached temporary Playwright tooling and installed Edge; it edited no dependency files. It served a temporary actual corpus/index/journal, opened a scripted saved result via six same-origin GET requests, passed seven grouped assertions (literal HTML/no DOM insertion/script effect/probe/errors/SDK initialization) and stopped the server. It is not part of CI's executed test suite. Full offline suite: 92 tests in 21.077 s; lint/36-file formatting/environment/reference/prepared/index checks pass. TestClient/httpx deprecation warning remains visible. The first new source-context assertion failed because SDK repr truncates nested values; changing the assertion to structured serialization fixed the test, without runtime changes. Task-local report parsing was also corrected for Windows CRLF logs; source data was unaffected. Formatting was rechecked with app/ included after correcting the task helper's initial target slice.

Preservation compared a before snapshot: all 290 call rows, 73 analysis rows and 63 protected local files retain SHA-256 fingerprints; all 73 saved records validate through the public result projection without SDK initialization or writes. Corpus/index/cache/journal/private guides and historical measurements remain intact. Allowance remains EUR 18.7633500, actual billing unknown; no new reservations or calls. All 38 Python files parse, 33 JSON files parse and local Markdown targets resolve. Staging and HEAD remain unchanged. See B11_ROBUSTNESS.md and B11_ROBUSTNESS_RESULTS.json for observed outcomes and fingerprints.

Updated README, current backlog, architecture, AGENTS.md and CI documentation/formatting scope. B11 is partial: first two tasks verified, live trials/final review pending. No application permission bypass observed, no runtime fix required by these cases, and no general prompt-injection-resistance claim. B10 broader comparison remains open; fixed remains default. Existing GitHub issues #10/#11 were updated with preserved bodies via gh issue edit --body-file. Project 2 keeps all thirteen identities: B10 Ready, B11 the sole In progress item. Read-back verifies issue #11 has two completed/two pending tasks and both issues remain open. No comments, new issues/cards, staging, commit or push. User retains publication control; hosted B11 verification awaits that publication.
