s = robo.state()
p = s.place_point
print('Transport', robo.move_to([p[0], p[1], s.tip_pos[2]], gripper=-1, step_clip=0.04, max_steps=9))
print(robo.state())
if not robo.done:
    print('Release and settle', robo.set_gripper(False, steps=min(6,robo.state().steps_left)))
print('Final state',robo.state())