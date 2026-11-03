import math
s = robo.state()
u = 0.01 * s.world_scale
print("task:", robo.task, "| n_arms:", robo.n_arms, "| world_scale:", s.world_scale, "| u:", u, "| done:", robo.done)
print("step:", s.step, "steps_left:", s.steps_left, "arm:", s.arm)
print("tip:", s.tip_pos)
print("euler:", s.tip_euler, "jaw:", s.jaw_opening)
print("object_pos:", s.object_pos, "object_yaw:", s.object_yaw)
print("grasp_point:", s.grasp_point, "place_point:", s.place_point)
print("achieved:", s.achieved_goal, "desired:", s.desired_goal)
print("goal_dist:", s.goal_dist, "holding:", s.holding, "success:", s.success, "terminated:", s.terminated)
if s.grasp_point and s.object_yaw is not None:
    g = s.grasp_point; oy = s.object_yaw; y0 = s.tip_euler[2]
    w = lambda a: (a + math.pi) % (2*math.pi) - math.pi
    ty = min([oy, oy+math.pi], key=lambda t: abs(w(t-y0)))
    print("yaw now", round(y0,4), "obj_yaw", round(oy,4), "best equivalent target", round(ty,4), "delta", round(w(ty-y0),4))
    print("hover target", [round(g[0],4), round(g[1],4), round(g[2]+2.5*u,4)])
    print("lift top", round(g[2]+3.5*u,4))
    D = [s.achieved_goal[i]-s.tip_pos[i] for i in range(3)]
    print("object-vs-tip offset at reset:", [round(v,4) for v in D])
    print("place-desired:", [round(s.place_point[i]-s.desired_goal[i],4) for i in range(3)])