s0 = robo.state(0)
print("before last: tip", [round(v,4) for v in s0.tip_pos], "jaw", round(s0.jaw_opening,3),
      "obj", [round(v,4) for v in s0.object_pos], "goal_dist", round(s0.goal_dist,4), "left", s0.steps_left)
try:
    r = robo.move_to([2.800, 0.090, 3.540], gripper=-1.0, arm=0, step_clip=0.05, max_steps=1, tol=0.002)
    print("last drag:", r.reached, round(r.final_dist,4), "steps", r.steps_used,
          "final", [round(v,4) for v in r.final_xyz], "terminated", r.terminated)
except BaseException as e:
    print("exception:", type(e).__name__, e)
s0 = robo.state(0)
print("FINAL: obj", [round(v,4) for v in s0.object_pos], "desired", [round(v,4) for v in s0.desired_goal],
      "goal_dist", round(s0.goal_dist,4), "success", s0.success, "steps_left", s0.steps_left, "done", robo.done)