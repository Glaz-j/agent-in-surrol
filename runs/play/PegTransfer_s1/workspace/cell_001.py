import math
s = robo.state()
u = 0.01 * s.world_scale
print("task:", robo.task, "| n_arms:", s.n_arms, "| world_scale:", s.world_scale, "| u =", u)
print("tip:", [round(v,5) for v in s.tip_pos])
print("euler:", [round(v,5) for v in s.tip_euler])
print("jaw_opening:", s.jaw_opening)
print("object_pos:", s.object_pos, "object_yaw:", s.object_yaw)
print("grasp_point:", s.grasp_point)
print("place_point:", s.place_point)
print("desired_goal:", s.desired_goal, "achieved_goal:", s.achieved_goal)
print("goal_dist:", s.goal_dist, "steps_left:", s.steps_left, "holding:", s.holding)
g = s.grasp_point; p = s.place_point
def d3(a,b): return math.sqrt(sum((a[i]-b[i])**2 for i in range(3)))
hover = [g[0], g[1], g[2]+2.5*u]
print("hover:", [round(v,5) for v in hover], "start->hover dist:", round(d3(hover, s.tip_pos),5))
print("high_z:", round(g[2]+3.5*u,5), "carry dist xy:", round(math.hypot(p[0]-g[0], p[1]-g[1]),5))
tyaw = (s.object_yaw + math.pi + math.pi) % (2*math.pi) - math.pi
print("tip yaw:", round(s.tip_euler[2],5), "target yaw (obj+pi):", round(tyaw,5), "err:", round(abs(s.tip_euler[2]-tyaw),5))
print("est steps: travel", math.ceil(d3(hover,s.tip_pos)/(1.0*u)), "desc", math.ceil(2.5*u/(0.5*u)), "+close4 +lift", math.ceil(3.5*u/(0.7*u)), "+carry", math.ceil(math.hypot(p[0]-g[0],p[1]-g[1])/(0.7*u)), "+release6")