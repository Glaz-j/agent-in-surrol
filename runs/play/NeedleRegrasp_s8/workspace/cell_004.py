u = 0.01*robo.world_scale
g1 = robo.set_gripper(True, arm=1, steps=3)
print("close1:", g1)
s = robo.state(1)
print("after close: holding1", s.holding, "jaw1", round(s.jaw_opening,3), "grasp_constraint", g1.grasp_constraint, "blocked", g1.jaws_blocked)
t0 = robo.state(0).tip_pos
m = robo.move_to([t0[0]-0.15, t0[1], t0[2]], 1.0, arm=0, step_clip=0.8*u, max_steps=5)
print("psm1 retreat: reached", m.reached, "dist", round(m.final_dist,4), "steps", m.steps_used)
s0 = robo.state(0); s1 = robo.state(1)
print("tip0", tuple(round(v,4) for v in s0.tip_pos), "holding0", s0.holding, "jaw0", round(s0.jaw_opening,3))
print("tip1", tuple(round(v,4) for v in s1.tip_pos), "holding1", s1.holding, "jaw1", round(s1.jaw_opening,3))
print("ach", tuple(round(v,4) for v in s0.achieved_goal), "obj", tuple(round(v,4) for v in s0.object_pos), "obj_yaw", round(s0.object_yaw,4))
print("grasp1", tuple(round(v,4) for v in s1.grasp_point), "des", tuple(round(v,4) for v in s0.desired_goal), "gdist", round(s0.goal_dist,4))
print("step", s0.step, "left", s0.steps_left, "terminated", s0.terminated)