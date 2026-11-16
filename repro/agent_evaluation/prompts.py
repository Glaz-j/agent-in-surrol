"""Shared task information, with explicit method-specific interaction contracts."""
import hashlib
from . import METHODS

CODE_CONTEXT = (
    "Code executes in a persistent Python namespace containing robo, np, numpy, math, time, "
    "print, log and display. Use only the documented public robo interface. "
    "No reset, hidden backend access, network, subprocess, expert-policy import, or external files. "
    "Code can branch, loop, define functions, inspect return values, and check/retry locally. "
    "Physical actions have lasting effects, including when a later statement raises an exception. "
    "Only requested observations, printed output, errors and trailing-expression values return; "
    "there is no implicit extra state observation."
)


def build_prompts(card, adapter, *, budget_s=900, max_requests=100):
    from repro.paired.runtime import paired_prompts
    metadata = {}
    native, _ = paired_prompts(card, adapter, budget_s=budget_s, model_reply_budget=max_requests,
                              max_decisions=None, feedback="pure", images="on-demand", metadata=metadata)
    marker = "# Shared task scoring and termination"
    cell_contract, shared = native["cells"].split(marker, 1)
    tool_contract, tool_shared = native["primitive_tools"].split(marker, 1)
    if shared != tool_shared:
        raise ValueError("paired context is not shared")
    scoring, rest = shared.split("# Shared experiment budget", 1)
    _, context = rest.split("# API reference", 1)
    budget = (f"# Shared experiment budget\nAt most {max_requests} total model requests, including "
              f"helper generation and failed requests; {budget_s:g} seconds; {card.max_env_steps} simulator steps. "
              "There is no separate interface-call ceiling. All calls in the final allowed response "
              "execute in sequence while time and environment limits permit. No local provider retries. "
              "The execution protocol may end through finish or a final response; the environment "
              "alone determines task success.\n\n")
    shared = marker + scoring + budget + "# API reference" + context
    # The native common scoring asks for finish. Text code protocols spell out
    # their corresponding termination below; no extra model call is manufactured.
    shared = shared.replace("Call finish with your status and summary when done.",
                            "Use your interaction protocol's termination when done.")
    contracts = {
        "direct": tool_contract + "\nChoose tools directly; no explicit reasoning text is required.",
        "react": tool_contract + "\nUse the ReAct interaction pattern. The think(thought) tool records a "
                 "concise plan or update and returns OK without changing the environment. Record an initial "
                 "plan using think before your first motion, then act and observe. Update the plan using "
                 "think when feedback calls for reconsideration. Think sparsely; do not repeat the plan "
                 "before every action. A think call may share the same response with observation or motion "
                 "tools; no separate model request is required for thinking.",
        "pyrua": cell_contract,
        "codeact": CODE_CONTEXT + "\nUse CodeAct: write executable Python inside <execute> and </execute>. "
                   "You may briefly describe your plan before the block. Execute code, read the returned "
                   "Execution Output, and continue or revise in a later block. Variables and functions "
                   "persist. A response with no execute block is your final answer and ends the episode. "
                   "Do not emit JSON function calls or call a nonexistent Python finish function.",
        "cap": CODE_CONTEXT + "\nUse Code as Policies: produce a Python policy body for this instruction. "
               "You may call useful helper functions not yet defined: the host recursively asks the same "
               "model to define them from their call signatures before executing the policy. You may also "
               "define helpers directly. Use observation-dependent branches and feedback loops as needed. "
               "Return only Python, optionally fenced. The policy executes once after helper synthesis; "
               "there is no additional LLM repair loop after physical execution. Returning ends the policy. "
               "No run(robo) wrapper is required; a defined function must be called to run it."
    }
    assert set(contracts) == set(METHODS)
    prompts = {method: contract.strip() + "\n\n" + shared for method, contract in contracts.items()}
    return prompts, {**metadata, "common_context_sha256": hashlib.sha256(shared.encode()).hexdigest(),
                     "prompt_sha256": {m: hashlib.sha256(p.encode()).hexdigest() for m, p in prompts.items()},
                     "additional_few_shot_examples": 0, "shared_task_knowledge_preserved": True}
