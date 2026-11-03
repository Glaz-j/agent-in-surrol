a = robo.state(0); b = robo.state(1)
print("step", a.step, "left", a.steps_left, "term", a.terminated)
for n,s in (("arm0",a),("arm1",b)):
    print(n, "tip", tuple(round(v,4) for v in s.tip_pos), "euler", tuple(round(v,4) for v in s.tip_euler),
          "jaw", round(s.jaw_opening,3), "hold", s.holding)
    print("   obj", tuple(round(v,4) for v in s.object_pos), "obj_yaw", round(s.object_yaw,4) if s.object_yaw is not None else None,
          "grasp", tuple(round(v,4) for v in s.grasp_point))
print("achieved", tuple(round(v,4) for v in a.achieved_goal), "desired", tuple(round(v,4) for v in a.desired_goal),
      "goal_dist", round(a.goal_dist,5))
print("achieved-tip0", tuple(round(v-w,4) for v,w in zip(a.achieved_goal, a.tip_pos)))
print("achieved-tip1", tuple(round(v-w,4) for v,w in zip(a.achieved_goal, b.tip_pos)))
print("place", tuple(round(v,4) for v in a.place_point))
print("reach estimates: psm2 needs y<=0; needle at", tuple(round(v,4) for v in a.achieved_goal))