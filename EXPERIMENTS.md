# Experiment register

## E01 • Does selective checking pay off? | Planned

Start with 30 development questions. Freeze 90 separate held-out questions, 30 per category, before evaluating. Split by template family to avoid near-duplicate leakage. The example cases in this snapshot are development fixtures only.

1. Use a single inexpensive model on a pinned endpoint with fixed decoding and output limits. Record UTC time, model, provider, version if available, Git revision, case hash, task and settings. Never send expected answers to the model.
2. Compare raw, optimized instructions only, fixed checking and selective checking. Give both checking policies the same tools and maximum of one repair. Randomize arm order per question with a recorded seed. Keep the grader hidden from all repair steps.
3. Grade arithmetic by exact decimal value and units when requested. Grade constraints with explicit predicates. Grade context against the supplied facts, including unknown answers. Manually review disputed cases blind to the arm.
4. Count errors and timeouts as failed attempts. Record unknown charges as unknown and stop the run. Track correctness, corrections, regressions, tool failures, total spend including tools and retries, cost per correct task, token counts and median and p95 latency.
5. Report paired wins, losses and ties. Bootstrap paired differences by task family with 95% intervals. Treat wide intervals as inconclusive. Repeat on another model family before generalizing. Keep a fresh test set after tuning.
6. Retain selective checking if it improves accuracy at equal spend or lowers spend without sacrificing accuracy within a predeclared tolerance. Set that tolerance and latency cap before seeing held-out results. Compare against a flagship and a published framework separately with matching access to evidence.

## Later evaluations

Add logic, coding, factual knowledge, ambiguity, multi-step planning, long conversations, research and creative writing. Use blinded human rubrics for subjective tasks. Measure unsupported claims separately from unanswered queries. Remove each enhancement individually and repeat using the same inputs.

## Run log

24 Dec 2026 • Offline fixtures only. No model performance results.

24 Dec 2026 • Checkpoint 03 • Synthetic replay only. Missing cost, HTTP 429 and timeout each stopped before the third attempt. Billed malformed text was counted as a failure while preserving its charge. The mock transport exercised no remote model. E01 remains planned.

24 Dec 2026 • Checkpoint 04, code d2beb89 • Offline integration only. Run python experiment.py with seed 24. Across 120 jobs on 30 development tasks, dummy replies required 160 mock attempts. Charges summed to 0.0160 fictional USD. Real spend was zero. No model was evaluated. Missing or mixed-route observations cannot be used to publish a complete paired score. The current mock workflow tests orchestration and accounting only.

24 Dec 2026 • Checkpoint 05, code bddd787 • Fault injection during paired simulation. Unknown billing at attempt three preserved two confirmed charges and the unresolved attempt. No partial score was returned. A billed malformed answer was counted as one failed job across the complete run. Zero external calls.

## E01 v1 precommitment • before any held-out inference

Primary comparison is selective versus fixed, on the same endpoint and identical input set. The 90-item pilot comprises 15 equal families across three categories. Use seed 24 for arm order. Resample whole families within categories 10,000 times using independent seed 7301 and report paired percentile intervals. Report raw and prompt contrasts as exploratory. Count all attempted errors against accuracy. Reject incomplete or mixed-route runs and disclose cost already incurred.

Advance selective checking to replication only if the upper bound of the 95% paired cost-difference interval is below zero, observed spend falls by at least 10%, the lower bound of the paired accuracy difference is at least -2 percentage points, and selective end-to-end p95 is at most 15 seconds. Use nearest-rank latency including repairs. Apply a separate quality gate against raw before claiming enhancement. Require a positive lower 95% bound on accuracy improvement, disclose all extra spend, and replicate on a second family. No flagship comparison follows from E01 alone.

A failure to meet these gates means no adoption claim. Five families per category give limited precision. Treat results as a pilot. No prompt, checker or threshold tuning on held-out responses. If exposed for tuning, retire the split. Zero-priced calls cannot establish a relative dollar saving.

24 Dec 2026 • Checkpoint 06 • Design b41f918, freeze 3b97ba0, analysis 6895464. Verified generation and hand-checked arithmetic keys. The statistical tests use placeholder families, never actual model outputs. The analysis CLI rejects inconsistent manifests. No inference, model quality measurement or spending occurred.

