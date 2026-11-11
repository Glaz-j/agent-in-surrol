if grasp_ready and (not s.terminated) and (not s.truncated):
    print('Close:', robo.set_gripper(True, steps=3))