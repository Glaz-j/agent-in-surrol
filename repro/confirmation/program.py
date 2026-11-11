from repro.deployment.program import configuration as development_configuration
from repro.deployment.program import parameterize, verify_source, POLICIES, ECM_TASKS


def configuration(task, policy):
    config = development_configuration(task, policy)
    if policy == "online":
        config = {**config, "model_call_cap": 40}
    return config