24 Dec 2026 • Checkpoint 07, code ccf095f. 57 tests passed using local HTTP and synthetic provider payloads. Development integration exercised 120 jobs. The local server and dashboard JavaScript handlers passed percentage, note lookup and clear checks via Node with a stub DOM. Chromium was unavailable for visual verification. No live inference or evidence of model quality improvement. No real cost. The live transport cannot be tested here because the host is outside the network allowlist and no local key is configured.

24 December 2026 • Checkpoint 08 • Workbench 0.2. Tests include a 56-case integer-coefficient grid with exact rational answers, invalid citation retries and fallbacks, private profile isolation and failure handling. Remote Wikipedia and OpenRouter responses are simulated. Draft comparison is opt-in and excluded from E01. No live results or model improvement claims.

24 December 2026 • Checkpoint 09 • Code 9f086b8. Reproduced a first-run failure with pip indexes disabled and no wheel cache. Added a standard-library CLI path and tested with Python -S. Verified network flags are rejected. The optional dashboard still requires installed packages. No external requests.

25 Dec 2026 • Checkpoint 10 • Public commits b12f8c6 and eee3354. Validated the offline launcher and ran the 88-test suite. The local dashboard handler test used simulated model output and a stub DOM. A two-call JSON request corrected missing structure and a zero-call arithmetic query completed locally. These are behavior tests, with no measured quality or savings claim. E01 remains unchanged.

25 Dec 2026 • Checkpoint 11 • Public revisions b02bcac and d508e97. The local sample filter retained three of four rows, grouped by city, and returned Bengaluru 28000 and Remote 26000 without model calls. The pilot uses D01, D07, D12, D18, D23 and D26. It is a development diagnostic only. In a constructed leakage check, a lone winning strategy on D01 did not receive credit for choosing itself on that same example. No fresh model data was collected. The frozen E01 protocol and decision thresholds are unchanged.

25 Dec 2026 • Checkpoint 12 • Public revisions 8763a39, 8377f6c, d6b1235 and ff043c9. The local plan test uses seed 25 to shuffle four assignments in 500 budget problems and compares the exact balance to an independently arranged fraction. All 500 passed. Simulated routing confirmed one short-answer call, checklist generation with a draft, early approval after three calls, and bounded revision after four. The optional reviewer used a separate mock route. Feedback tests exercised vote replacement and deletion. Python tests verified rejection and repair without executing model code. No user ratings, live model outputs or estimates of quality gain were collected.

25 Dec 2026 • Checkpoint 13 • Public revisions ccb7e55, 4640350 and a473f84 plus the wording diagnostic in this checkpoint. For each development question, remove all its model and strategy outcomes from selection. Compare nearest-neighbor selection with a global choice fitted on the same remaining questions. Synthetic specialist and isolated-win tests verified selection and exclusion. The CLI and dashboard use the same implementation. The journal check rejected token redistribution across jobs even when the total stayed constant.

Wording sensitivity on dev.json • Count prompts with at least three qualifying neighbors using the settings in README.md. Full prompts yielded 30/30. Removing the three standard answer-format suffixes before constructing features for both query and candidates yielded 3/30. This is a coverage diagnostic independent of answer labels. Similar instructions dominate matching. Treat the selector as exploratory and keep live routing unchanged. No model improvement was measured. E01 and its held-out cases remain unchanged.

27 Dec 2026 • Wording transfer against the selector from 29bb63a. Run `python wording.py`. Thirty manually rewritten development questions retain the task but vary the wording and requested style. Each query excludes its own original. The required three neighbors existed for 30/30 original questions and 0/30 rewrites. Stripping format suffixes from training prompts recovered only D01 and D03 (2/30). Category labels were consulted only after retrieval for the majority check. These are diagnostic rewrites of known tasks, unsuitable for independent quality estimates. No answers were generated. Keep routing advisory and prefer the global fallback pending stronger evidence.

27 Dec 2026 • Source selection. `python -S evidence_eval.py` at 0d1e1fd produced 6 exact line sets out of 20. Four plain and two empty cases passed. After filtering expired, archived and instruction-like lines and requiring matching identifiers, 20/20 passed. This is a regression set used during development. It cannot establish general accuracy, source truth or comprehensive injection resistance. Additional tests cover leap day, misplaced identifiers, unseen directives in long lines, simulated Wikipedia and ambiguous citation JSON.

