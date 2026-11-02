import math
import numpy as np


def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print(f"start tip={s.tip_pos} goal={s.desired_goal} dist={s.goal_dist} left={s.steps_left}")

    goal = tuple(s.desired_goal)
    tip = tuple(s.tip_pos)

    # Nothing to grasp: pure reaching task.
    # Hover above the goal first, then descend onto it.
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]

    try:
        # Fast free-space move to the hover point, keeping whatever yaw we have.
        m = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u, max_steps=20)
        print(f"hover reached={m.reached} dist={m.final_dist} at={m.final_xyz}")

        # Slow, precise final descent onto the goal point.
        m = robo.move_to(list(goal), gripper=1.0, step_clip=0.3 * u, max_steps=20)
        print(f"descend reached={m.reached} dist={m.final_dist} at={m.final_xyz}")

        s2 = robo.state()
        print(f"after: goal_dist={s2.goal_dist} success={s2.success} left={s2.steps_left}")

        # If not yet within tolerance, nudge directly at the goal with a tight step.
        if not s2.success and s2.steps_left > 2:
            m = robo.move_to(list(goal), gripper=1.0, step_clip=0.3 * u, max_steps=10)
            print(f"retry reached={m.reached} dist={m.final_dist}")
    except BaseException:
        # EpisodeFinished or any terminal signal: nothing more to do.
        raise
