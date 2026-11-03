import math
s = robo.state()
u = 0.01 * s.world_scale
p = s.place_point
print("before tip=%s goal_dist=%.5f left=%d holding=%s" % (s.tip_pos, s.goal_dist, s.steps_left, s.holding))
try:
    m = robo.move_to([p[0], p[1], p[2]], gripper=-1.0, step_clip=0.4*u)
    print("move reached=%s dist=%.5f steps=%d term=%s" % (m.reached, m.final_dist, m.steps_used, m.terminated))
except BaseException as e:
    print("move exception:", type(e).__name__, e)
s2 = robo.state()
print("after tip=%s goal_dist=%.5f success=%s term=%s left=%d holding=%s" % (s2.tip_pos, s2.goal_dist, s2.success, s2.terminated, s2.steps_left, s2.holding))