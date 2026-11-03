import math

def wrap(a):
    while a > math.pi: a -= 2*math.pi
    while a < -math.pi: a += 2*math.pi
    return a

s0 = robo.state()
u = 0.01 * s0.world_scale
g = s0.grasp_point
oy = s0.object_yaw
cur = s0.tip_euler[2]
# object_yaw + pi is the same grasp; pick the nearer equivalent to the current yaw
ty = min([oy, oy + math.pi, oy - math.pi], key=lambda c: abs(wrap(c - cur)))
print("u=%.4f g=%s object_yaw=%.4f current_yaw=%.4f target_yaw=%.4f (delta=%.3f rad)" %
      (u, g, oy, cur, ty, wrap(ty - cur)))

hover = [g[0], g[1], g[2] + 2.5*u]
plan_ok = True
try:
    m1 = robo.move_to(hover, 1.0, target_yaw=ty, step_clip=0.8*u, max_steps=15)
    print("HOVER:", m1)
    m2 = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=ty, step_clip=0.3*u, max_steps=15)
    print("DESCEND:", m2)
    gr = robo.set_gripper(True, steps=4)
    print("CLOSE:", gr)
    m3 = robo.move_to([g[0], g[1], g[2] + 3.5*u], -1.0, max_steps=15)
    print("LIFT:", m3)
except BaseException as e:
    if type(e).__name__ == "EpisodeFinished":
        print("EpisodeFinished during grasp phase:", e)
    else:
        raise

st = robo.state()
print("AFTER GRASP: step=%d steps_left=%d holding=%s jaw_opening=%.3f goal_dist=%.4f tip=%s done=%s" %
      (st.step, st.steps_left, st.holding, st.jaw_opening, st.goal_dist, st.tip_pos, robo.done))