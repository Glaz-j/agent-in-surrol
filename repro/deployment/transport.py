"""Repeated inference schedules sharing one continue/replace-program interface."""
import copy
from dataclasses import asdict
import hashlib
import json
import time

from repro.adaptive.transport import ArbitrationTransport
from repro.adaptive.blocks import response
from repro.adaptive.monitor import assess as flag_assess, retry_code, STATEFUL
from repro.guarded.monitor import assess as contract_assess
from repro.guarded.blocks import segment
from repro.offline.identity import digest
from repro.offline.bundle import write_new
from repro.repair.candidate import SCHEMA, validate_candidate, candidate_responses
from repro.repair.generation import _body_has_secret, _usage, httpx_transport

METHODS=("fixed","local_contract","local_flags","periodic","trigger_flags","hybrid_contract","hybrid_flags","online")
CONTROL_TOOL={"type":"function","function":{"name":"manage_program",
    "description":"Continue the current robot program or replace its unexecuted remainder with a self-contained program.",
    "parameters":{"type":"object","additionalProperties":False,"required":["decision","reason","cells"],
        "properties":{"decision":{"type":"string","enum":["continue","replace"]},"reason":{"type":"string"},
            "cells":{"type":"array","maxItems":16,"items":{"type":"object","additionalProperties":False,
                "required":["title","code"],"properties":{"title":{"type":"string"},"code":{"type":"string"}}}}}}}}


def parse_proposal(payload,task,bundle_sha,source_parent):
    message=payload["choices"][0]["message"]
    calls=message.get("tool_calls",[])
    if len(calls)!=1 or calls[0]["function"]["name"]!="manage_program":
        raise ValueError("exactly one program-control call required")
    proposal=json.loads(calls[0]["function"]["arguments"])
    if set(proposal)!={"decision","reason","cells"} or not isinstance(proposal["reason"],str):
        raise ValueError("proposal fields")
    if proposal["decision"]=="continue" and proposal["cells"]==[]:
        return proposal,None
    if proposal["decision"]!="replace":
        raise ValueError("continue must not contain replacement code")
    # This temporary candidate is only a static-check adapter. Runtime lineage
    # is the previous active plan hash archived in proposal.json, not this object.
    checked=validate_candidate({"schema":SCHEMA,"task":task,"source_bundle_sha256":bundle_sha,
        "parent_policy_sha256":source_parent,"cells":proposal["cells"],
        "finish":{"status":"success","summary":"Replacement program ended; backend determines actual success."}})
    return proposal,candidate_responses(checked)


