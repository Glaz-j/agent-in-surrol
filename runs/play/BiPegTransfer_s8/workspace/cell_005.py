import math
u = 0.05
s0 = robo.state(0)
g = [float(v) for v in s0.grasp_point]
cy = s0.tip_euler[2]
cands = [float(s0.object_yaw), float(s0.object_yaw) + math.pi]
ty = min(cands, key=lambda a: abs((a - cy + math.pi) % (2*math.pi) - math.pi))
print("direct grab at", [round(v,4) for v in g], "yaw", round(ty,3), "from", [round(v,3) for v in s0.tip_pos], "left", s0.steps_left)

r1 = robo.move_to(g, 1.0, arm=0, target_yaw=ty, step_clip=1.0*u, max_steps=6)
print("grab:", r1.reached, round(r1.final_dist,4), "steps", r1.steps_used, "yawerr", round(r1.angle_error,3), "left", robo.state().steps_left)
print("   tip now", tuple(round(v,4) for v in robo.state(0).tip_pos))

if r1.reached:
    gc = robo.set_gripper(True, arm=0, steps=3)
    print("close0:", round(gc.jaw_opening_start,3), "->", round(gc.jaw_opening_final,3), "blocked", gc.jaws_blocked, "left", robo.state().steps_left)
    rl = robo.move_to([g[0], g[1], 3.66], -1.0, arm=0, step_clip=1.0*u, max_steps=3)
    print("lift:", rl.reached, round(rl.final_dist,4), "steps", rl.steps_used, "holding", robo.state(0).holding, "left", robo.state().steps_left)
    rc = robo.move_to([2.61404, 0.23568, 3.66], -1.0, arm=0, step_clip=1.0*u, max_steps=8)
    print("carry:", rc.reached, round(rc.final_dist,4), "steps", rc.steps_used, "holding", robo.state(0).holding, "left", robo.state().steps_left)
    gr = robo.set_gripper(False, arm=0, steps=5)
    print("release:", round(gr.jaw_opening_final,3), "left", robo.state().steps_left, "succ", robo.state(0).success, "gd", round(robo.state(0).goal_dist,4))
else:
    print("psm1 could not reach the bar (workspace limit)")
snap("end")