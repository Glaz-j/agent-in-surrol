

def sl_f_25a2e62efac7928f_v0(arg0, arg1):
    print('Lift', robo.move_to([arg1[0], arg1[1], arg0], gripper=-1, max_steps=10))
    return ()

def sl_call_25a2e62efac7928f(arg0, arg1):
    return sl_f_25a2e62efac7928f_v0(arg0, arg1)

def sl_f_5bdf063aef02b8cf_v0(arg0, arg1, arg2):
    print('Descend', robo.move_to(arg0.tolist(), gripper=1, target_yaw=arg1.object_yaw, step_clip=0.3 * arg2, max_steps=10))
    return ()

def sl_call_5bdf063aef02b8cf(arg0, arg1, arg2):
    return sl_f_5bdf063aef02b8cf_v0(arg0, arg1, arg2)

def sl_f_90959a24a6ac7f7f_v0(arg0, arg1, arg2):
    print('Transport', robo.move_to([arg1[0], arg1[1], arg0], gripper=-1, step_clip=0.8 * arg2, max_steps=10))
    return ()

def sl_call_90959a24a6ac7f7f(arg0, arg1, arg2):
    return sl_f_90959a24a6ac7f7f_v0(arg0, arg1, arg2)

def sl_f_91f11b72015fd15c_v0(arg0, arg1, arg2):
    print(robo.move_to([arg1[0], arg1[1], arg1[2] + 2.5 * arg0], gripper=1, target_yaw=arg2.object_yaw, step_clip=arg0, max_steps=15))
    return ()

def sl_call_91f11b72015fd15c(arg0, arg1, arg2):
    return sl_f_91f11b72015fd15c_v0(arg0, arg1, arg2)

def sl_f_9dc3324f16bde267_v0():
    print('Close', robo.set_gripper(True, steps=4))
    return ()

def sl_call_9dc3324f16bde267():
    return sl_f_9dc3324f16bde267_v0()

def sl_f_a76410ab0324736d_v0():
    print('Release onto peg', robo.set_gripper(False, steps=6))
    return ()

def sl_call_a76410ab0324736d():
    return sl_f_a76410ab0324736d_v0()

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5 * u
print('Plan: hover/turn ~13, descend ~9, close 4, lift ~9, transfer ~8, release 6 = ~49 steps; free travel at full speed saves margin.')
sl_call_91f11b72015fd15c(u, g, s)