## E02 • Local tools versus one model | Protocol v1

27 Dec 2026 • Freeze the local policy at 1cc111e4 for the initial diagnostic. The twelve manually written scalar questions in tool_cases_v1.json (SHA-256 8fa1e7e01053b87290583457e62da4fcaf7e7374927b078ad8a202c265a9c7ff) span four families. The first eight target supported operations and four probe fallback. Cases were chosen to test the tool boundary. They do not represent user traffic. Keep this separate from E01.

Use one pinned free model and provider, temperature 0, 128 tokens. In file order, first run the question through the local engine with no model or web. Only Calculator, Time interval, List arithmetic and Discount are eligible to replace the model answer. The raw arm asks the same question with a fixed numeric response contract. Record one real model request per case for measurement. When no eligible tool answers, reuse that exact raw observation for both arms. No retries. A failed request, changed route, missing usage or charge invalidates the run. Store grades, timing and usage without prompts, answers or keys.

Grade both with the E01 decimal predicate. Report all wins, regressions and ties, number attempted locally, local errors, a per-family breakdown, actual calls and tokens, and projected calls and tokens under the tool-first policy. Time local dispatch separately from the provider round trip. Zero prices cannot establish monetary savings. A single local error requires investigation even on a tied pair. Do not infer broad efficacy, enable automatic escalation or tune E01 from these results. Repeat on an independently sampled set before a claim.

27 Dec 2026 • E02 preflight after protocol freeze f2c5bb8. The local policy attempted T01 through T08, all eight numeric grades matched. T09 through T12 required fallback. No live model calls. Mock transport tests verified a deliberately incorrect raw answer, a tied failure, local regressions, journal mismatches and interruption on attempt three. The recorded model grades and resource totals in those tests are fixtures only. Live quality, usage and latency comparisons remain open.

27 Dec 2026 • Checkpoint 15. Reference revisions 7257b60 (source filters), d90cb45 (conversation), 1cc111e (quantities), 837675c (E02 runner), fadc88d (SDK), 45ce1f7 (quick checks), b0fa1ca (request ceilings), 1275305 (journal accounting), fc19d02 (E02 display) and 0143228 (arithmetic plans). E02 matched the same eight local questions from the preflight. The display test used a synthetic model replying zero on every question. It verified 12 recorded calls and 4 projected calls for those fixtures. Model-assisted arithmetic matched 500 independently calculated discount amounts given a valid fixed plan. This tests execution only. Plan generation by a live model remains unmeasured.

## Structured output replay • 27 December 2026

Run `python -S structure_eval.py` against the normalization introduced in 3300b9b. Seed 271227, 25 value draws, three response shapes and eight equally represented error patterns. The control uses the same new structural validator, retries once on any invalid first response and never removes fences. The enhanced policy can remove a single verified fence on either attempt. Both see identical scripted replies. Compare exact target text, including whitespace, on 600 pairs.

Control used 1,050 simulated calls and matched 375 targets. Enhanced used 900 simulated calls and matched 450. The 75 additional matches all came from fenced second responses. No exact match regressed. Another 75 were invalid after both attempts. All 75 intentionally incorrect values in well-formed objects or arrays passed the format checker. The distribution is constructed, so neither the 150 fewer simulated calls nor the exact-match difference predicts production performance. No provider was queried.

## Routing transfer • second diagnostic

27 Dec 2026 • Run `python -S transfer.py`. Refit weighted word and character trigram features on 29 prompts per fold after removing the repeated output instructions. Numeric count is capped at three. Require at least three votes in the top five above cosine similarity 0.08 and agreement with the closest training prompt. Evaluate the rewrite of the excluded original. The index never sees the grading keys. This asks whether categories transfer, a weaker task than predicting which model will do best.

Correct on D04, D12, D22 and D25, incorrect on D08 and abstained on 25/30. The full index also accepted two of twenty hand-written unrelated controls (14 and 18). This small, author-written collection is developmental. Reject adoption. Additional inference passes are unlikely to solve a lack of representative training examples. Collect independent examples before tuning thresholds or using these classifications to steer live requests.

