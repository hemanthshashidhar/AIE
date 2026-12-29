# Adaptive Intelligence Engine | Project tracker

**29 December 2026 · Checkpoint 21 · Workbench 0.13**

The project owner controls product decisions and spending. Codex maintains the implementation, tests and this record at each working session. Routine technical decisions and evaluation belong to Codex.

**Question** — Can a small API model answer more tasks correctly when software selectively checks its work? First measure gains with the same model. Measure stronger-model escalation separately.

## Current sprint

| ID | Work | State | Evidence or completion test |
|---|---|---|---|
| 01 | Scope and experiment design | Done | ROADMAP.md and EXPERIMENTS.md |
| 02 | Offline grading and provider adapter | Done offline | Run python -m unittest -v from the project root |
| 03 | Development pilot | Done | 30 cases in dev.json, 10 per category. Unique prompts and arithmetic keys checked |
| 03b | Offline preflight | Done offline | Token estimate, single-provider request filter and per-run attempt ceiling tested with mock HTTP |
| 03c | Baseline replay | Done offline | Five synthetic scenarios plus limits and mismatched routes. Unknown charges stop execution |
| 03d | Cost control | Done offline | Billed malformed answers preserved. Synthetic admission limit and unexpected charges tested |
| 03e | Four-arm rehearsal | Done offline | 30 development cases, 120 jobs, 160 simulated attempts. No quality claim |
| 03f | Shared failure accounting | Done offline | Timeout and missing charge retain the partial ledger and suppress scores. Billed malformed replies count as failures |
| 03g | Frozen pilot | Done offline | 90 distinct cases across 15 families. Predeclared gates in EXPERIMENTS.md |
| 03h | Evaluation | Done offline | Cluster bootstrap, execution order, call count and provider checks on synthetic records |
| 03i | Local MVP | Passed offline | Dashboard, CLI, FastAPI, arithmetic and notes. API responses simulated |
| 03j | Attempt audit | Passed offline | Synced journal, atomic manifest, interruption detection and fail-closed checks |
| 03k | Memory and retrieval | Done offline | SQLite create, recall, replacement and deletion. Wikipedia adapter tested with simulated results |
| 03l | Verification and routing | Done offline | Exact linear substitution, literal quotation validation and optional same-model draft comparison |
| 03m | Offline first run | Passed | Standard-library CLI skips package downloads. Local notes, calculator and equations tested without site packages |
| 03n | Adaptive call budget | Passed offline | 0–4 calls, last-call preservation and optional review fallback |
| 03o | Format verification | Passed offline | Validate strict JSON, simple keys, word caps and bullets. At most one repair |
| 03p | Local CSV tool | Passed offline | Filter, aggregate, group and expose matched counts without network requests |
| 03q | Small pilot and scorecard | Passed with mocks | Six cases, 24 jobs, ceiling of 36 calls. Browser handlers and CLI exercised |
| 03r | Strategy analysis | Passed with fixtures | Exclude each question from its own selection. No automatic promotion |
| 03s | Local calculation plans | Passed | Exact arithmetic, cycle checks, 500 seeded order and value checks |
| 03t | Adaptive planning | Passed with mocks | Direct, checklist, critique and one bounded revision |
| 03u | Role routing | Passed with mocks | Optional second free reviewer, shared limits and separate route pins |
| 03v | User feedback | Passed offline | Private opt-in ratings, edits, totals and deletion |
| 03w | Python output validation | Passed offline | Syntax and function structure only, no code execution |
| 03x | Offline model and strategy selector | Passed with fixtures | Compare 2–6 development runs, excluding each question across models |
| 03y | Dashboard routing preview | Passed offline | Token-protected API, budget control, fallback display and wording sensitivity |
| 03z | Journal reconciliation | Passed with mocks | Smoke and full development jobs matched against individual attempts |
| 07 | Wording transfer | Negative result | Zero of 30 rewrites met the matching threshold. No automatic selection |
| 08 | Source selection | Passed on development examples | 20 of 20 expected line sets after filtering |
| 09 | Short conversation context | Passed with mocks | Isolated, bounded tab and SDK histories |
| 10 | Local quantities | Passed offline | Conversions, lists, intervals and discounts |
| 11 | E02 paired tools | Ready for measurement | 8 of 12 answered locally. No paired live result |
| 12 | Source SDK | Passed offline | Local-only and capped mock provider paths |
| 13 | Admission and recovery | Passed offline | Offline preview, hard ceilings, journal inspection and paired validation |
| 14 | Model-selected arithmetic | Passed with mocks | Limited operations and numeric references. Intent interpretation unverified |
| 15 | Missing input and contradictory facts | Passed offline | Clarifications and conflicts before remote calls |
| 16 | Local document tools | Passed offline | Private text and Markdown, excerpts, JSON fields and source context |
| 17 | Structured replies | Passed with mocks | Array and key checks, safe fence removal, static function signatures |
| 18 | Shared request budget | Passed with mocks | Threaded tests and deferred CLI credentials |
| 19 | Second category classifier | Negative result | 4/30 correct, 1 incorrect, 25 abstentions. No promotion |
| 20 | Release verification | Passed offline | Source export, full suite, JavaScript handlers, SDK and fixture replays |
| 21 | Arithmetic boundaries | Passed offline | All 150 generated checks passed including 50 ambiguous cases |
| 22 | Task-specific prompting | Passed with mocks | Seven writing profiles, optional switch, unchanged baseline and frozen workflows |
| 23 | Interactive comparison | Passed with mocks | Raw and enhanced usage, structure regressions and numeric agreement in API and dashboard |
| 24 | Citation boundaries | Passed offline | Signs, dates, numeric context and Unicode word boundaries |
| 25 | Conversation retention and updates | Passed offline | 40 original and 32 multi-field cases. Skip unusable answers before storage |
| 26 | E03 guided prompt comparison | Passed with mocks | Pinned 21-call plan, choice scoring, usage and interruption checks, CLI and local dashboard |
| 27 | Date and rate ambiguity | Passed offline | Explicit arithmetic override and parenthesized fractional percentages |
| 28 | Literal JSON | Passed offline | Explicit values, type-sensitive comparisons, 120 fresh copy and 200 abstention controls |
| 29 | Note-backed record verification | Passed offline | 100 randomized records, exact line references, blocked missing or conflicting evidence |
| 30 | Explicit record selection | Passed offline | 300 checks of scoped extraction, verification, ambiguous inputs and flat notes |
| 04 | Metered API smoke test | Waiting | Requires an allowed API connection, credentials, a chosen endpoint and explicit spend limit. Validate billed usage for one request |
| 05 | Freeze raw baseline | Queued | Versioned cases, model and provider, settings, actual spend, tokens, latency and failures |
| 06 | First paired experiment | Queued | Compare prompt-only, fixed checking and selective checking against the baseline |

