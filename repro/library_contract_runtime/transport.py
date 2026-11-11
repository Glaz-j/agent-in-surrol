"""Change only information about the existing checker, preserving execution logic."""
import copy
import json
from repro.library_runtime.transport import LibraryTransport as OriginalTransport
from repro.repair.candidate import ALLOWED_MODULES, STATIC_CHECK_LIMITATIONS, STATIC_CHECK_VERSION, _CASE_NAMES, _FORBIDDEN


def static_contract():
    return {"static_check_version": STATIC_CHECK_VERSION, "static_checker_limits": STATIC_CHECK_LIMITATIONS,
            "native_allowed_computation_modules": sorted(ALLOWED_MODULES),
            "forbidden_policy_names_and_attributes": sorted(_FORBIDDEN),
            "forbidden_case_identity_names": sorted(_CASE_NAMES)}


class LibraryTransport(OriginalTransport):
    def fresh_code(self, body, ctx, timeout_s):
        body = copy.deepcopy(body)
        body["messages"].append({"role": "user", "content":
            "The helper must satisfy the same static contract supplied when generating the reusable library:\n"
            + json.dumps(static_contract(), ensure_ascii=False)})
        return super().fresh_code(body, ctx, timeout_s)
