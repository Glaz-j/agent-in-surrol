"""Robot-aware wording for the parts of PyRUA-Lean's prompt that assume LIBERO.

``pyrualean.arms.IMAGE_NOTES["on-motion"]`` says *"the two current camera images
(agentview and wrist) are attached"*.  That is LIBERO's camera set; SurRoL's PSM
has no camera at all and its ECM has exactly one (``endoscope``).  A policy
author told to expect two images that never arrive wastes turns looking for
them, so the plugin rewrites that one sentence to describe the robot it is
actually driving.

``arms.build_prompt`` reads the dictionary at call time
(``IMAGE_NOTES[images].format(show_examples=...)``), so assigning here is
enough.  One process drives one robot, so a global edit is safe.
"""

from __future__ import annotations

__all__ = ["adapt_image_note"]


def adapt_image_note(cameras: tuple[str, ...]) -> None:
    """Rewrite the ``on-motion`` image sentence for a robot with ``cameras``."""
    from pyrualean import arms

    if cameras:
        shown = " and ".join(f"`{name}`" for name in cameras)
        note = (
            f"Whenever the robot moved during the call, the current image of {shown} "
            "is attached as well.  Write short cells when you need to look before "
            "deciding, and loops when you do not."
        )
    else:
        note = (
            "This robot has no camera, so no images are ever attached: every decision "
            "has to come from the numbers the primitives return."
        )
    arms.IMAGE_NOTES["on-motion"] = note