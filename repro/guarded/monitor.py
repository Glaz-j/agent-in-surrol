"""Add a literal successor precondition to the existing progress heuristic."""
import ast
import json

from repro.adaptive.monitor import assess as progress_assess, latest_motion, retry_code, STATEFUL


def upcoming_close(message):
    """Recognize an unconditional literal close, not arbitrary Python semantics."""
    if not message:
        return None
    calls=message.get("tool_calls",[])
    if len(calls)!=1 or calls[0]["function"]["name"]!="python":
        return None
    tree=ast.parse(json.loads(calls[0]["function"]["arguments"])["code"])
    for statement in tree.body:
        if not isinstance(statement,ast.Expr):
            return None
        call=statement.value
        if isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=="print" and len(call.args)==1:
            call=call.args[0]
        if not (isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and isinstance(call.func.value,ast.Name)
                and call.func.value.id=="robo" and call.func.attr in STATEFUL):
            return None
        if call.func.attr!="set_gripper":
            return None
        kwargs={k.arg:k.value for k in call.keywords}
        close=kwargs.get("close",call.args[0] if call.args else None)
        arm=kwargs.get("arm",ast.Constant(0))
        try:
            return ast.literal_eval(arm) if ast.literal_eval(close) is True else None
        except (ValueError,TypeError):
            return None
    return None


def assess(events, states, *, progress, next_response=None):
    result=progress_assess(events,states,progress=progress)
    if states[0]["success"] or states[0]["truncated"]:
        return result
    arm=upcoming_close(next_response)
    event=latest_motion(events)
    if arm is None or event is None or event["name"]!="move_to":
        return result
    args=event["arguments"]
    outcome=event.get("returned",{}).get("log",{}).get("result",{})
    grip=args.get("gripper")
    if (args.get("arm",0)==arm and grip is not None and grip>=0 and outcome.get("reached") is False
            and not outcome.get("terminated") and not outcome.get("truncated")):
        return {**result,"alarm":True,"reason":"close_requires_completed_approach","phase":"pregrasp",
                "successor_arm":arm}
    return result
