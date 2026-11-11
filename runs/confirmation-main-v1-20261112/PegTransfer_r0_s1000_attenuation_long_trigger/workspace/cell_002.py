import numpy as np
s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
high = g[2] + 3.5 * u
if not s.terminated and (not s.truncated):
    approach = robo.move_to(g.tolist(), gripper=1, step_clip=0.5 * u, max_steps=min(9, s.steps_left))
    print('Approach:', approach)