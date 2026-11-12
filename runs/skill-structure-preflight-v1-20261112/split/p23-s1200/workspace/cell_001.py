

def sl_f_02e93bc9605a4176_v0(arg0, arg1):
    print('Lift', robo.move_to(arg0 + [0, 0, 3.5 * arg1], gripper=-1, max_steps=11))
    return ()

def sl_call_02e93bc9605a4176(arg0, arg1):
    return sl_f_02e93bc9605a4176_v0(arg0, arg1)

def sl_f_65074b669df4dbcb_v0(arg0, arg1, arg2):
    print('Transport', robo.move_to([arg0[0], arg0[1], arg2[2] + 3.5 * arg1], gripper=-1, step_clip=0.8 * arg1, max_steps=10))
    return ()

def sl_call_65074b669df4dbcb(arg0, arg1, arg2):
    return sl_f_65074b669df4dbcb_v0(arg0, arg1, arg2)

def sl_f_9dc3324f16bde267_v0():
    print('Close', robo.set_gripper(True, steps=4))
    return ()

def sl_call_9dc3324f16bde267():
    return sl_f_9dc3324f16bde267_v0()

def sl_f_cb464bfa653578d8_v0(arg0, arg1):
    print(robo.move_to(arg0 + [0, 0, 2.5 * arg1], gripper=1, step_clip=0.8 * arg1, max_steps=13))
    return ()

def sl_call_cb464bfa653578d8(arg0, arg1):
    return sl_f_cb464bfa653578d8_v0(arg0, arg1)

def sl_f_e01495f7b21f8681_v0(arg0, arg1):
    print('Descend', robo.move_to(arg0, gripper=1, step_clip=0.3 * arg1, max_steps=10))
    return ()

def sl_call_e01495f7b21f8681(arg0, arg1):
    return sl_f_e01495f7b21f8681_v0(arg0, arg1)

def sl_f_f5243cf7f25d91ad_v0(arg0, arg1):
    print('Goal', robo.move_to(arg0, gripper=-1, step_clip=0.4 * arg1, max_steps=6))
    return ()

def sl_call_f5243cf7f25d91ad(arg0, arg1):
    return sl_f_f5243cf7f25d91ad_v0(arg0, arg1)

s = robo.state()
print(s)
g = np.array(s.grasp_point)
goal = np.array(s.place_point)
u = 0.01 * s.world_scale
print('Plan: hover ~10, descent ~9, close 4, lift ~9, transport ~8, final ~3; under 50 steps.')
sl_call_cb464bfa653578d8(g, u)