**Next session** — Read AGENTS.md and compare the checkout with GitHub main. With authorized access, prioritize the pinned free smoke check, verify the journal and confirm remaining quota before the E02 diagnostic. Otherwise measure whether ordinary passage retrieval loses record context when two records contain similar facts. Keep general JSON validation labeled as structural. Keep E03 separate from the free endpoint smoke check and verify the 21-attempt budget before any authorized measurement. Keep the held-out split untouched. Do not spend credits or save private content in fixtures.

## Results

24 December 2026 • 03m complete. 77 offline tests passed on Python 3.12. No live requests. API spend $0. No measured accuracy, savings or latency yet. A call ceiling does not enforce a monetary limit. Fixture results test the software only.

25 December 2026 • Prepared Workbench 0.2 for the initial public commit on `main`. The sandboxed run stalled at `test_memory_http`. All 74 offline tests passed on Python 3.14.10 on rerun outside the sandbox. Starlette warned about deprecated HTTPX test client support. No live inference or API spend. Item 04 remains pending endpoint access and spending approval. Next, confirm the free route and quota before the smoke benchmark.

25 December 2026 • Synced the offline launch fix and tested interactive routing. All 88 tests passed on Python 3.12. A local mock HTTP test exercised the JavaScript handlers for a failed JSON answer, a successful repair and a zero-call calculation. No external inference or spend. Live testing remains pending.