class ScheduledTransport(ArbitrationTransport):
    def __init__(self,responses,robo,recorder,*,method,out,task,bundle_sha,source_parent,**kwargs):
        if method not in METHODS:
            raise ValueError("unknown schedule")
        super().__init__(responses,robo,recorder,method="online" if method=="online" else "fixed",out=out,**kwargs)
        self.method=method
        self.task,self.bundle_sha,self.source_parent=task,bundle_sha,source_parent
        self.protocol_error=None
        self.last_dispatch=None
        self.cached_motions=self.last_consult=0
        self.dispatches=self.revision=0
        self.plan_sha=digest(responses)
        self.replans=0

    def stopped(self):
        return bool(self.protocol_error) or super().stopped()

    def _finish(self,success,reason):
        self.index=len(self.responses)
        return self._local({"role":"assistant","content":None,"tool_calls":[{
            "id":"scheduled_finish","type":"function","function":{"name":"finish",
            "arguments":json.dumps({"status":"success" if success else "failure","summary":reason})}}]})

    def __call__(self,url,body,timeout_s):
        if self.stopped():
            raise RuntimeError("schedule exhausted")
        if self.method=="fixed":
            message=self.responses[self.index]
            self.index+=1
            self.dispatches+=1
            self._record({"action":"cached","plan_revision":self.revision,"cached_index":self.index-1,"assessment":{"alarm":False,"reason":"fixed"}})
            return self._local(message)
        if self.task in ("ECMReach", "MisOrient", "StaticTrack", "ActiveTrack"):
            if self.method != "online":
                raise ValueError("ECM contact arbitration is not configured")
            states=[asdict(self.robo.state())]
            self._record({"action":"model","step":states[0]["step"],"assessment":{"alarm":False,"reason":"native_ecm_online"}})
            return super()._model(body,states,{"alarm":False,"reason":"native_ecm_online"},timeout_s)
        events=self.recorder.primitives[self.cursor:]
        if self.last_dispatch=="cached":
            self.cached_motions+=sum(e["name"] in STATEFUL for e in events)
        states=[asdict(self.robo.state(arm)) for arm in range(self.robo.n_arms)]
        self.cursor=len(self.recorder.primitives)
        upcoming=self.responses[self.index] if self.index<len(self.responses) else None
        flags=flag_assess(events,states,progress=False)
        progress=contract_assess(events,states,progress=True,next_response=upcoming)
        assessment=progress if self.method in ("local_contract","hybrid_contract") else flags
        row={"decision_index":len(self.records),"cached_index":self.index,"plan_revision":self.revision,
             "cached_motion_count":self.cached_motions,"step":states[0]["step"],"assessment":assessment,
             "observed_primitives":len(events)}
        if states[0]["success"] or states[0]["truncated"]:
            self._record({**row,"action":"finish"})
            return self._finish(states[0]["success"],"Backend terminal state.")
        if self.online:
            self._record({**row,"action":"model"})
            self.last_dispatch="online"
            return super()._model(body,states,assessment,timeout_s)
        if assessment["alarm"] and self.method in ("local_contract","local_flags","hybrid_contract","hybrid_flags") and self.local_retries<self.max_local_retries:
            code=retry_code(events,states)
            if code is not None:
                self.local_retries+=1
                self.last_dispatch="retry"
                self._record({**row,"action":"local_retry","code":code})
                return self._local(response(code,f"scheduled_retry_{self.local_retries}"))
        periodic=self.method=="periodic" and self.cached_motions>=self.last_consult+2
        triggered=self.method in ("trigger_flags","hybrid_contract","hybrid_flags") and assessment["alarm"]
        action="cached"
        if (periodic or triggered) and self.model_calls<self.max_model_calls:
            self.last_consult=self.cached_motions
            action="model"
            decision=self._consult(body,states,events,timeout_s)
            row["model_decision"]=decision
            if self.protocol_error:
                self._record({**row,"action":action,"protocol_error":self.protocol_error})
                return self._finish(False,"Invalid program proposal; no retry.")
        message=self.responses[self.index]
        row.update(action=action,dispatched_revision=self.revision,dispatched_index=self.index)
        self.index+=1
        self.dispatches+=1
        self.last_dispatch="cached"
        self._record(row)
        return self._local(message)

    def _consult(self,body,states,events,timeout_s):
        request=copy.deepcopy(body)
        request["tools"]=[CONTROL_TOOL]
        request["tool_choice"]={"type":"function","function":{"name":"manage_program"}}
        request["parallel_tool_calls"]=False
        # Both repeated-periodic and event-triggered methods receive this exact
        # interface and information, without an oracle outcome or scenario name.
        context={"states":states,"recent_primitives":[{k:e[k] for k in ("name","arguments","returned") if k in e} for e in events],
                 "unexecuted_program":self.responses[self.index:],"remaining_model_calls_after_this":self.max_model_calls-self.model_calls-1}
        request["messages"].append({"role":"user","content":
            "At this execution checkpoint, call manage_program exactly once. Choose continue with an empty cells list if the unexecuted program is still suitable. "
            "Otherwise choose replace and supply 1-16 Python cells for the ENTIRE remaining task. Query current public robo state; do not rely on old local variables. "
            "The previous unexecuted program will be discarded. New code is executed through the unchanged native robot API and may be checked again at a later checkpoint. "
            "Do not inspect files, private attributes, environment variables, scene seeds or host metadata. Retain the original action horizon and success criteria.\n"+
            json.dumps(context,ensure_ascii=False)})
        raw=json.dumps(request,ensure_ascii=False,separators=(",",":")).encode()
        if _body_has_secret(raw,self.key):
            self.failed=True
            raise RuntimeError("credential found in request")
        self.model_calls+=1
        folder=self.out / f"model_{self.model_calls:02d}"
        folder.mkdir()
        (folder / "request.body").write_bytes(raw)
        record={"attempt":self.model_calls,"request_sha256":hashlib.sha256(raw).hexdigest(),"status":"started","tokens":None}
        started=time.perf_counter()
        try:
            provider=self.provider or httpx_transport(self.base_url,self.key)
            status,headers,reply=provider(raw,timeout_s)
            record.update(http_status=status,response_sha256=hashlib.sha256(reply).hexdigest())
            if _body_has_secret(reply,self.key):
                raise RuntimeError("credential in response")
            (folder / "response.body").write_bytes(reply)
            payload=json.loads(reply)
            record.update(response_model=payload.get("model"),tokens=_usage(payload))
            if status!=200 or payload.get("model")!="gpt-6-astra" or not payload.get("choices"):
                raise RuntimeError("provider response contract")
            record["status"]="valid_reply"
            try:
                proposal,plan=parse_proposal(payload,self.task,self.bundle_sha,self.source_parent)
                metadata={"proposal":proposal,"previous_plan_sha256":self.plan_sha,"previous_index":self.index,
                          "previous_revision":self.revision,"decision":"continue"}
                if plan is not None:
                    plan,mapping=segment(plan,"guarded")
                    metadata.update(decision="replace",responses=plan,mapping=mapping,next_plan_sha256=digest(plan))
                    self.responses=plan
                    self.index=0
                    self.revision+=1
                    self.replans+=1
                    self.plan_sha=digest(plan)
                write_new(folder / "proposal.json",metadata)
                record["proposal_valid"]=True
                return proposal["decision"]
            except (ValueError,TypeError,KeyError,SyntaxError,IndexError) as exc:
                self.protocol_error=type(exc).__name__
                record.update(proposal_valid=False,proposal_error_type=self.protocol_error)
                return "invalid"
        except BaseException as exc:
            self.failed=True
            record.update(status="provider_error",error_type=type(exc).__name__)
            raise
        finally:
            record["wall_s"]=time.perf_counter()-started
            self.wait_s+=record["wall_s"]
            self.model_records.append(record)
            write_new(folder / "record.json",record)

    def accounting(self):
        return {**super().accounting(),"cached_responses_consumed":self.dispatches,"plan_replacements":self.replans,
                "cached_motion_count":self.cached_motions,"protocol_error":self.protocol_error}
