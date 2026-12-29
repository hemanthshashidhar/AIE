# AIE • Adaptive Intelligence Engine

AIE combines an optional remote language model with local tools, a request budget and answer checks. It runs on a CPU laptop without downloading model weights. Workbench 0.13 is a research prototype. The local tests exercise the implementation. They do not establish that AIE improves a live model.

[Tracker](AIE_Tracker.md) · [Roadmap](ROADMAP.md) · [Experiment register](EXPERIMENTS.md)

| Goal | From the repository root |
|---|---|
| Check the installation without network access | `bash run.sh --check` |
| Try local arithmetic | `bash run.sh --offline --ask '12.5% off 800'` |
| Launch the dashboard | `bash run.sh` installs dependencies on first use |
| Estimate the pilot's request ceiling offline | `bash run.sh --check --plan pilot` |
| Test E02 local coverage | `python3 -S tool_trial.py` |
| Verify E03 prompt isolation | `python3 -S hint_design.py` |
| Embed in another Python application | [Python client](#python-client) |

Use a trusted personal computer. The dashboard listens on loopback. Model calls require live mode. Wikipedia lookup is a separate optional network action. Never share keys, private records or run logs.

## Install or update

Clone once with Git, then open the repository.

    git clone https://github.com/hemanthshashidhar/AIE.git
    cd AIE

For subsequent releases, run `git pull --ff-only` from the checkout on main. Stop any old dashboard process and restart it after updating. Local memory and run logs are ignored by Git.

## Quick offline check

Run `bash run.sh --check` or `python -S doctor.py` from this directory. This path skips installation, model discovery, requests and credentials. Add `--json` for automation. It checks five local tasks, frozen source selection and E02 decisions. Low routing coverage is displayed separately because it is an experimental finding. To run the full test suite with dependencies installed, use `python -m unittest -v`. The optional Node handler test is `python dashboard_check.py`. For a complete release check in a trusted checkout with the Python dependencies and Node 18+ already installed, use `bash verify.sh`. It unsets the provider key before testing and uses only fixture responses and local HTTP.

## Python client

From a source checkout on Python 3.11+, use the built-in tools without a server, model or third-party packages.

```python
from aie_sdk import Client

client = Client()
print(client.ask("convert 5 miles to km")["answer"])  # 8.04672 km
print(client.ask("median of 3, 11, 8")["answer"])     # 8
client.close()
```

For a remote application, `aie_sdk.openrouter` is a context manager with required keyword arguments `api_key`, `model`, `provider` and `max_requests`. Supply credentials from a private local secret source. Only explicit free routes are supported. The session limit is 1–12 requests. Use `max_calls=0` on a question to disable inference. The factory closes its HTTP client on exit. It writes usage records under runs/ and never saves chat history to disk. Remote use consumes provider quota.

Each client is independent and serializes its own requests. Optional `remember=True` enables in-memory follow-ups. Use one client per conversation and call `clear()` to drop context. Notes require explicit `share=True` for model quotation. A caller can inject a trusted adapter implementing `FreeSession`. The caller owns that adapter, including enforcement of billing limits and privacy. Keep the source checkout on the Python import path. No package has been published.

## Offline model comparison

With the project's dependencies installed, check each completed smoke, pilot or development run against its sibling .jsonl journal before interpreting it.

    python reconcile.py runs/NAME.json

This checks sequential started/ok pairs, zero recorded charges, per-job tokens, the planned jobs and the saved summary. It does not verify provider invoices, authenticity or answer correctness. Keep both files private. Investigate mismatches before another request.

Open **04 / Compare models and strategies** or use the CLI with two to six complete development runs from different models.

    python router.py runs/A.json runs/B.json --max-calls 1 --question "What is 25% of 80?"

The preview only recommends a route. The comparison reads manifests alone, so run the journal checks separately. Use the same mode for all files. Synthetic data exercises the software only. Pilot and held-out data are excluded. The one-call ceiling allows raw and prompt. Two calls also permit fixed and selective revision.

For each of 30 questions, exclude all results for that question across all models. Rank routes by correct count, then fewer failures, calls and tokens, then model name and declared strategy order. Compare a global choice trained on the other 29 questions with a choice trained on up to five similar questions. Similarity uses Jaccard overlap of lowercased words and adjacent pairs with numbers normalized. Require at least three shared features and 0.12 similarity per neighbor. Fewer than three neighbors triggers the global choice. Preview uses all 30 training examples and is separate from evaluation.

The dashboard shows how many questions still have enough neighbors after stripping the repeated output instructions from both sides. This measures sensitivity to phrasing. The recorded answers and prompts sent to models never change. Timing excludes the local selector. These small, template-heavy comparisons cannot justify live promotion.

## Comparing an answer

Enable **Compare with raw model** or pass `compare=True` to the client. The raw call uses the same selected conversation context when eligible. It consumes one slot inside the existing call limit and can reduce the budget available for planning or repair. Both responses and their individual call and token totals appear in the dashboard. CLI and API results include a `comparison` object only when a pair was collected.

- Calculator, interval, list and discount results support exact comparison with a single decimal or fraction. Agreement does not check task interpretation. Prose, units and approximations outside the accepted syntax receive no verdict.
- JSON, bullet, word and Python rules check structure only. The comparison records both passes, both failures and either direction of change. A wrong value can pass. Generated Python is never run.
- Truncation suppresses automatic grading. Open-ended answers require independent review. Interactive pairs are diagnostics. Use controlled benchmarks for performance claims.

### Writing guidance

Requests beginning with a supported debugging, comparison, rewriting, summary, planning, explanation or research instruction can receive a short writing hint. The trace and `prompt_profile` identify the selected style. The hint costs input tokens and adds no calls. It does not modify baseline, planner, critic, judge, structured JSON, Python, source selection or math protocols. The feature does not activate research tools.

For a prompt-only ablation, use a fresh context, the same endpoint, `mode="direct"` and `max_calls=1`. Compare the default with `task_hints=False` in Python or the API. The dashboard checkbox and CLI `--no-task-hints` with `--ask` control the same setting. No live quality gain has been established.

## Planning and verification

Try **Plan a budget** in the dashboard or run the offline example below. The lines can be out of order.

    bash run.sh --offline --ask 'calc: balance = income - rent - food; income = 25000; rent = 8000; food = 20% of income'

This returns 12000 for balance. The planner resolves dependencies, uses exact fractions and reverses arithmetic operations as a consistency check. Names are case-sensitive. Use up to 12 assignments with plain numbers, parentheses, +, -, *, / and percentage-of syntax. Cycles, missing inputs, invalid expressions and division by zero stop the whole calculation. The calculation route bypasses external requests, including raw comparison. A CSV attachment takes precedence. Consistency checks cannot establish that the equations capture your intent.

### Model-assisted planning

    bash run.sh --live --mode adaptive --max-calls 4 --ask 'Compare two database designs then recommend one under a tight budget.'

The interactive controller applies the following rules.

1. Local calculations, attached data, selected evidence and explicit output checks have priority. The two-draft checkbox requests an alternative to planning when three calls are available.
2. Adaptive mode plans a general question when it finds at least two signals among analysis language, linked tasks, multiple list items, long input and constraints. Use direct to skip this heuristic or plan to request a checklist even for simpler questions. The API field is mode. The CLI flags apply to an individual --ask invocation. Use the dashboard selector for browser requests.
3. Planning requires two calls, one for a checklist of 2–4 deliverables and one for the answer. Malformed checklists are discarded. No checklist can invoke tools. If four calls remain at the start, a critic can approve the answer or request a single revision. Unusable reviews leave the draft unchanged. With fewer than two calls the controller skips planning. A raw comparison uses a call first when the budget permits.
4. By default all roles share the configured model. To opt into a second free model, pass --model and --reviewer with two distinct current IDs ending in :free. Critic and alternative roles can send the request and, for critique, the draft to a different provider. Both roles share the same session limit, rate pacing and price guard. A provider filter applies to both. Route changes, unmetered responses and paid charges stop the session. Separate reviewer models are disabled during benchmark runs.

The dashboard shows the checklist, selected route and role usage. A checklist is model output. Neither reviewer approval nor agreement guarantees accuracy. Generated plans do not run arbitrary programs.

### Python checks

Requests such as “Write a Python function named total to sum a list” trigger a local syntax and top-level function check. The checker accepts a single code block or bare Python and rejects some common stubs. For an explicit signature such as `scale(x, factor=2)`, it compares parameter names, order, kinds and simple literal defaults. It can also require async def or reject import statements when explicitly requested. It skips signature comparison for complex defaults, nested parentheses or unsupported declarations. It does not check type annotations. If a call remains after an invalid answer, one targeted repair is allowed. An explicit JSON, word or bullet contract takes priority. Code is never executed. A passing result does not imply safe or correct behavior.

### Feedback

Helpful and Needs work are optional. Voting stores only a random ID, route, model call and token counts, and rating in private/feedback.sqlite. The latest vote for each result replaces its predecessor. Only the last 128 result IDs in the current process accept new votes. Local feedback shows totals across all profiles and lets you erase them. No rating is used for automatic training or to change live routing. Shared devices are not isolated across users.

## Local data questions

Launch with `bash run.sh` and select **Compare stipends** to try a fictional four-row dataset. Or attach a UTF-8, comma-separated file and ask a question. Attached tables take priority over all other routes, including on errors. Neither the file nor the question goes to a model or web search. The dashboard sends the file to the local server for that request only.

    bash run.sh --offline --csv offers.csv --ask 'average stipend by city where stipend >= 20000'

- Try `list columns`, `count rows`, `median stipend`, `sum amount by team` or `max score where batch = B`.
- Use one aggregate, one optional grouping column, then one optional filter. Column names are case-insensitive. Group labels preserve case. Equality and inequality (= and !=) compare trimmed text without case. Greater and less comparisons are numeric.
- The dashboard accepts up to 400 KB. The offline CLI accepts up to 400,000 characters. Maximum 10,000 data rows, 64 distinct headers and 100 result groups. Avoid column names containing the keywords “by” or “where”.
- Count on a named column skips empty cells. Numeric operations reject blanks, currency symbols, thousands separators and formula text. Use plain decimals with up to 28 whole and 12 fractional digits. Averages may round to six decimal places.

## Pilot and scorecard

The optional pilot runs two development cases per category across raw, instructed, fixed revision and selective revision. Expect 24 jobs and up to 36 remote requests against your free quota. Check quota and run the single-case smoke check before trying the pilot. The pilot tests E01 text strategies only. It does not evaluate CSV, memory or the interactive controller.

    bash run.sh --live --benchmark pilot
    bash run.sh --report runs/NAME.json

Replace NAME with the ID printed at completion, or open the JSON file in the dashboard scorecard. Analysis runs locally. It checks route, dataset, job order, completeness and usage, then recomputes the comparison from rows. The scorecard displays counts, calls, tokens, median and p95 elapsed seconds, and wins and losses against raw. The CLI also lists the affected case IDs. Times include any client pacing. Files are self-reported and unauthenticated.

A complete 30-case development run additionally supplies a leave-one-out analysis. For each question the system chooses a strategy using only the other nine questions in its known category. It compares this with selecting one strategy from the other 29 questions. Ranking prefers more correct answers, then fewer calls, fewer tokens and finally the declared arm order. This assumes known category labels and does not measure a classifier. The scores do not change live behavior. Pilot results do not train a policy. The scorecard rejects held-out data, which has its own analysis command.

## Interactive controls

The dashboard and POST /ask accept a model-call budget of 0 through 4 per question. The API parameter is `max_calls`. The session ceiling still applies. Set 0 to skip inference. Wikipedia has its own opt-in switch. For completely offline use, use the offline CLI below.

    bash run.sh --live --max-calls 2 --ask 'Describe Bengaluru. Return JSON with keys city and state.'

For general model questions, explicit format instructions trigger deterministic validation. The checker recognizes strict JSON, simple top-level key lists, exact single-line bullet counts and maximum whitespace-separated word counts. A failed check permits one targeted revision if budget remains. Inspect `format_valid` before parsing. A false value indicates that the returned draft still fails a detected check. The field is omitted when that checker was not used. Format checks do not establish factual correctness or validate a full JSON Schema.

Local calculations and passage retrieval retain priority. Optional raw comparison consumes one call but never takes the last call needed to generate a general answer. Two-draft review needs three available calls. Checked quotations reserve two. The dashboard displays the route and actual calls against the available limit. These interactive controls leave the frozen E01 protocol unchanged.

## First run without internet • Python 3.11+

From the AIE directory, run one of these commands.

    bash run.sh --offline --ask 'Solve 3(x + 4) = 2x + 19'
    python3 -S offline.py --ask 'How many tickets?' --notes tickets.txt

The second example uses your own UTF-8 text file. Use --ask - to read a question from stdin or add --recall default to search a saved local profile. The offline CLI bypasses pip and the virtual environment. It supports arithmetic, linear equations and local retrieval. It rejects network flags. The browser dashboard still requires the dependencies below.

## Quick start • local MVP

Open a terminal in the repository. On Linux or macOS with Python 3.11+ and venv, run

    bash run.sh

First launch uses pip to install dependencies into .venv. Later starts reuse the environment. Visit http://127.0.0.1:8765 if the browser does not open. Use the percentage and note examples. Stop with Ctrl+C. This build is for a trusted personal computer. Never expose the server publicly.

To use OpenRouter, choose one of these commands. Enter the key in your terminal only when prompted. You can also provide OPENROUTER_API_KEY via your own environment. Never put a key into the dashboard, repository or chat.

    bash run.sh --live
    bash run.sh --live --benchmark smoke

The first launches the interactive dashboard with an optional raw comparison. The second sends a single development case through four strategies with up to six free requests. It writes redacted records in runs/ and exits. No paid model fallback. Free requests use account quota. Availability and zero-price routing must be verified with your account. Use a dedicated restricted key. If authentication, rate limits or route changes stop the run, check logs before retrying.

By default the first free text model ordered by instruction label and name is used. To specify a route, add --model 'vendor/model:free' --provider 'provider-slug' with valid current IDs. Interactive responses default to 128 output tokens per call. Choose 32–1,024 with `--output-tokens` in live mode or `output_tokens` in the SDK factory. Larger ceilings can consume more quota and increase latency. E01, E02 and E03 remain fixed at 128. A provider-reported length stop triggers a warning and excludes the exchange from chat context. No automatic continuation is attempted. Inputs are sent to the selected remote provider in live mode. Keep private data out of questions. Note excerpts are sent only if enabled. No model text is executed. The comparison checkbox sends the original question even for calculator tasks.

The local engine supports exact decimal calculations, one-variable linear equations and ranked passages. It has no general web crawler, arbitrary code execution or automatic training.

### Examples and limits

- Try `Solve 3(x + 4) = 2x + 19`. The solver substitutes the result back into both sides using exact fractions. Integer coefficients, x, parentheses and constant divisors are supported. More complicated syntax may fall through to another route.
- Open Local memory and save a key like `editor` and value like `VS Code`. Enable profile search and ask “my editor?”. Save the same key to replace it. Choose Forget to delete it. The SQLite file lives in private/notes.sqlite. Profiles group records, they do not authenticate users. Use a trusted single-user machine. Conversation turns are never written to the profile database. Entries are never automatically appended to remote prompts.
- Paste plain text into Reference notes. Ranked overlapping snippets keep source line numbers. If you explicitly enable excerpt sharing, the model may select a literal quote. AIE checks source bounds and exact text, tries once more on invalid JSON or a bad citation, then falls back to source passages. This checks provenance only. Memory matches stay local.
- Enable Wikipedia search or run `bash run.sh --wiki --ask 'Ada Lovelace'`. This sends up to 240 characters of the question to English Wikipedia even without OpenRouter. Local math skips lookup. Search uses a fixed endpoint, shows source links and does not follow retrieved instructions. It is not a real-time news service.
- With a live model, choose Compare two drafts or use `bash run.sh --live --review --ask 'Explain a stable sort'`. Two differently prompted drafts use the same model. When they differ a third call selects A, B or abstains. This is experimental, costs quota and cannot independently establish truth. Local tools and evidence take priority. Raw comparison sends an extra request including the original question.
- E01 is frozen. The new tools are interactive features and have no measured E01 improvement. Remote integrations were tested with simulated responses only. Local retrieval returns source lines. Dashboard format checks are limited and do not establish factual accuracy. The interactive calculator is separate from the frozen E01 experiment. E01 compares raw, instructed, fixed revision and selective revision under the same provider.

## Evaluation and recovery

    bash run.sh --ask '17.5% of 847293 × 36'
    .venv/bin/python -m unittest
    .venv/bin/python experiment.py

For the larger live experiments pass --live --benchmark development or --live --benchmark heldout plus explicit --model and --provider. The upper bounds are 180 and 540 requests respectively. Verify quota before starting. Never fit policies on held-out responses. Only the completed held-out run can feed the analysis described below. A zero-cost comparison cannot establish financial savings.

Inspect an attempt log with bash run.sh --audit runs/NAME.jsonl. A start without a terminal event means the request may have reached the provider. Check account usage before starting a new run. The companion .json manifest is atomically replaced after each completed job. Interrupted runs remain incomplete and are excluded from analysis. There is no automatic replay or resume. Reconcile uncertain charges manually. Do not publish logs. A private local run directory is recommended.

## Architecture

The CLI, dashboard and SDK call `engine.solve`. The engine gives attached tables and explicit calculations priority. It can retrieve local evidence or use an optional model to produce, inspect and revise one answer. Provider requests pass through a capped session. Text from the model never goes to a shell or Python interpreter for execution.

SQLite stores user-entered memory and opt-in feedback locally. Separate JSON files hold experiment metadata, grades and usage. The frozen E01 evaluation uses its own policies, while E02 measures the arithmetic tools in isolation. The offline selector struggled on paraphrases and does not control live routing.

## Research starting points

- [Adaptive test-time compute](https://arxiv.org/abs/2408.03314) motivates comparing policies at matched budgets.
- [Self-correction limitations](https://arxiv.org/abs/2310.01798) motivates independent checks.
- [MaAS](https://arxiv.org/abs/2502.04180) is relevant prior work for per-query workflow selection.
- [AI Agents That Matter](https://arxiv.org/abs/2407.01502) motivates including cost and reproducibility.
- [OpenRouter usage accounting](https://openrouter.ai/docs/cookbook/administration/usage-accounting) is the integration reference for metering.

## Token-cost dry run

    python aie.py --estimate 500 1 2

The three example inputs are assumed input tokens per request and fictional input and output prices in USD per million tokens. At 30 cases and 128 output tokens per case the example is $0.02268. This excludes tool charges, fixed fees and other pricing adjustments. It is neither a quote nor a spend cap.

The adapter requires a provider slug and one shared CallLimit for all requests in a run. Its counter limits attempted POST calls within a single process, including failed calls. Disable transport retries. No live usage is authorized. A future runner must independently enforce a spending limit and confirm the returned provider and model.

## Offline baseline replay

    python replay.py complete
    python replay.py missing
    python replay.py timeout
    python replay.py limited
    python replay.py malformed
    python replay.py complete --limit 1

Each example injects synthetic responses through HTTPX MockTransport for the first three development cases. A wrong answer counts separately from a request failure. The missing-cost, timeout and HTTP 429 scenarios stop after two attempts. A null total indicates unknown billing. A known zero charge is valid. A malformed answer with a valid cost counts as failed and retains the charge. The known subtotal only covers attempted cases. The case digest identifies the input set.

All amounts in replay reports are fictional. The adapter now retains valid charges on malformed answers. Use --cap 0.001 to try a simulated USD ceiling. The serial runner reserves 0.001 per attempt and stops on an unexpectedly high charge. Real prices and token ceilings still require independent validation. Timing the mock transport cannot establish model latency. Replay commands never enable live inference.

## E01 development rehearsal

    python paired.py
    python experiment.py

The first command lists case IDs and randomized arm order. The second feeds constant dummy answers through the real adapter using mock HTTP only. It checks accounting, scheduling and grading. Reported outcomes and costs describe the fixtures only. No live switch or credentials are required.

Raw receives the original prompt. The other three arms share an instruction prefix. Fixed always asks for one revision. Selective revises only when a check detects a problem. Checks cover decimal syntax, a narrow percentage expression, some whitespace violations and source substring presence. Passing does not establish factual correctness. The fixed versus selective comparison isolates the decision to request a revision.

Both replay and paired simulation share attempt handling. The CLI prints a redacted JSON ledger. Stopped runs have no summary and return a nonzero exit status. The ledger is in memory until emitted, so it cannot survive a process crash. Verify routing and pricing independently before enabling live inference.

## Frozen pilot and analysis

The E01 v1 dataset has 90 cases across 15 template families, distinct from development prompts. It is intentionally transparent. Never load its keys into a policy or use its outputs to tune the current experiment. These are author-generated questions, so independent replication on a fresh benchmark is required. The narrow percentage checker may not cover new math families. Report coverage after the experiment without changing the frozen policy.

For a completed observed run, use python analysis_e01.py runs/manifest.json. The manifest needs mode "observed", seed 24, the cases_sha256 from paired.plan on the parsed frozen cases, pinned model and provider, and rows in planned order. Each row needs id, arm, model, provider, calls, result (correct, wrong or failed), decimal USD cost as a string, and total elapsed seconds as a number. Sum both attempts for repaired jobs. Unknown charges invalidate the run. The CLI checks consistency but cannot authenticate how a manifest was produced.

No observed manifest exists. Analysis unit tests use placeholder IDs and fictional observations only. The predeclared gates in EXPERIMENTS.md govern interpretation.

## Evidence controls

Prefix a reference note line with `[archived]` to omit it, or `[until 2027-01-15]` to include it through that date on the local computer. Invalid expiry dates are omitted. AIE reports counts for these and for instruction-like passages it skips. Untagged notes can still be outdated.

Local search requires identifiers such as F4, room 7 or team B to match within a returned snippet. Ask about one identifier at a time. This conservative filter can miss relevant passages phrased differently. A small rule set also screens common override instructions in notes and Wikipedia excerpts. It cannot identify every harmful or misleading passage. Keep excerpt sharing off for private documents. Run `python -S evidence_eval.py` to reproduce the source selection checks.

## Follow-up questions

Enable **Remember general model exchanges in this tab** in live mode to keep up to eight completed general exchanges in browser memory. The local API accepts these as an explicit list of question and answer pairs under `turns`. The API keeps no conversation state. It reserves matching current fields when requested, then prioritizes recent exchanges and shared keywords, up to four complete pairs and 2,400 serialized characters. If the latest exchange cannot fit, AIE asks you to restate it before making a model call.

Questions like “What are my current venue and launch day?” prioritize the newest user declarations such as `venue: Hall A` and `launch day = Friday`. Use up to three names separated by commas or “and” after current, latest or updated. Historical questions use ordinary selection. The rule does not edit history, interpret arbitrary corrections or remove unrelated mentions.

Failed output checks, truncation and exchanges that cannot fit alone in the context limit prevent automatic retention. The current answer stays visible. Check the warning and restate any essential detail before referring to it. Run `python -S context_eval.py` and `python -S context_updates.py` to reproduce the selection checks.

The model, optional reviewer and raw comparison receive the selected context. That increases prompt tokens and may share information with another provider. No local note, memory search, Wikipedia or CSV result enters the conversation list. Changing profiles, clearing the form, navigating away or switching the option off discards the list. This does not revoke data already sent to a provider. Earlier messages are untrusted and may still influence a model.

For a local UI behavior check run `python dashboard_check.py` with Node 18+ and the usual Python dependencies. This runs the dashboard handlers against a loopback model fixture with simulated page controls. Visual layout requires a browser.

## Local quantities

Direct calculations use exact decimal operations and fall back to bounded fractions for expressions such as `2/3` and `(1/3)*3`. For a fractional percent, type `.5% of 50` or `(1/2)% of 50`. A rate immediately after division is ambiguous. Type `1 / (2% of 50)` to divide by the percentage result. Bare dates with a four-digit year such as `2026/12/28` can trigger clarification. Prefix the expression with `Calculate` to request arithmetic. Run `python3 -S arithmetic_eval.py` for the offline checks.

Try `bash run.sh --offline --ask 'convert 5 miles to km'`, `median of 4, 9, 10, 20`, `15% off 249.50` or `minutes from 23:50 to 00:12 next day`. Overnight intervals require an explicit next day. Times assume a constant offset. Use plain numbers without thousands separators. List operations accept 2–40 values. Conversion supports common length, mass, duration, volume and temperature units. Nonterminating values are displayed as fractions. Unrecognized requests fall through to the normal controller.

## E02 paired tools diagnostic

Run `python tool_trial.py` for the offline check. It reports local attempts, local errors and fallback IDs. It cannot measure a model's accuracy. The twelve questions and rules were frozen in f2c5bb8. E02 is separate from E01.

Only on an authorized connected setup with a free endpoint, quota and credentials configured locally, use `bash run.sh --live --benchmark tools --model MODEL_ID:free --provider PROVIDER` with the actual model and provider identifiers. This explicitly requests twelve remote completions, including one baseline for every locally solvable question. No extra requests are made for the tool arm. The session stops on failure. There is no automatic retry.

Recompute the report locally with `python tool_trial.py runs/NAME.json`. Keep the matching private .jsonl journal alongside the manifest. The reader checks the route, job order, frozen cases, local decisions, tokens and zero recorded charges. It cannot authenticate edited files or independently regrade discarded model text. Use the implementation from the run if local decisions have changed. The actual call count includes all twelve baselines. Projected counts describe using the local tool first and sending only fallback questions to the model. Neither projection establishes financial savings.

## E03 writing guidance diagnostic

Run `python3 -S hint_design.py` and `bash run.sh --check --plan hints --request-cap 21` offline. The first verifies the question and prompt fingerprints. The second checks the request budget. Seven multiple-choice questions each receive a raw, standard and task-guided prompt. Each arm gets one independent answer. The benchmark preserves fixed order, settings and prompts and records a choice label or failure category, without saving the model's text.

For a separately authorized measurement only, the live CLI uses `--live --benchmark hints --model MODEL_ID:free --provider PROVIDER --request-cap 21`. This requires 21 remote requests to finish. It stops on a failed request, unconfirmed cost, charge or route mismatch. The reported provider must match the requested identifier ignoring case. An alias can cause a conservative stop. There is no automatic retry.

Use `python3 -S hint_trial.py runs/NAME.json` with its adjacent .jsonl journal or select both in **05 / Same-model experiments**. The reader checks job order, route, settings, usage and journal fingerprint before scoring. The scores compare guided against standard and both against raw. Inspect regressions even when totals tie. A label cannot establish the quality of a free-form answer. These diagnostics cannot authenticate manually edited records.

## Preview a benchmark

Use `bash run.sh --check --plan pilot --request-cap 30` for an offline preview. It exits with status 1 because a complete pilot may require 36 attempts. Replace pilot with smoke, tools, hints, development or heldout. A preview reads no credentials, sends no requests and cannot check account quota. Use the same optional `--request-cap` on a live benchmark to refuse it before connecting if its worst case exceeds your limit. Caps count model attempts, not currency. Only full option names are accepted. HTTP clients must send actual JSON booleans for sharing, search and comparison options.

For an interrupted or unusual run, `python -S ledger.py runs/NAME.jsonl` reads the journal offline. It reports known cost and tokens separately from totals. A missing value or an outstanding request leaves the corresponding total null. The journal CLI and `--audit` exit with 0 for a complete free log, 1 for unresolved, failed, charged or incomplete usage and 2 for unreadable or malformed input. A successful log cannot establish whether the planned benchmark finished. Reconcile the matching manifest before interpreting scores.

To view the E02 comparison in the local dashboard, open **05 / Same-model experiments** and select the original .json and .jsonl files together. The manifest records a SHA-256 fingerprint of the journal. Both CLI and dashboard reject mismatched logs, even if their totals agree. Older E02 files without a fingerprint require their original reader at revision 837675c. The fingerprint detects accidental mismatches. It does not establish authenticity. The dashboard passes the selected contents to the local server for in-memory analysis and does not accept filesystem paths.

## Math word problems

In the live dashboard choose **Math word problem** or use `mode="math"` with the SDK. For example, ask “I bought 3 packs of 8 pens each. How many pens?” Built-in local tools still run first. If they cannot answer, the model can request up to six arithmetic steps. The only allowed operations are addition, subtraction, multiplication and division. Each step references the current question's numbers or an earlier step. AIE calculates with exact fractions and displays the input mapping and chosen steps.

Use 2–8 unsigned decimal numbers, without thousands separators. Attach % directly to a percentage. The tool converts it to a fraction. Avoid dates, negative amounts, implicit quantities and extraneous numbers. Unsupported input or an invalid plan produces a request for clarification. An invalid plan can trigger at most one further planning request within the call budget. Choosing this mode excludes earlier chat exchanges. The raw comparison, if enabled, can still consume a separate call. The model may misinterpret the story or units. Inspect the steps. This experimental mode is separate from E01 and E02.

## Missing input and local highlights

Short instructions such as “summarize this” or “compare these two” can trigger a clarification if no text or usable earlier exchange is available. This is a narrow English pattern check. Include the material directly when the request is more complex.

With Reference notes present, select **Select local highlights** or use `bash run.sh --offline --notes notes.txt --ask 'Summarize these notes'`. AIE skips archived, expired and instruction-like lines, removes duplicate sentences and prefers new content terms. It returns up to four original excerpts with their line numbers in document order. Very long sentences are skipped. The 1,200-character content budget can omit important facts or disagreements. This route ignores remote comparison, search, stored memory and quote sharing.

When local notes contain different values for a named field, ask directly, such as “What is the venue?” with lines `venue: Hall` and `venue = Library`. AIE checks matching fields across current note lines up to 700 characters and recalled profile entries before taking the top three passages. It shows up to four conflicting values with sources, asks which is current and skips provider calls. Values are compared as literal text. This narrow check cannot detect contradictions in arbitrary prose.

## Structured JSON responses

Try “Return JSON with exactly these keys: city and country.” or “Return a JSON array of exactly 3 integers.” The array checker supports strings, numbers, integers, booleans, objects and arrays. The full array length and outer element types are checked. Inner object fields are outside this check. Plain required keys allow extras unless the request says only or exactly. A single enclosing Markdown fence is removed locally only when its entire contents pass the detected checks. Surrounding prose, duplicate fields and wrong types still fail. Inspect the response's format_valid flag before parsing. A passing check verifies structure only.

## Copy explicit values to JSON

Try **Copy values to JSON** or run either example offline.

    bash run.sh --offline --ask 'City is Mysuru. Ticket is "007". Count is 2. Return JSON with only keys city, ticket and count.'
    bash run.sh --offline --ask 'In order, use 9 followed by 2. Return a JSON array of 2 integers.'

The Literal JSON route copies 1–12 simple declarations or ordered values. Object keys must exactly cover the declarations, ignoring case. Use bare integers of up to 15 digits or single words. Quote multiword strings, keywords and identifiers such as "007". Typed arrays support strings or integers. Input must fit the supported grammar. Extra operations, ambiguity, attached sources, profile lookup, web lookup and math mode bypass this shortcut. Other routes may use a model in live mode. Check the route before relying on the result.

The copy itself uses zero model calls. Explicit raw comparison can still send the question to a provider. The comparison checks key sets, types, array order and values and reports differing field names or zero-based positions. It checks correspondence to the supplied values only.

## Select one record from notes

Choose **Select a record** in the dashboard or paste the following in Reference notes.

    [record A]
    City: Bengaluru
    Ticket: 008

    [record B]
    City: Mysuru
    Ticket: 007

Ask `fields[B]: city, ticket` to extract just B. Ask `verify JSON[B]: {"city":"Mysuru","ticket":"008"}` to check the ticket. The corrected ticket is `007`, on line 7 of the original notes. The API includes `record_id` and the source lines on success. Run `python3 -S record_eval.py` for the offline diagnostic.

Use one header per record, starting on the first nonblank line. IDs are case-sensitive and contain 1–40 ASCII letters, digits, underscores or hyphens, starting with a letter or digit. Each section lasts until the next header or end of input. Missing IDs, duplicate headers, missing values or conflicting eligible values in the selected record block the result. These commands stay local even with model sharing enabled.

Only the two field commands use these boundaries. Untagged notes are still one record, even across blank lines. Add headers before combining records. General search and summaries can span sections. Record IDs do not provide access control.

## Verify a JSON record against notes

Choose **Verify a JSON record** to load a fictional example. Alternatively enter `verify JSON: {"ticket":"7","city":"Mysuru"}` and paste these reference notes.

    Ticket: 007
    City: Mysuru

The result copies the note values, marks ticket as corrected and links the two source lines. `record_matches` describes the submitted record. `changed_fields` lists replacements. The verifier checks only submitted fields and cannot establish whether the original notes are true or complete. Use 1–12 distinct keys with simple spacing, no commas and string values. Missing or conflicting eligible values block the whole result. The command runs locally even when sharing, comparison or web search is selected. CSV attachments take precedence. Use offline mode for private records to avoid accidental transmission if the command is mistyped.

## Extract a JSON record from notes

Select **Extract fields** in the dashboard or ask `fields: city, ticket, departure` with one field per note line, such as `City: Mysuru`, `Ticket: 007` and `Departure: 08:15`. Each value is copied as a string, preserving leading zeros. AIE returns a JSON answer, a fields object and the corresponding source line numbers. Keys match case-insensitively. Request 1–12 distinct keys. Missing or conflicting values block the entire record. Only eligible lines of 700 characters or fewer are considered. This mode ignores saved memory, previous exchanges and external services. It checks correspondence with the notes, not truth.

A shared OpenRouter session processes model-enabled questions in sequence. This keeps the calls needed for one answer together. Other live requests may wait for a busy session. Requests with a zero model-call limit bypass the model lock. A stopped session does not automatically retry or switch providers.

## Checking a quotation

When a model selects a supported span, the dashboard opens its source and highlights the exact match. Repeated or partial-word spans are rejected, including boundaries inside combining marks or underscore identifiers. When a quote cuts through a recognized amount, date, time or signed value, AIE displays the surrounding passage. If common English qualifiers such as “not” or “except” occur outside the selection, AIE shows the entire retrieved snippet in the answer. This rule can miss context or show more than necessary. Verify the original document. The API citation uses a one-based source index and zero-based Unicode code point offsets with an exclusive end.

## Private document questions

Open **Reference notes** and select one local UTF-8 .txt or .md file of up to 40,000 characters. Ask a question, choose local highlights or use the fields command. Remove the file before using a CSV or pasted notes. The browser sends the question and file content to the local server in memory. The file name is omitted. The API uses a separate document field that disables model requests, web lookup, profile recall and conversation history even if other switches are enabled. No document text is stored by AIE. Remove the attachment or clear the form when finished. Use Clear to remove the displayed answer as well.

For a single `--live --ask` question, the CLI waits until a model is needed before opening an OpenRouter connection or requesting credentials. A local calculation can finish independently. Explicit comparison may still require a remote baseline. Model and journal notices use standard error so the answer on standard output remains JSON. Use `--offline` to prohibit network features and skip package installation entirely.



**Undo last exchange** removes the newest remembered question and answer from future context. Local calculations never enter that history. Undo does not resend the question, reverse a request or delete earlier provider records. In Python, `client.undo()` returns the removed question or None when there is no remembered exchange.
