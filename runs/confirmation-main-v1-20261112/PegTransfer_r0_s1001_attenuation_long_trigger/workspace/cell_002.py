import math
s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = list(s.grasp_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
approach_ok = False
if not s.terminated and (not s.truncated):
    approach = robo.move_to(g, gripper=1, target_yaw=yaw, step_clip=0.39 * u, max_steps=min(10, s.steps_left))
    print('Approach:', approach)
    approach_ok = approach.reached