"""Mechanism adaptations sharing native Python execution and public robot APIs.

Each live invocation must run in an isolated process with an outer watchdog:
the native timer stops future robot actions, not arbitrary Python CPU loops.
"""
from __future__ import annotations
import ast
import json
from pathlib import Path
import re

import repro.code_as_action  # Register the pinned vendored implementation.
from pyrualean.openai_runtime import (
    _Transcript, _execute_with_deadline, _tool_result_text, run_openai_agent,
)
from .transport import RequestBudgetExhausted, write_new


class GenerationError(ValueError):
    pass


def _request(messages, transport, *, phase):
    body = {"model": "gpt-6-astra", "messages": messages, "max_tokens": 8192,
            "reasoning_effort": transport.effort}
    with transport.phase(phase):
        status, payload = transport(transport.base_url + "/chat/completions", body, transport.remaining())
    if status != 200:
        raise GenerationError("provider failure")
    message = payload["choices"][0].get("message") or {}
    if not isinstance(message.get("content"), str) or message.get("tool_calls"):
        raise GenerationError("expected a text/code response")
    return message["content"], payload["choices"][0].get("finish_reason")


def _transcript(prompt, images, out):
    transcript = _Transcript(out)
    transcript.add({"role": "user", "content": prompt},
                   [(Path(p).name, Path(p).read_bytes()) for p in images])
    return transcript


def _execute(toolkit, code, transport):
    return _execute_with_deadline(toolkit, "python", {"code": code}, transport.remaining(),
                                  lambda: toolkit.robo._stop_episode("timeout"))


def _feedback(transcript, result):
    transcript.add({"role": "user", "content": "Execution Output:\n" + _tool_result_text(result)},
                   [(f"execution_{i}.png", data) for i, data in enumerate(result.images)])


def run_codeact(prompt, images, toolkit, transport, out):
    """Text code actions and feedback, persistent variables, no free repair calls."""
    transcript = _transcript(prompt, images, out)
    status, finish_reasons = "request_budget", []
    try:
        while not transport.stopped():
            text, reason = _request(transcript.messages, transport, phase="online")
            finish_reasons.append(reason)
            transcript.add({"role": "assistant", "content": text})
            blocks = re.findall(r"<execute>(.*?)</execute>", text, flags=re.DOTALL)
            if text.count("<execute>") != len(blocks) or text.count("</execute>") != len(blocks):
                transcript.add({"role": "user", "content": "Execution Output:\nMalformed or truncated execute block; no code executed."})
                continue
            if not blocks:
                # An empty, length-truncated response is not a deliberate final answer.
                if reason == "length" or not text.strip():
                    transcript.add({"role": "user", "content": "Execution Output:\nNo complete action or final answer was received."})
                    continue
                toolkit.execute_tool("finish", {"status": "unknown", "summary": text})
                status = "completed"
                break
            for code in blocks:
                _feedback(transcript, _execute(toolkit, code, transport))
                if transport.remaining() <= 0:
                    break
        if transport.failed:
            status = "provider_error"
        elif transport.remaining() <= 0:
            toolkit.robo._stop_episode("timeout")
            status = "timeout"
    except RequestBudgetExhausted:
        status = "request_budget"
    except GenerationError as exc:
        status = "provider_error" if transport.failed else "model_protocol_error"
        transcript.add({"role": "user", "content": str(exc)})
    finally:
        write_new(out / "messages.json", transcript.recorded)
    return {"runtime": "codeact_text_adaptation", "status": status,
            "finish_reasons": finish_reasons, "requests": len(transport.records)}


def _python_text(text):
    text = text.strip()
    fenced = re.fullmatch(r"```(?:python)?\s*\n(.*?)\n```", text, flags=re.DOTALL)
    code = fenced.group(1) if fenced else text
    ast.parse(code)
    return code


