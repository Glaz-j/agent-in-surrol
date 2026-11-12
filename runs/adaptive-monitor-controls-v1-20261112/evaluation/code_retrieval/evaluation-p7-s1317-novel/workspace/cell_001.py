import math

def run():
    s0 = robo.state(arm=0)
    if s0.terminated or s0.truncated:
        return
    s1 = robo.state(arm=1)
    u = 0.01*s0.world_scale
    p0 = list(s0.grasp_point)
    p1 = list(s1.grasp_point)
    p1[2] += 0.16*u
    pitch = -math.pi/6
    r = robo.move_to_both(p0, -1, p1, 1, target_angle0=pitch, target_angle1=pitch, step_clip=0.5*u, max_steps=15)
    if r.first.terminated or r.first.truncated:
        return
    q1 = robo.state(arm=1)
    g1 = list(q1.grasp_point)
    hover = [g1[0], g1[1], g1[2]+0.16*u]
    r = robo.move_to(hover, gripper=1, arm=1, target_pitch=pitch, step_clip=0.5*u, max_steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.move_to(g1, gripper=1, arm=1, target_pitch=pitch, step_clip=0.5*u, max_steps=3)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(True, arm=1, steps=4)
    if r.terminated or r.truncated:
        return
    r = robo.set_gripper(False, arm=0, steps=2)
    if r.terminated or r.truncated:
        return
    q0 = robo.state(arm=0)
    retreat = [q0.tip_pos[0]-2*u, q0.tip_pos[1], q0.tip_pos[2]]
    r = robo.move_to(retreat, gripper=1, arm=0, step_clip=0.5*u, max_steps=6)
    if r.terminated or r.truncated:
        return
    q1 = robo.state(arm=1)
    if q1.steps_left > 0:
        robo.move_to(list(q1.place_point), gripper=-1, arm=1, step_clip=0.5*u, max_steps=min(40, q1.steps_left))

run()
print(robo.state(arm=1))