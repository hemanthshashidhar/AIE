"""Local AIE engine. No calls until a live session is explicitly configured."""
import ast
import json
from collections import Counter
from contextlib import nullcontext
from datetime import date
from evidence import conflict, directive, extract_fields, verify_record, RECORD_ID
from intent import missing_input, summary_requested
from excerpts import highlights
from conversation import fits_exchange, select_context
from comparison import compare_answers
from algebra import equation
from quantities import quantity
from math_tool import operands, request_plan
from calculations import calculate_plan, expand_rates
from review import deliberate
from policy import infer, constrained
from orchestration import planned, strategy
from python_check import detect
from prompting import guidance
from literal_json import project
from knowledge import local, research, select_span
import operator
import re
from decimal import Decimal, DecimalException, localcontext
from time import perf_counter


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv}


def _calendar_input(text):
    """Bare calendar dates can also parse as division or subtraction."""
    match = re.fullmatch(r"(?:what is )?(\d{1,4})([/\-])(\d{1,2})\2(\d{1,4})\??",
                         text.strip(), re.I)
    if not match:
        return False
    first, _, middle, last = match.groups()
    if len(first) == 4 and len(last) <= 2:
        options = [(first, middle, last)]
    elif len(first) <= 2 and len(last) == 4:
        options = [(last, middle, first), (last, first, middle)]
    else:
        return False
    for year, month, day in options:
        try:
            date(int(year), int(month), int(day))
            return True
        except ValueError:
            continue
    return False


def _expression(text):
    if _calendar_input(text):
        raise ValueError("This looks like a date. Specify a date question or prefix arithmetic with Calculate.")
    expr = text.strip().rstrip("?").lower()
    expr = re.sub(r"^(?:what is|calculate|compute|solve)\s+", "", expr)
    if len(expr) > 150 or not re.fullmatch(r"(?:[0-9.()+*/×÷% -]|of)+", expr):
        return ""
    return expand_rates(expr).strip()


def calculate(text):
    """Decimal-only compatibility interface."""
    try:
        return _decimal(_expression(text))
    except ValueError:
        return None


