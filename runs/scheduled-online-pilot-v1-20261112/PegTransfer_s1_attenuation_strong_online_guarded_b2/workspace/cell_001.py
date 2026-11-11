s = robo.state()
u = 0.01*s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
yaw = s.object_yaw + round((s.tip_euler[2]-s.object_yaw)/math.pi)*math.pi
high = min(g[2] + 3.5*u, 3.72)
def phase(label, target, grip, speed, limit, angle=None):
    if robo.state().terminated or robo.state().truncated:
        return None
    r = robo.move_to(list(target), gripper=grip, step_clip=speed, max_steps=min(limit,robo.state().steps_left), target_yaw=angle)
    print(label, r)
    return r
try:
    r = phase('Hover and align', [g[0],g[1],g[2]+2*u], 1, u, 15, yaw)
    if r is not None and r.reached:
        r = phase('Vertical grasp approach', g, 1, 0.5*u, 7, yaw)
        if r is not None and r.reached and not robo.done:
            print('Close', robo.set_gripper(True, steps=4))
            phase('Lift', [g[0],g[1],high], -1, 0.4*u, 11)
            print('After lift',robo.state())
            if robo.state().holding and not robo.done:
                r = phase('Transport above target peg', [p[0],p[1],high], -1, 0.8*u, max(1,robo.state().steps_left-6))
                if r is not None and r.reached and not robo.done:
                    print('Release and settle',robo.set_gripper(False,steps=min(6,robo.state().steps_left)))
except BaseException as e:
    print(type(e).__name__, str(e))
print('Final state',robo.state())