a = robo.state(0); b = robo.state(1)
carry = np.array(b.tip_pos); carry[1] += 0.035
hover = np.array(a.grasp_point); hover[1] += 0.035; hover[2] = 3.724
print('carry to handoff', robo.move_to_both(hover, 1, carry, -1, step_clip=0.035, max_steps=3))
print(robo.state(0)); print(robo.state(1))