def missing_calls(code, available):
    """Find unbound bare helper calls, excluding local variables and definitions.

    Attribute calls (robo.state, np.linalg.norm) are existing API/library calls,
    not candidates for synthesis. This does not promise whole-program analysis.
    """
    tree = ast.parse(code)
    declared = set(available)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            declared.add(node.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            declared.add(node.id)
        elif isinstance(node, ast.arg):
            declared.add(node.arg)
        elif isinstance(node, ast.alias):
            declared.add(node.asname or node.name.split(".")[0])
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id not in declared:
            found.setdefault(node.func.id, ast.unparse(node))
    return list(found.items())


def validate_helper(code, wanted):
    """Accept definitions, never evaluate helper preparation as robot actions."""
    tree = ast.parse(code)
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if len(functions) != len(tree.body) or wanted not in {n.name for n in functions}:
        raise GenerationError("helper response must contain only function definitions, including " + wanted)
    for function in functions:
        if function.decorator_list:
            raise GenerationError("helper definitions must not execute decorators during preparation")
        for default in [*function.args.defaults, *(d for d in function.args.kw_defaults if d is not None)]:
            try:
                ast.literal_eval(default)
            except (ValueError, TypeError):
                raise GenerationError("helper defaults must be literal values") from None
        annotations = [function.returns, *(a.annotation for a in [*function.args.posonlyargs,
                       *function.args.args, *function.args.kwonlyargs])]
        if function.args.vararg:
            annotations.append(function.args.vararg.annotation)
        if function.args.kwarg:
            annotations.append(function.args.kwarg.annotation)
        if any(isinstance(n, (ast.Call, ast.Attribute, ast.Subscript))
               for annotation in annotations if annotation is not None for n in ast.walk(annotation)):
            raise GenerationError("helper annotations may not execute expressions during preparation")
    return {n.name for n in functions}


def run_cap(prompt, images, toolkit, transport, out):
    """Top-level policy plus recursive helper generation, then one real execution.

    No added LLM repair loop after physical execution. The policy itself retains
    unrestricted public-API branches, loops, observations and local retries.
    """
    transcript = _transcript(prompt, images, out)
    helpers, helper_records, finish_reasons = [], [], []
    status = "generation_error"
    try:
        text, reason = _request(transcript.messages, transport, phase="policy_generation")
        transcript.add({"role": "assistant", "content": text})
        finish_reasons.append(reason)
        if reason == "length":
            raise GenerationError("truncated policy")
        policy = _python_text(text)
        known = set(toolkit._globals) | set(toolkit._builtins)

        def resolve(code):
            for name, signature in missing_calls(code, known):
                if name in known:
                    continue
                messages = [transcript.messages[0], {"role": "user", "content":
                    "Define the missing helper " + name + " used as " + signature + ".\n"
                    "Return only Python function definitions. Do not call the functions at top level. "
                    "Other undefined helpers may be called inside their bodies and will be synthesized recursively. "
                    "No decorators or executable default/annotation expressions.\n"
                    "Top-level policy:\n" + policy + "\nCurrent caller:\n" + code +
                    "\nAlready synthesized definitions:\n" + "\n\n".join(helpers)}]
                generated, why = _request(messages, transport, phase="helper_generation")
                finish_reasons.append(why)
                if why == "length":
                    raise GenerationError("truncated helper")
                helper = _python_text(generated)
                names = validate_helper(helper, name)
                known.update(names)  # Self/mutual recursion does not demand duplicate synthesis.
                helper_records.append({"name": name, "signature": signature, "source": helper,
                                       "request_index": len(transport.records)})
                resolve(helper)
                helpers.append(helper)

        resolve(policy)
        source = "\n\n".join([*helpers, policy])
        result = _execute(toolkit, source, transport)
        _feedback(transcript, result)
        write_new(out / "policy_execution.json", result.result)
        status = "policy_error" if any(k in result.result for k in ("error", "exception")) else "completed"
        toolkit.execute_tool("finish", {"status": "unknown", "summary": "CaP policy execution ended: " + status})
    except RequestBudgetExhausted:
        status = "request_budget"
    except (GenerationError, SyntaxError, RecursionError) as exc:
        status = "provider_error" if transport.failed else "generation_error"
        write_new(out / "generation_error.json", {"error_type": type(exc).__name__, "message": str(exc)})
    finally:
        write_new(out / "messages.json", transcript.recorded)
        write_new(out / "helpers.json", helper_records)
    if transport.remaining() <= 0:
        toolkit.robo._stop_episode("timeout")
        status = "timeout"
    return {"runtime": "cap_hierarchical_adaptation", "status": status,
            "finish_reasons": finish_reasons, "requests": len(transport.records),
            "helpers": len(helper_records), "post_execution_llm_repair": False}


def run_method(method, prompt, images, toolkit, transport, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    if method == "codeact":
        return run_codeact(prompt, images, toolkit, transport, out)
    if method == "cap":
        return run_cap(prompt, images, toolkit, transport, out)
    if method not in ("direct", "react", "pyrua"):
        raise ValueError("unknown evaluation method")
    generation = run_openai_agent(prompt, images, toolkit, model="gpt-6-astra",
        base_url=transport.base_url, api_key=None, max_turns=None, budget_s=transport.remaining(),
        out_dir=out, arm="cells", max_tokens=8192, extra_body={"reasoning_effort": transport.effort},
        tool_choice="required", nudges=0, retries=0, transport=transport, should_stop=transport.stopped,
        on_timeout=lambda: toolkit.robo._stop_episode("timeout"))
    if transport.failed:
        generation["status"] = "provider_error"
    elif toolkit.finish is None and len(transport.records) >= transport.max_requests:
        generation["status"] = "request_budget"
    return generation
