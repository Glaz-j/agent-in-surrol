s0 = robo.state(0); s1 = robo.state(1)
u = 0.01 * s0.world_scale
print('u', u, 'task', robo.task, 'n_arms', robo.n_arms, 'world_scale', robo.world_scale, 'done', robo.done)
def V(v):
    return None if v is None else tuple(round(float(x),4) for x in v)
for tag, s in (('A0', s0), ('A1', s1)):
    print(tag, 'step', s.step, 'left', s.steps_left, 'arm', s.arm, 'n_arms', s.n_arms)
    print(tag, 'tip', V(s.tip_pos), 'euler', V(s.tip_euler), 'jaw', round(float(s.jaw_opening),4))
    print(tag, 'obj', V(s.object_pos), 'oyaw', round(float(s.object_yaw),4) if s.object_yaw is not None else None)
    print(tag, 'grasp', V(s.grasp_point))
    print(tag, 'ach', V(s.achieved_goal), 'des', V(s.desired_goal))
    print(tag, 'place', V(s.place_point))
    print(tag, 'gdist', round(float(s.goal_dist),4), 'holding', s.holding, 'success', s.success, 'term', s.terminated)
if s0.grasp_point and s0.achieved_goal:
    print('grasp-ach', V([s0.grasp_point[i]-s0.achieved_goal[i] for i in range(3)]))
if s0.place_point and s0.desired_goal:
    print('place-des', V([s0.place_point[i]-s0.desired_goal[i] for i in range(3)]))
if s1.place_point and s1.desired_goal:
    print('place1-des', V([s1.place_point[i]-s1.desired_goal[i] for i in range(3)]))
if s1.grasp_point and s1.achieved_goal:
    print('grasp1-ach', V([s1.grasp_point[i]-s1.achieved_goal[i] for i in range(3)]))