27 Dec 2026 • Reporting integrity. E01 and E02 readers require explicit completion, temperature zero and a 128-token limit. The E01 held-out reader additionally requires split, plan size, recorded tokens and consistent saved totals and emits calls, tokens, failures and latency by strategy. This is validation of the observation record. No changes were made to frozen questions, treatment policies, analysis thresholds or resampling. Placeholder records only.

27 Dec 2026 • Checkpoint 16. Code through d4f0012, including local field extraction 091ef4b, output ceilings 408988d, second transfer diagnostic 082814b, concurrency cb37dc9, static signature checks c40b207, quote context aa1a212, private attachments ce50fac and deferred connection 3403a0c. Repeated four simultaneous callers with a five-attempt mock session 100 times. Each run completed two two-call answers and one one-call answer. One caller received no model allocation. No session exceeded its ceiling. These tests measured software behavior without live traffic. No billing or latency comparison can be inferred.

## Short context • 27 December 2026

Run `python -S context_eval.py`. At baf73f9 the selector retrieved every required exchange in 40 seeded eight-turn conversations. However it also included a superseded field in all eight requests about a current value. Only 32/40 included the required information without obsolete values. Historical questions explicitly require both old and new exchanges. The measurement checks selected indices, ordering, four-turn capacity and serialized character budget. No generation or stored conversation data is involved.

27 Dec 2026 • After the reference measurement in 16fdac8, the selector now prefers the latest matching user declaration on explicit current-field queries. The same test reached 40/40 required sets with no obsolete field in the eight current-value examples. Serialized content for those eight cases fell from 1,960 to 1,447 characters. This is a regression check on examples used to design the rule. It does not measure token savings or generated answer quality.

28 Dec 2026 • Provider boundary checks after e297e97. Simulated an HTTP failure with metered usage, a response with known tokens but no cost, duplicate cost fields, partial responses and unrequested tool calls. The session stopped after one attempt, retained unambiguous usage and omitted private message text from journals. These are synthetic observations only. No provider was contacted.

## Arithmetic boundaries • 28 December 2026

Run `python -S arithmetic_eval.py`. Against 6d9dd0e, seed 28 generated 25 inputs per family, with integer identities and exact fractions as references. The engine solved 25/25 terminating controls. It missed all 75 fraction, cancellation and leading-dot percentage cases. Of 50 ambiguous division-before-percent cases it abstained on 23 and returned a wrong numeric answer on 27, including all 25 named plans. For example, `1/2% of 50` produced 2500. Require explicit grouping or a plain rate for such inputs. The target is 150/150 on these six regression families with zero calls. This diagnostic does not change E01 or E02.

28 December 2026 • 45f9c3e records the original arithmetic diagnostic. After 4612e14 all 100 exact computations matched and all 50 ambiguous inputs stopped without a numeric answer. E02 still selects T01–T08, with zero local errors. These are targeted development checks. They do not estimate live performance.

## Interactive ablations • 28 December 2026

1398337 and 87c5553 introduce optional writing hints. Fixture checks isolated a hint on the same direct request, holding call count at one. Joint planner and reviewer tests verified which prompts changed. 59b4b60 and c8112f3 add a per-pair diagnostic that reports both directions of structure change, exact numeric agreement and ungraded cases. Numeric agreement uses the local result as a reference and structure checks reuse the runtime validator. Neither provides independent evidence of improved model quality. No real provider requests were made.

At 0b54d1b the selector showed the full passage for 17 clipped or qualified examples in a single mock selection per case. Seven complete spans remained usable and four subword selections fell back to retrieval. These examples target omissions such as a lost minus sign or decimal component. The rules cannot ensure entailment.

## Multi-field context • 28 December 2026

With 2d2dc0e, run `python -S context_updates.py`. This extends the earlier 40-case diagnostic with 32 new examples. A success requires every needed index, no superseded index, chronological order, at most four exchanges and a serialized length at most 2,400 characters. All eight historical controls passed. Each of the 24 current-value questions retained an obsolete declaration, and all eight three-field questions also missed a needed value. Measure selection only. Preserve the original 40 checks and keep historical comparisons intact.

## E03 v1 • Task guidance ablation • precommitment 28 December 2026

Question: can a short task hint help a fixed model select a supported answer without another model call? Use seven public, author-written three-way choices, one per writing profile. This is a development diagnostic for constrained decisions only. It cannot assess prose quality, broad reasoning gains or significance. Keep the questions, answer labels, instructions and order versioned. Do not tune to these seven answers. Verify both digests with `python -S hint_design.py`.

