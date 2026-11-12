

def sl_f_0bc3e8ede50edd92_v0(arg0, arg1, arg2):
    print(robo.move_to([arg0[0], arg0[1], arg0[2] + 2.5 * arg2], gripper=1, target_yaw=arg1.object_yaw, step_clip=0.8 * arg2, max_steps=12))
    return ()

def sl_call_0bc3e8ede50edd92(arg0, arg1, arg2):
    return sl_f_0bc3e8ede50edd92_v0(arg0, arg1, arg2)

def sl_f_617ea68c6ed75a74_v0(arg0, arg1, arg2):
    print('Transport', robo.move_to([arg1[0], arg1[1], arg0], gripper=-1, step_clip=0.8 * arg2, max_steps=8))
    return ()

def sl_call_617ea68c6ed75a74(arg0, arg1, arg2):
    return sl_f_617ea68c6ed75a74_v0(arg0, arg1, arg2)

def sl_f_7cd238027c8aba21_v0(arg0, arg1, arg2):
    print('Descend', robo.move_to(arg0.tolist(), gripper=1, target_yaw=arg1.object_yaw, step_clip=0.3 * arg2, max_steps=12))
    return ()

def sl_call_7cd238027c8aba21(arg0, arg1, arg2):
    return sl_f_7cd238027c8aba21_v0(arg0, arg1, arg2)

def sl_f_9dc3324f16bde267_v0():
    print('Close', robo.set_gripper(True, steps=4))
    return ()

def sl_call_9dc3324f16bde267():
    return sl_f_9dc3324f16bde267_v0()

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
print('Plan: hover/align ~7 steps, descent ~9, close 4, lift ~9, carry ~4; under 50.')
sl_call_0bc3e8ede50edd92(g, s, u)