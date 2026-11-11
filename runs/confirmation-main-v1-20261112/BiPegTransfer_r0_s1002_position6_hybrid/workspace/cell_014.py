if active():
    a = robo.state(arm=0)
    near_grasp = np.linalg.norm(np.array(a.tip_pos) - np.array(a.grasp_point)) < 0.1 * u
    if near_grasp and a.jaw_opening < 0.5:
        print('Release donor', robo.set_gripper(False, arm=1, steps=min(2, robo.state().steps_left)))
        if active():
            b = robo.state(arm=1)
            print('Donor upward retreat', robo.move_to([b.tip_pos[0], b.tip_pos[1], hover_z], 1, arm=1, step_clip=u, max_steps=min(2, robo.state().steps_left)))