def _decimal(expr):
    if not re.fullmatch(r"[0-9.()+*/ -]{1,150}", expr):
        return None

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return Decimal(ast.get_source_segment(expr, node))
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](visit(node.left), visit(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in (ast.USub, ast.UAdd):
            return -visit(node.operand) if isinstance(node.op, ast.USub) else visit(node.operand)
        raise ValueError("Unsupported arithmetic")

    try:
        tree = ast.parse(expr, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > 64:
            return None
        with localcontext() as ctx:
            ctx.prec = 40
            from decimal import Inexact
            ctx.traps[Inexact] = True
            answer = visit(tree.body)
            value = format(answer, "f")
            return value.rstrip("0").rstrip(".") if "." in value else value
    except (SyntaxError, DecimalException, ValueError, RecursionError):
        return None


def solve(question, notes="", session=None, compare=False, share=False, *, facts=None,
          web=False, review=False, max_calls=4, table=None, mode="adaptive", turns=(), task_hints=True):
    # Shared live sessions serialize whole answers so the budget cannot be
    # consumed between a planner call and the final response.
    scope = getattr(type(session), "request_scope", None)
    with scope(session) if max_calls and callable(scope) else nullcontext():
        return _solve(question, notes, session, compare, share, facts, web, review,
                      max_calls, table, mode, turns, task_hints)


def _solve(question, notes, session, compare, share, facts, web, review,
           max_calls, table, mode, turns, task_hints):
    start = perf_counter()
    if type(task_hints) is not bool:
        raise ValueError('Use a boolean for task_hints')
    if mode not in ("adaptive", "direct", "plan", "math"):
        raise ValueError("Unknown planning mode")
    if not question.strip() or len(question) > 4000 or len(notes) > 40000:
        raise ValueError("Check input size")
    if type(max_calls) is not int or not 0 <= max_calls <= 4:
        raise ValueError("Request budget must be 0 to 4")
    def local_result(route, answer, check, *, trace=None, sources=None, **extra):
        return dict(answer=answer, check=check, route=route, trace=trace or [route],
                    sources=sources or [], calls=0, call_limit=0, tokens=0, raw=None, cost_usd="0",
                    model=None, provider=None, usage=[], context_eligible=False, context_positions=[],
                    seconds=round(perf_counter()-start,4), **extra)

    if table is not None:
        from tables import query
        try:
            answer, detail = query(question, table)
            route = "CSV analysis"
        except ValueError as exc:
            answer, detail, route = str(exc), "No result computed", "Check CSV query"
        return local_result(route, answer, detail, trace=["Local CSV", route])
    command = re.match(r"\s*(fields|verify\s+json)\s*(?=[:\[])", question, re.I)
    if command:
        suffix = question[command.end():]
        selector = re.match(r"(?:\[(" + RECORD_ID + r")\])?\s*:", suffix)
        if not selector:
            return local_result("Clarify", "Use fields[ID]: or verify JSON[ID]:",
                                "Invalid selector. No record returned.")
        record_id = selector[1]
        payload = suffix[selector.end():]
        extra = {"record_id":record_id} if record_id else {}
        try:
            if command[1].casefold() == "fields":
                values, docs = extract_fields(payload, notes, record_id=record_id)
                route = "Field extraction"
                status = "Literal values copied from notes."
            else:
                values, docs, changes = verify_record(payload, notes, record_id=record_id)
                route = "Record verification"
                status = ("Replaced from notes · " + ", ".join(changes) if changes
                          else "All submitted values match the notes.")
                extra.update(record_matches=not changes, changed_fields=changes)
        except ValueError as exc:
            return local_result("Clarify", str(exc), "No partial record returned. Use key: value lines in notes.")
        return local_result(route, json.dumps(values, ensure_ascii=False),
                            status + " Source accuracy unverified.", sources=docs,
                            fields=values, format_valid=True, **extra)
    if question.strip().casefold().startswith("calc:"):
        try:
            steps = calculate_plan(question.strip()[5:])
            answer = "\n".join(f"{s['name']} = {s['value']}" for s in steps)
            route = "Calculation plan"
            detail = "Exact rational arithmetic. Check that the equations describe your task."
        except ValueError as exc:
            steps, answer, route, detail = [], str(exc), "Check plan", "No partial result returned."
        return local_result(route, answer, detail, steps=steps)
    available = max_calls if session is not None else 0
    if available:
        remaining_calls = getattr(session, "remaining", None)
        if type(remaining_calls) is int:
            available = max(0, min(available, remaining_calls))
    if notes.strip() and summary_requested(question):
        docs, total, omitted = highlights(notes)
        answer = "\n".join(d["label"]+" · "+d["text"] for d in docs)
        detail = f"{len(docs)} of {total} eligible excerpts. Selection can omit context."
        if omitted:
            detail += " Skipped " + ", ".join(f"{n} {k}" for k,n in sorted(omitted.items())) + "."
        route = "Note highlights" if docs else "Clarify"
        return local_result(route, answer or "No usable excerpts. Check dates or split long passages.",
                            detail, trace=["Local notes",route], sources=docs)
    can_use_history = turns and available and facts is None and not web and mode != "math"
    if not notes.strip() and not can_use_history:
        clarification = missing_input(question)
        if clarification:
            return local_result("Clarify", clarification, "Missing source or comparison items",
                                trace=["Missing input", "Clarify"])
    rational = False
    try:
        expr = _expression(question)
    except ValueError as exc:
        if not notes.strip():
            return local_result("Clarify", str(exc), "No numeric answer returned.")
        expr = ""  # explicit sources may contain the requested date
    exact = _decimal(expr)
    if exact is None and "/" in expr and re.fullmatch(r"[0-9.()+*/ -]{1,150}", expr):
        try:
            exact = calculate_plan("answer = " + expr)[0]["value"]
            rational = True
        except ValueError as exc:
            return local_result("Clarify", str(exc), "No numeric answer returned.")
    linear = equation(question) if exact is None else None
    measured = quantity(question) if exact is None and linear is None else None
    computed = exact is not None or linear is not None or measured is not None
    copied = None
    if not computed and not notes.strip() and not web and facts is None and mode != "math":
        copied = project(question)
        computed = copied is not None
    evidence = []
    warning = ""
    if not computed:
        disagreement = conflict(question, notes, facts or {}) if notes or facts else None
        if disagreement:
            name, count, docs = disagreement
            text = "\n".join(d["label"]+" · "+d["text"] for d in docs)
            return local_result("Conflicting sources", text + "\nWhich value is current?",
                                f"{count} distinct values for {name}. Showing {len(docs)}. No value selected.",
                                sources=docs)
        skipped = Counter()
        evidence = local(question, notes, facts or {}, skipped=skipped)
        if web:
            import httpx
            try:
                for doc in research(question):
                    if directive(doc["text"]):
                        skipped["instruction-like"] += 1
                    else:
                        evidence.append(doc)
            except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
                warning = "Wikipedia unavailable. "
        if skipped:
            warning += "Omitted sources (" + ", ".join(f"{n} {key}" for key, n in skipped.items()) + "). "
    if web and session is None and not computed and not warning and not evidence:
        warning = "No Wikipedia matches. "
    result = {"sources": evidence, "calls": 0, "tokens": 0, "raw": None,
              "cost_usd": "0", "model": None, "provider": None}

    result.update(call_limit=available, trace=[], usage=[])
    trace = result["trace"]

    def remaining():
        return available - result["calls"]

    needs_model = not computed and not evidence and not web and not notes.strip()
    math_mode = mode == "math" and needs_model
    inputs = operands(question) if math_mode else []
    eligible = needs_model and not math_mode and facts is None and available > 0
    context, positions = select_context(question, turns) if eligible and turns else ("", [])
    result.update(context_eligible=eligible, context_positions=positions)
    if positions:
        trace.append(f"Using {len(positions)} earlier exchanges")
    elif eligible and turns:
        # Do not spend a call if the latest turn could not be included.
        result.update(answer="Required exchanges exceed the context limit. Clear context and restate the relevant details.",
                      check="No model call made", route="Clarify", context_eligible=False,
                      seconds=round(perf_counter()-start, 4))
        trace.append(result["route"])
        return result

    hint = guidance(question) if task_hints and needs_model and available and not math_mode else None

    def generate(prompt, role="writer"):
        if hint and role in ("writer", "alternative", "revision"):
            name, instruction = hint
            if "prompt_profile" not in result:
                result["prompt_profile"] = name
                trace.append("Writing guidance · " + name)
            prompt = "Within the requested format and constraints: " + instruction + "\n" + prompt
        prompt = context + prompt
        if remaining() <= 0:
            raise RuntimeError("Policy exceeded request budget")
        if callable(getattr(type(session), "ask_role", None)):
            reply = session.ask_role(prompt, role)
        else:
            reply = session.ask(prompt)
        result["usage"].append(dict(role=role, model=reply.model, provider=reply.provider,
                                    tokens=reply.tokens, truncated=getattr(reply,"truncated",False) is True))
        result["calls"] += 1
        result["tokens"] += reply.tokens
        if role not in ("critic", "alternative"):
            result.update(model=reply.model, provider=reply.provider)
        return reply.answer

    contract = infer(question) if needs_model else None
    function = detect(question) if needs_model and not contract else None
    if function or (contract and contract.shape):
        hint = None  # avoid competing with strict serialization instructions
    if compare and session is not None and (not math_mode or inputs):
        if remaining() > int(needs_model):
            result["raw"] = generate(question, "baseline")
            trace.append("Raw comparison requested")
        else:
            trace.append("Skipped comparison to preserve answer budget")
    path, signals = strategy(question, remaining(), mode)
    if copied is not None:
        result.update(answer=copied, route="Literal JSON", format_valid=True,
                      check="Copied explicit values from this question. Source accuracy unverified.")
    elif exact is not None:
        result.update(answer=exact, route="Calculator", check=(
            "Computed with exact fractions." if rational else "Computed with exact decimal operations"))
    elif linear is not None:
        result.update(answer=linear[0], route="Linear solver", check=linear[1])
    elif measured:
        answer, route, check = measured
        result.update(answer=answer, route=route, check=check)
    elif evidence:
        # Local memories never leave the device, even when passage sharing is enabled.
        sendable = [d for d in evidence if d["kind"] != "memory"]
        selected = None
        if remaining() >= 2 and share and sendable and not any(d["kind"]=="memory" for d in evidence):
            selected = select_span(question, sendable, lambda p: generate(p, "source selector"))
        if selected:
            source = sendable[selected["source"]-1]["text"]
            negated = selected["show_context"]
            display = source if negated else selected["quote"]
            result.update(answer=f"{selected['label']} · {display}", citation=selected,
                          route="Passage context" if negated else "Source quotation",
                          check=("Possible omitted qualifier. Showing the passage. " if negated else "")
                          + "Text matches the source. Relevance and factual accuracy unverified.")
        else:
            result.update(answer="\n".join(d["label"]+" · "+d["text"] for d in evidence),
                          route="Passage retrieval", check="Matching passages only. No verified answer.")
    elif math_mode:
        steps = request_plan(question, inputs, generate, remaining()) if inputs else None
        if steps:
            result.update(answer=steps[-1]["value"], route="Model-assisted arithmetic",
                          inputs=inputs, steps=steps,
                          check="Exact arithmetic. The model chose the steps. Verify the interpretation.")
        else:
            if not inputs:
                detail = "Use 2–8 unsigned numbers. Use plain decimals and attach % directly."
            elif not available:
                detail = "A model call is needed to choose operations. A local calc: plan also works."
            else:
                detail = "No usable arithmetic plan. Restate the quantities or supply a calc: plan."
            result.update(answer=detail, route="Clarify", check="No numeric answer returned.")
    elif session is None or web or notes.strip():
        result.update(answer="No matching passage or supported exact calculation. Add relevant notes or revise the question.",
                      route="Clarify", check="No supporting evidence")
    elif remaining() == 0:
        result.update(answer="No model calls available. Add notes or use a local calculation.",
                      route="Local only", check="Model budget exhausted")
    elif contract or function:
        trace.append("Static Python validation" if function else "Explicit output constraints detected")
        before = result["calls"]
        def formatted(prompt):
            return generate(prompt, "writer" if result["calls"] == before else "revision")
        request = question + "\nReturn only complete Python source." if function else question
        answer, issues = constrained(request, contract or function, formatted, remaining(), trace)
        repaired = result["calls"] - before == 2
        label = "Python" if function else "Format"
        status = ("Python syntax and function structure passed. Code was not run."
                  if function else "Detected format checks passed. Facts unverified.")
        result.update(answer=answer, route=label + (" repair" if repaired else " check"),
                      format_valid=not issues, check=" ".join(issues) if issues else status)
    elif review and remaining() >= 3:
        answer, status = deliberate(question, generate, lambda p: generate(p, "alternative"),
                                    lambda p: generate(p, "judge"))
        result.update(answer=answer, route="Draft comparison", check=status)
    elif path == "plan":
        trace.extend(signals)
        answer, tasks, status = planned(question, generate, remaining())
        result.update(answer=answer, tasks=tasks, route="Planned response",
                      check=status+" Model output remains unverified.")
    else:
        from workflow import check, run
        prompt = question
        if review:
            trace.append("Insufficient calls for draft comparison")
        if remaining() == 1:
            from workflow import first_prompt
            answer, calls = generate(first_prompt(prompt, "selective")), 1
        else:
            answer, calls = run(prompt, "selective", generate)
        flag = check(prompt, answer)
        result.update(answer=answer, route="Targeted repair" if calls == 2 else "Model",
                      check=flag or "No detected format issue. Facts unverified.")
    trace.append(result["route"])
    cut_short = [u["role"] for u in result["usage"] if u["truncated"]]
    if cut_short:
        warning += "Output limit reached for " + ", ".join(cut_short) + ". Check for incomplete text. "
        # Avoid carrying potentially incomplete context into later answers.
        result["context_eligible"] = False
    if result["context_eligible"]:
        reason = None
        if result.get("format_valid") is False:
            reason = "failed output checks"
        elif not fits_exchange(question, result["answer"]):
            reason = "empty or too large for a follow-up"
        if reason:
            result["context_eligible"] = False
            warning += f"Excluded from follow-up context ({reason}). "
    result["check"] = warning + result["check"]
    if result["raw"] is not None:
        result["comparison"] = compare_answers(result, contract or function)
    result["seconds"] = round(perf_counter()-start, 4)
    return result
