

def sl_f_30cbde09655ecaf3_v0(arg0, arg1, arg2):
    print('Transport:', robo.move_to([arg1[0], arg1[1], arg0], gripper=-1, step_clip=0.8 * arg2, max_steps=6))
    return ()

def sl_call_30cbde09655ecaf3(arg0, arg1, arg2):
    return sl_f_30cbde09655ecaf3_v0(arg0, arg1, arg2)

def sl_f_31bd4d699f9a5405_v0():
    print('Close:', robo.set_gripper(True, steps=4))
    return ()

def sl_call_31bd4d699f9a5405():
    return sl_f_31bd4d699f9a5405_v0()

def sl_f_8d2168d9c57b30b7_v0(arg0, arg1, arg2):
    print(robo.move_to([arg0[0], arg0[1], arg0[2] + 2.5 * arg2], gripper=1, target_yaw=arg1.object_yaw, step_clip=0.8 * arg2, max_steps=14))
    return ()

def sl_call_8d2168d9c57b30b7(arg0, arg1, arg2):
    return sl_f_8d2168d9c57b30b7_v0(arg0, arg1, arg2)

def sl_f_c320186fc17164eb_v0(arg0, arg1, arg2):
    print('Descend:', robo.move_to(arg0.tolist(), gripper=1, target_yaw=arg1.object_yaw, step_clip=0.3 * arg2, max_steps=12))
    return ()

def sl_call_c320186fc17164eb(arg0, arg1, arg2):
    return sl_f_c320186fc17164eb_v0(arg0, arg1, arg2)

def sl_f_f1aaa4a3a1c4e49f_v0(arg0, arg1):
    print('Lift:', robo.move_to([arg1[0], arg1[1], arg0], gripper=-1, max_steps=12))
    return ()

def sl_call_f1aaa4a3a1c4e49f(arg0, arg1):
    return sl_f_f1aaa4a3a1c4e49f_v0(arg0, arg1)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.place_point)
high = g[2] + 3.5 * u
print('Plan: hover/align ~9 steps, descend ~9, close 4, lift ~9, translate ~3; total ~34.')
sl_call_8d2168d9c57b30b7(g, s, u)