25 December 2026 • 100 offline tests passed on Python 3.12. The CSV demo and scorecard ran against the local HTTP server with a stub browser DOM. Synthetic responses validated data handling only. No live model requests or spending. Next, collect an authorized smoke result and check quota for the pilot.

25 December 2026 • Workbench 0.5. 127 tests passed on Python 3.12, including a seeded set of 500 arithmetic plans. Local HTTP and JavaScript handlers were exercised with mock models and a stub DOM. No provider requests or spend. The E01 benchmark remains unchanged. Next, verify live usage and quota when authorized. Track interactive planning separately from E01.

25 December 2026 • Workbench 0.6. All 141 offline tests passed on Python 3.12. Two simulated development runs exercised 240 jobs. A local HTTP test with Node and a stub DOM checked route previews, budget changes and invalid selection. No visual browser check. The test client emitted a deprecation warning. The text selector lost support for 27 of 30 prompts without repeated format instructions. Keep recommendations offline. Next offline research step is an independent set of natural paraphrases to test generalization. Prioritize the same-model smoke and pilot when authorized. No credits spent or live model gains measured.

27 December 2026 • Routing transfer check. All 144 offline tests passed. Zero of 30 rewrites qualified for local selection against original prompts. Retain global fallback. Next, evaluate local evidence against missing, stale and instruction-like passages. No inference or spending.

27 December 2026 • Evidence filters. 152 offline tests passed, including 20 source-set checks from 0d1e1fd. The previous retriever missed 14 exact line sets. Explicit expiry, instruction screening and identifier matching fixed those fixtures. No calls or credits consumed. Next, add short-lived opt-in conversation context with isolation and clearing tests.

27 December 2026 • Checkpoint 14. 158 offline tests passed. Opt-in context keeps the latest eight eligible exchanges in tab memory. The server selects up to four exchanges within a character budget. Node exercised real dashboard handlers over local HTTP with simulated controls, including a profile change during an outstanding request. Chromium launcher was present but the binary was missing, so layout was not tested. No paid or live inference. Next, expand exact local tools with independent numeric checks. The same-model pilot remains the priority when available.

27 December 2026 • Exact quantities. 164 offline tests passed including 500 seeded temperature and length checks. An ambiguous thousands separator was initially read as two entries. List arithmetic now abstains on that form. No model calls. Next, isolate tool effects in a separate paired diagnostic without changing E01.

27 December 2026 • E02. The paired tools runner and reconciled report passed offline tests. 170 total tests. Protocol f2c5bb8. Local coverage 8/12 with eight matching keys. No live baseline, quality improvement claim or credits spent. Next, add a small Python interface for embedding the engine with no model dependency by default.

27 December 2026 • Source-checkout Python SDK. The standard-library client, mock pinned free route, context cleanup, request limits, isolation and concurrent callers passed. 177 offline tests and the simulated dashboard passed. No model service or spending. Next, verify release behavior from a clean archive and make the local checks reproducible.

27 December 2026 • Offline quick check. 181 offline tests passed. `bash run.sh --check` requires no installed packages, accepts no live option and prints the weak router coverage alongside local results. Added LF rules for byte-stable benchmark fixtures. No provider usage. Next, review input and budget safeguards across public interfaces.

27 December 2026 • Budget admission and consent. 185 offline tests passed. Shared limits now power a no-network preview and live admission checks. Ambiguous actions, abbreviated live flags, string consent flags and hidden-input fallback were tested. No credits spent. Next, test failure accounting and improve the provider-neutral interface.

27 December 2026 • Failure accounting. 190 tests passed. The attempt reader now rejects duplicate fields, gaps and malformed logs. Known subtotals stay visible on failed runs and uncertain totals stay null. E01 development and E02 checks share the same reader. Missing or charged usage requires attention. Only synthetic failures exercised, no spend. Next, make the same-model comparison useful from the dashboard and verify the release.

27 December 2026 • E02 dashboard. 192 offline tests and the Node handler check passed. The tool report now checks a journal fingerprint before matching individual usage. Matching totals with a changed journal were rejected. No live models or spend. Next, run clean release checks and review documentation.

