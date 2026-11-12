

def sl_f_45c5d64760bb206f_v0(arg0, arg1):
    print('Descend', robo.move_to(arg0.tolist(), gripper=1, step_clip=0.3 * arg1, max_steps=12))
    return ()

def sl_call_45c5d64760bb206f(arg0, arg1):
    return sl_f_45c5d64760bb206f_v0(arg0, arg1)

def sl_f_68a19a3254a4ac08_v0(arg0, arg1):
    print(robo.move_to([arg0[0], arg0[1], arg0[2] + 2.5 * arg1], gripper=1, step_clip=0.8 * arg1, max_steps=12))
    return ()

def sl_call_68a19a3254a4ac08(arg0, arg1):
    return sl_f_68a19a3254a4ac08_v0(arg0, arg1)

def sl_f_9dc3324f16bde267_v0():
    print('Close', robo.set_gripper(True, steps=4))
    return ()

def sl_call_9dc3324f16bde267():
    return sl_f_9dc3324f16bde267_v0()

def sl_f_c6ced8de4e23a70c_v0(arg0, arg1):
    print('Goal', robo.move_to(arg0.tolist(), gripper=-1, step_clip=0.4 * arg1, max_steps=8))
    return ()

def sl_call_c6ced8de4e23a70c(arg0, arg1):
    return sl_f_c6ced8de4e23a70c_v0(arg0, arg1)

def sl_f_d5aae2f722fc5b52_v0(arg0, arg1, arg2):
    print('Translate', robo.move_to([arg1[0], arg1[1], arg0], gripper=-1, step_clip=0.8 * arg2, max_steps=8))
    return ()

def sl_call_d5aae2f722fc5b52(arg0, arg1, arg2):
    return sl_f_d5aae2f722fc5b52_v0(arg0, arg1, arg2)

def sl_f_eeaff979cc3cff0a_v0(arg0, arg1):
    print('Lift', robo.move_to([arg1[0], arg1[1], arg0], gripper=-1, max_steps=12))
    return ()

def sl_call_eeaff979cc3cff0a(arg0, arg1):
    return sl_f_eeaff979cc3cff0a_v0(arg0, arg1)

s = robo.state()
print(s)
g = np.array(s.grasp_point)
u = 0.01 * s.world_scale
goal = np.array(s.place_point)
high = g[2] + 3.5 * u
print('Plan: hover ~9, descent ~9, close 4, lift ~9, transport ~4, goal ~3 steps; total ~38.')
sl_call_68a19a3254a4ac08(g, u)