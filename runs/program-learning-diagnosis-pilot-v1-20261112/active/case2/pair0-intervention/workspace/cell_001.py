import numpy as np
import math

def move(xyz, jaw, arm, speed, cap, yaw=None):
    s = robo.state(arm)
    if s.terminated or s.truncated or s.steps_left <= 0:
        return None
    result = robo.move_to(list(xyz), jaw, arm=arm, target_yaw=yaw, step_clip=speed, max_steps=min(cap, s.steps_left))
    print(result)
    return result

def grip(close, arm, steps):
    s = robo.state(arm)
    if s.terminated or s.truncated or s.steps_left <= 0:
        return
    result = robo.set_gripper(close, arm=arm, steps=min(steps, s.steps_left))
    print(result)

def run():
    s0 = robo.state(0)
    s1 = robo.state(1)
    print(s0)
    print(s1)
    if s0.terminated or s0.truncated or s0.steps_left <= 0:
        return
    u = 0.01 * s0.world_scale
    g0 = np.array(s0.grasp_point)
    g1 = np.array(s1.grasp_point)
    high = g1[2] + 3.0 * u
    hover_z0 = s0.tip_pos[2]
    retreat_z1 = s1.tip_pos[2]
    mid_y = 0.5 * (s0.tip_pos[1] + s1.tip_pos[1])
    handoff1 = np.array([g1[0], mid_y - 0.5 * u, high])
    hover0 = g0 + (handoff1 - g1)
    hover0[2] = hover_z0
    hover1 = g1 + np.array([0.0, 0.0, 1.6 * u])
    yaw0 = s0.object_yaw + math.pi
    yaw1 = s1.object_yaw
    print('plan', hover0, hover1, handoff1)
    print(robo.move_to_both(hover0.tolist(), 1, hover1.tolist(), 1, target_angle0=yaw0, target_angle1=yaw1, step_clip=u, max_steps=min(9, s0.steps_left)))
    move(g1.tolist(), 1, 1, 0.5 * u, 5, yaw1)
    grip(True, 1, 3)
    move([g1[0], g1[1], high], -1, 1, 0.5 * u, 7)
    print('after lift', robo.state(1))
    move(handoff1.tolist(), -1, 1, 0.7 * u, 8)
    print('after carry', robo.state(0), robo.state(1))
    live = robo.state(0)
    grab0 = np.array(live.grasp_point)
    move([grab0[0], grab0[1], hover_z0], 1, 0, u, 3, live.object_yaw + math.pi)
    move(grab0.tolist(), 1, 0, 0.4 * u, 3)
    grip(True, 0, 3)
    grip(False, 1, 2)
    print('after handoff', robo.state(0), robo.state(1))
    p1 = robo.state(1).tip_pos
    move([p1[0], p1[1], retreat_z1], 1, 1, 0.8 * u, 2)
    delivery = robo.state(0)
    if delivery.terminated or delivery.truncated or delivery.steps_left <= 0:
        return
    p = delivery.place_point
    delivery_z = delivery.tip_pos[2]
    transport_budget = delivery.steps_left - 6
    if transport_budget > 0:
        result = move([p[0], p[1], delivery_z], -1, 0, 0.7 * u, transport_budget)
        print('before release', robo.state(0))
        if result is not None and result.reached:
            grip(False, 0, 6)
    print('native final', robo.state(0))

run()
