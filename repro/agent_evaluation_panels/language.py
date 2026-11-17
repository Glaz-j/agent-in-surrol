"""Two meaning-preserving instruction rewrites per task; no extra solution hints."""
from repro.paired.suite import TASKS

_PSM = TASKS[:6]
ORIGINAL = {task: f"{task}: drive the tool tip so the tracked point reaches the goal" for task in _PSM}
ORIGINAL.update({
    "ECMReach": "ECMReach: drive the endoscope end effector onto the target point",
    "MisOrient": "MisOrient: roll the endoscope until its view is no longer rotated",
    "StaticTrack": "StaticTrack: keep the target cube's centroid at the image centre",
    "ActiveTrack": "ActiveTrack: follow the moving target cube and keep it centred",
})
REWRITES = {task: (
    f"{task}: move the tool tip until the tracked point reaches the goal",
    f"{task}: bring the tracked point to the goal by moving the tool tip",
) for task in _PSM}
REWRITES.update({
    "ECMReach": ("ECMReach: move the endoscope end effector to the target point",
                 "ECMReach: bring the endoscope end effector onto the target point"),
    "MisOrient": ("MisOrient: remove the rotation of the endoscopic view by rolling the endoscope",
                  "MisOrient: adjust the endoscope's roll so that its view is no longer rotated"),
    "StaticTrack": ("StaticTrack: maintain the target cube's centroid at the centre of the image",
                    "StaticTrack: keep the image centre aligned with the target cube's centroid"),
    "ActiveTrack": ("ActiveTrack: track the moving target cube while keeping it centred",
                    "ActiveTrack: keep the target cube centred as you follow its motion"),
})


def apply_instruction(backend, variant):
    """Update the task-language channel before the initial card is rendered."""
    if type(variant) is not int or variant not in (0, 1):
        raise ValueError("unregistered language variant")
    if backend.env_steps() != 0 or backend._task_language != ORIGINAL[backend.task]:
        raise ValueError("initial instruction differs; review before applying rewrite")
    original = backend._task_language
    # PSM retains emitted envelopes; ECM constructs them from live state.
    envelopes = getattr(backend, "_envelopes", ())
    for envelope in envelopes:
        if "task_language" in envelope and envelope["task_language"] != original:
            raise ValueError("cached instruction differs")
    backend._task_language = REWRITES[backend.task][variant]
    for envelope in envelopes:
        if "task_language" in envelope:
            envelope["task_language"] = backend._task_language
    return {"original": original, "rewritten": backend._task_language, "variant": variant,
            "task_id_retained": True, "task_knowledge_and_goal_fields_retained": True}