Use a fresh pinned free model and provider, temperature zero and 128 output tokens. Exactly one independent request per arm per case, 21 total. Raw gets the original question, standard adds the interactive prefix, guided adds the task hint to standard. Capture direct-mode prompts without memory, tools, review or repair. All six arm permutations appear once across the first six cases, followed by one seeded repeat. No answers enter generation.

Score only the single correct uppercase letter after trimming outer whitespace. Truncation and invalid labels fail. Report correct counts, wins, losses, ties, format failures, truncations, total tokens, median and maximum provider time. Primary comparison is guided against standard. Also report both against raw. No winner declaration or automatic policy change from seven cases. Missing attempts, journal mismatch, nonzero or unknown billing, changed route or settings invalidate the entire score.

Offline input lengths were 1,770 raw, 2,267 standard and 3,463 guided characters across the seven cases. Character counts are independent of model tokenization. This records prompt overhead only.

28 December 2026 • After e0f89ef recorded the initial selection failures, 162de16 passed 32/32 multi-field checks including eight history controls. All 40 earlier selection cases still passed. The latest declarations for up to three fields are reserved before filling remaining slots. These are author-written regressions on selection, without generated responses. At 2d2dc0e the SDK also excluded invalid or oversized exchanges that previously broke the next request.

28 December 2026 • E03 design 760f9bc, runner 851d5f0, admission f663cf9 and viewer b10ee40. One scripted 21-request simulation assigned token counts 1 through 21 for a total of 231. Every arm passed six of seven by construction. Guided gained H02 and lost H01 against standard, with five ties. A separate simulation stopped on the third attempt and returned no score. A cap of 20 stopped before transport creation. These are checks of the software only. No model was evaluated. The case and prompt digests still match after 5bbb82b.

28 December 2026 • Additional arithmetic checks at 5bbb82b. Bare calendar-like inputs such as 2025/10/31 previously produced a fraction. Four date controls now clarify locally, explicit division remains available, and a parenthesized half percent of 50 gives 0.25. The six-family regression set remains unchanged.

## Literal JSON and note verification • 29 December 2026

Before implementation, fb42ade produced 450 exact results in 600 scripted replays. The other 150 were split evenly between invalid outputs and wrong values accepted by the structural checker. The generator draws 75 source examples with replacement and eight scripted reply patterns per example. This seed has 73 distinct requests. These are repeated software tests, not independent observations.

Run `python -S structure_eval.py`. At 01c1494 the original format-only arm calls the same constrained policy directly, reproducing 450 exact outputs, 900 simulated calls and 75 accepted wrong values. The additional literal_route arm uses the full controller. It copied all 600 outputs exactly with no inference, gaining 150 and losing zero relative to the structural arm. The rule was designed with these templates visible. It bypasses generation on matching requests, so this does not measure model accuracy.

Run `python -S literal_eval.py`. At 6568943, seed 2912, 120/120 generated records and arrays matched, and the projection declined all 200 controls with conflicts, ambiguous identifiers, missing fields or transformations. These are developer-written checks. Declining the shortcut leaves the normal controller available. An offline CLI integration failure from an empty recall profile was fixed in 3afe599.

At 63afcbf and edaa541 the note checker identified all injected field changes and restored the submitted keys from note lines in 100 seeded trials. Conflicting, absent, invalid and excluded fields returned no partial result. The local dashboard exercised both correction and conflict paths with sharing, comparison and lookup enabled. No live provider calls, measured savings or general fact-checking claim.

## Record isolation • 29 December 2026

Run `python3 -S record_eval.py`. At a26c0de the diagnostic generated 25 synthetic examples across six conditions and two commands per condition. The previous controller combined fields from separate labeled records in all 50 split cases. It passed 50 flat controls and 50 unselected conflict checks. The other 150 requests used unsupported selector syntax and failed their new acceptance criteria.

At 2dbfc40 all 300 checks passed. For a positive case the fields and parsed JSON must equal the expected record. Negative cases require clarification without fields or sources. Additional tests cover original line numbers, malformed selectors, archived and expired values, and disabled sharing. This is a deterministic software regression test. It measures neither general factual accuracy nor live model performance. Only explicit record headers establish boundaries for the two supported commands.
