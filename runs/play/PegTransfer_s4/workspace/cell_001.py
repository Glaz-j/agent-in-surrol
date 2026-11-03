s = robo.state()
u = 0.01 * s.world_scale
print("seed state:", s)
g = list(s.grasp_point); p = list(s.place_point); dg = list(s.desired_goal)
print("u=%g g=%s place=%s desired=%s obj=%s" % (u, g, p, dg, s.object_pos))
ow = s.object_yaw
cur = s.tip_euler[2]
def wrap(a):
    return (a + math.pi) % (2*math.pi) - math.pi
alt = ow + math.pi
yaw_t = alt if abs(wrap(alt-cur)) < abs(wrap(ow-cur)) else ow
print("object_yaw", ow, "cur_yaw", cur, "chosen", yaw_t, "err", wrap(yaw_t-cur), "| place-vs-desired xy delta", (p[0]-dg[0], p[1]-dg[1]))

m1 = robo.move_to([g[0], g[1], g[2] + 2.5*u], 1.0, target_yaw=yaw_t, step_clip=0.8*u)
print("hover:", m1)
m2 = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=yaw_t, step_clip=0.3*u)
print("descend:", m2)
gr = robo.set_gripper(True, steps=4)
print("grip:", gr)
m3 = robo.move_to([g[0], g[1], g[2] + 3.5*u], -1.0)
print("lift:", m3)
s2 = robo.state()
print("AFTER LIFT: holding=%s step=%s left=%s obj=%s achieved=%s goal_dist=%s term=%s" % (s2.holding, s2.step, s2.steps_left, s2.object_pos, s2.achieved_goal, s2.goal_dist, s2.terminated))