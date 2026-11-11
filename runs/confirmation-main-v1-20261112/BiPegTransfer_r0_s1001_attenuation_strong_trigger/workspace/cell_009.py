if active() and robo.state(1).holding:
    a = robo.state(0)
    b = robo.state(1)
    carry = np.array(b.tip_pos)
    carry[1] += 0.3 * u - a.grasp_point[1]
    carry[1] = min(carry[1], -0.1 * u)
    move(carry, -1, 1, 0.7 * u, 4)
if active() and robo.state(1).holding:
    a = robo.state(0)
    handoff = np.array(a.grasp_point)
    hover = handoff.copy()
    hover[2] = min(ceiling, handoff[2] + 1.5 * u)
    yaw = a.object_yaw
    yaw += round((a.tip_euler[2] - yaw) / math.pi) * math.pi
    print(robo.move_to(list(hover), 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=min(3, robo.state().steps_left)))
    move(handoff, 1, 0, 0.4 * u, 5)
    error = np.linalg.norm(np.array(robo.state(0).tip_pos) - np.array(robo.state(0).grasp_point))
    if error < 0.16 * u:
        jaw(True, 0, 3)
        jaw(False, 1, 2)
print('Handoff state', robo.state(0), robo.state(1))