"""Unmodified native request bodies online; explicit checker rules for replanners."""
import copy
import hashlib
import json
import time

from repro.deployment.transport import ScheduledTransport as DevelopmentTransport
from repro.library_contract_runtime.transport import static_contract
from repro.repair.generation import _body_has_secret, _usage, httpx_transport
from repro.offline.bundle import write_new


CONTRACT_MARKER = "Program replacements must satisfy this explicit static-check contract:\n"


class ScheduledTransport(DevelopmentTransport):
    def __call__(self, url, body, timeout_s):
        if self.method != "online":
            return super().__call__(url, body, timeout_s)
        if self.stopped():
            raise RuntimeError("native online budget exhausted")
        # No state query, cache, alarm or extra model message is injected here.
        self._record({"action": "model", "assessment": {"alarm": False, "reason": "native_request_passthrough"}})
        raw = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
        if _body_has_secret(raw, self.key):
            self.failed = True
            raise RuntimeError("credential in native request")
        self.model_calls += 1
        folder = self.out / f"model_{self.model_calls:02d}"
        folder.mkdir()
        (folder / "request.body").write_bytes(raw)
        record = {"attempt": self.model_calls, "request_sha256": hashlib.sha256(raw).hexdigest(),
                  "status": "started", "tokens": None}
        started = time.perf_counter()
        try:
            provider = self.provider or httpx_transport(self.base_url, self.key)
            status, headers, reply = provider(raw, timeout_s)
            record.update(http_status=status, response_sha256=hashlib.sha256(reply).hexdigest())
            if _body_has_secret(reply, self.key):
                raise RuntimeError("credential in native response")
            (folder / "response.body").write_bytes(reply)
            payload = json.loads(reply)
            record.update(response_model=payload.get("model"), tokens=_usage(payload))
            if status != 200 or payload.get("model") != "gpt-6-astra" or not payload.get("choices"):
                raise RuntimeError("native provider response contract")
            record["status"] = "valid_reply"
            return status, payload
        except BaseException as exc:
            self.failed = True
            record.update(status="provider_error", error_type=type(exc).__name__)
            raise
        finally:
            record["wall_s"] = time.perf_counter()-started
            self.wait_s += record["wall_s"]
            self.model_records.append(record)
            write_new(folder / "record.json", record)

    def _consult(self, body, states, events, timeout_s):
        body = copy.deepcopy(body)
        body["messages"].append({"role": "user", "content": CONTRACT_MARKER + json.dumps(static_contract(), ensure_ascii=False)})
        return super()._consult(body, states, events, timeout_s)