27 December 2026 • Bounded arithmetic tool requests. 203 offline tests plus local dashboard checks passed. The planner selects references and four permitted operations. Invalid outputs are discarded, with one optional correction. Tested 500 seeded discounts, forged numbers, unused inputs, cycles by forward reference, size limits and refusal. Model behavior was simulated. No spend. Next, validate local release and test more cases where necessary information is missing.

27 December 2026 • Checkpoint 15. 203 tests on Python 3.12 and the dashboard handler test passed from a clean export. Quick diagnostics and offline SDK used standard Python only. No live inference, published user data or credits. Browser layout unverified. Live quality, provider latency and comparative savings remain unknown.

27 December 2026 • Missing-source and local summary checks. 213 tests plus dashboard handlers passed. Tested self-contained commands, prior context, missing source, and local verbatim highlights without remote calls. Corrected a test whose CSV contained escaped newline text. No spending. Next, review ambiguous and contradictory notes before choosing one answer.

27 December 2026 • Explicit field conflicts. All 219 tests and the dashboard simulation passed. The engine now checks exact field conflicts before top-three ranking and suppresses remote lookup, raw comparison and model quotation on conflict. This covers structured local fields only. No external inference. Next, test release integration and improve deterministic validation of structured responses.

27 December 2026 • Structured response checks. 224 tests passed. Added explicit key exclusivity, array lengths, element types and local removal of a single verified JSON fence. Tested Kannada text, scientific notation, duplicate keys and booleans in integer arrays. Fixtures only. Next, assess deterministic improvements on a mixed regression set before claiming cost reductions.

27 December 2026 • Structured output replay. 226 tests passed. Synthetic replay isolated fence removal over 600 pairs with 150 fewer simulated calls and 75 additional exact strings. All 75 deliberately false values remained structurally valid. No model calls or spend. Next, support explicitly grounded field extraction where source values can be checked independently.

27 December 2026 • Source-linked field extraction. 231 tests and the dashboard simulation passed. One hundred shuffled six-field examples preserved exact values and source labels. Missing and conflicting values blocked partial output. No network or spending. Next, strengthen release checks for untrusted inputs and route accounting.

27 December 2026 • Interactive output budget. 236 offline tests and dashboard handlers passed. Configurable 32–1,024 tokens per call, default 128. Provider-reported length stops flag the affected role and prevent history reuse. Both experiments reject overrides. No live usage or credits. Next, review interaction between completion limits and retry budgets.

27 December 2026 • Second offline routing test. 240 tests passed. The alternative classifier matched four categories, missed one and abstained 25 times. It incorrectly accepted two unrelated controls. Retained offline diagnostics only. No API use or spending. Next, review failure handling in planning and format correction under limited budgets.

27 December 2026 • Concurrent budgets. 243 tests and the simulated dashboard passed. Repeated a four-client, five-attempt scenario 100 times. Each run produced two complete plans, one direct response and one budget refusal. Requests with a zero model budget bypass a waiting provider. Verified that session failure releases the request scope without retry. All responses were fixtures. Next, test explicit output constraints for generated functions.

27 December 2026 • Python function contracts. 249 tests passed offline. Static checks now include simple explicit parameter lists, async functions, literal defaults, import exclusions and common unimplemented stubs. Invalid replies received at most one revision. No generated code ran. Next, finish cross-component release checks, including provider errors and chat isolation.

27 December 2026 • Quotation context. 253 tests plus the local dashboard handler check passed. An initial single-response fixture lacked the two-call reservation for quotation selection. Retested with the correct budget, including Unicode offsets, omitted negation, ambiguous spans and a mock Wikipedia response. No live model calls. Next, improve private document intake and test cleanup.

27 December 2026 • Text documents. 257 tests and the local simulated dashboard passed. Confirmed that the dashboard sends only the question and document to loopback, that public request options cannot activate external calls on this path and that validation errors omit submitted text. No real inference. Next, verify the complete checkpoint and revisit false refusals in the tool boundary.

