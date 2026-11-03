s = robo.state()
u = 0.01 * s.world_scale
off = [s.achieved_goal[i] - s.tip_pos[i] for i in range(3)]
tgt = [s.desired_goal[i] - off[i] for i in range(3)]
print("offset:", off, "target tip:", tgt, "steps_left:", s.steps_left)
m = robo.move_to(tgt, gripper=-1.0, step_clip=0.4 * u)
print("place:", m)
s2 = robo.state()
print("final: goal_dist=", s2.goal_dist, "success=", s2.success, "terminated=", s2.terminated,
      "holding=", s2.holding, "tip=", s2.tip_pos, "achieved=", s2.achieved_goal, "steps_left=", s2.steps_left)