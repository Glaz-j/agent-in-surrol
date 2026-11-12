import numpy as np

def active():
    current = robo.state()
    return not current.terminated and not current.truncated and current.steps_left > 0

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.desired_goal)
if active():
    print(robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1, target_yaw=s.object_yaw, step_clip=0.8*u, max_steps=12))
if active():
    print(robo.move_to(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.3*u, max_steps=12))
if active():
    print(robo.set_gripper(True, steps=4))
if active():
    print(robo.move_to([g[0], g[1], g[2] + 3.5*u], gripper=-1, max_steps=12))
print(robo.state())
if active():
    current = robo.state()
    delivery_target = goal + np.array(current.tip_pos) - np.array(current.achieved_goal)
    print(robo.move_to(delivery_target.tolist(), gripper=-1, step_clip=0.4*u, max_steps=5))
print(robo.state())