27 December 2026 • Deferred connection. 260 offline tests passed. Local CLI tasks avoided model discovery, HTTP client creation and key access. The mock remote session was reused for revision and closed after one question. Remote notices use standard error for parseable JSON. No external inference or credits. Next, validate release and benchmark boundaries.

27 December 2026 • Manifest validation. 261 tests passed. Reject incomplete status, wrong decoding settings, malformed usage and inconsistent stored totals. E01 held-out report validation used placeholder families only and now includes per-arm usage. Questions, thresholds and grading policies were unchanged. No model access. Next, record a clean release checkpoint.

27 December 2026 • Checkpoint 16. Workbench 0.9 exported from a clean Git tree. All 261 tests passed, followed by offline checks, 600 structured response replays, category transfer, dashboard handlers and CLI examples. Starlette warned about the HTTPX test client. Full browser layout and live OpenRouter performance remain unverified. No public reports containing user data. No model usage, billing or spending. The routing diagnostics remain advisory.

## Update rule

After each work session, record the date, changed IDs, tests, spend, unresolved blockers and one next action. Attach measured results to EXPERIMENTS.md with the relevant Git revision. Only mark work done when its completion test passes. Maintain this tracker in the repository. GitHub main is the canonical release history.

27 December 2026 • Context evaluation. 267 tests passed offline. Newest explicit field declarations now take priority for current-value questions. Stale selections fell from eight to zero on eight update cases. Historical requests retained both exchanges. The 40-case check is now part of verify.sh. No inference or spending. Next, check model-adapter verification and caller-controlled context deletion.

27 December 2026 • Conversation undo. 268 offline tests plus local HTTP handlers passed. Verified that removing the last remembered exchange makes no request, preserves prior history and excludes the removed turn from the next prompt. Next, evaluate reliable output handling for malformed and incomplete adapter responses.

28 December 2026 • Checkpoint 17. Restored the workspace and checked main at e297e97. Provider failures now preserve valid usage fields independently, reject ambiguous duplicate fields and discard partial errors. No automatic retries. 273 offline tests and the local dashboard simulation passed from a clean export. No credits or live model calls. Next, prioritize the pinned same-model smoke check and E02 when authorized. Keep automatic learned routing disabled.

28 December 2026 • Checkpoint 18. Items 21–24. Verified a clean export through 0b54d1b with 297 tests, local dashboard simulation and offline diagnostics. Fixed ambiguous rate handling after 27 incorrect answers and 75 misses in the reference set. Added seven optional writing hints, separate comparison metrics and safer quote handling. No external inference or spending. Full browser layout and hint effectiveness remain unmeasured. Next, test multi-field updates and retention of unusable answers in short conversation context.

28 December 2026 • Checkpoint 19. Items 25–27, code through 5bbb82b. Clean export passed 320 offline tests, Node dashboard handlers on loopback, CLI examples and all bundled diagnostics. The 24 stale multi-field selections and eight missing selections were eliminated in the 32-case development set. E03 was exercised only with mock replies. No inference, API charges or private sessions. Starlette still warns about the HTTPX test client. Browser layout and live quality remain unmeasured. Next offline action, investigate value-level grounding separately from structural validity. No automatic model promotion.

29 December 2026 • Checkpoint 20. Items 28–29 through edaa541. The original structural replay still accepted 75 incorrect values. Literal JSON now handles the explicit copy subset locally. Added typed raw comparisons, a separate abstention suite and note-backed corrections with line references. Fixed the offline CLI skipping literal routing. Clean export passed 333 tests and the dashboard handler simulation. Starlette issued its HTTPX test client warning. No browser layout check, external inference or spending. Next offline task, measure ambiguity when notes contain multiple records. Keep grouped extraction disabled pending evidence.

29 December 2026 • Checkpoint 21. Item 30 through f294773. Reproduced and fixed cross-record field mixing on marked notes. The release export passed 338 offline tests, the 300-case diagnostic and simulated dashboard handlers. No external model calls or spend. Starlette warns about the HTTPX test client. Full browser layout remains unchecked. Plain notes still count as a single record. Next offline task, evaluate whether record identity should accompany general search snippets.
