s0 = robo.state(0); s1 = robo.state(1)
u = 0.01*robo.world_scale
tip0 = np.array(s0.tip_pos); ach0 = np.array(s0.achieved_goal); gp1 = np.array(s1.grasp_point)
E_target = np.array([gp1[0]-0.004, gp1[1], gp1[2]])   # needle far end at handoff
tgt0 = tip0 + (E_target - ach0)
print("u", u, "E_target", E_target, "tgt0", tgt0)
r = robo.move_to(list(tgt0), -1.0, arm=0, step_clip=0.035, max_steps=15)
print("move:", r)
sb = robo.state(0)
print("after drag: tip", sb.tip_pos, "achieved", sb.achieved_goal, "holding", sb.holding, "steps_left", sb.steps_left, "goal_dist", sb.goal_dist, "done", robo.done)