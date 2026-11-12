import numpy as np
import math

def active():
    q = robo.state()
    return not q.terminated and not q.truncated and q.steps_left > 0

def run():
    s = robo.state()
    print('initial', s)
    u = 0.01 * s.world_scale
    g = np.array(s.grasp_point)
    p = np.array(s.place_point)
    high = g[2] + 3.5 * u
    yaw = s.object_yaw + math.pi
    if not active():
        return
    print('hover', robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1, target_yaw=yaw, step_clip=0.8*u, max_steps=min(13, robo.state().steps_left)))
    if not active():
        return
    print('descend', robo.move_to(g.tolist(), gripper=1, target_yaw=yaw, step_clip=0.3*u, max_steps=min(10, robo.state().steps_left)))
    if not active():
        return
    print('close', robo.set_gripper(True, steps=min(4, robo.state().steps_left)))
    if not active():
        return
    print('lift', robo.move_to([g[0], g[1], high], gripper=-1, max_steps=min(10, robo.state().steps_left)))
    print('after_lift', robo.state())
    if not active():
        return
    q = robo.state()
    offset = np.array(q.tip_pos) - np.array(q.achieved_goal)
    p = np.array(q.desired_goal) + offset
    print('placement_comparison', q.place_point, p.tolist())
    print('transport', robo.move_to([p[0], p[1], high], gripper=-1, step_clip=0.8*u, max_steps=min(9, q.steps_left)))
    if active():
        print('release', robo.set_gripper(False, steps=min(6, robo.state().steps_left)))

run()
print('native_final', robo.state())