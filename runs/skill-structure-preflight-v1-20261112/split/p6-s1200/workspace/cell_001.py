

def sl_f_1bb7262784d32453_v0():
    print(robo.set_gripper(True, steps=4))
    return ()

def sl_call_1bb7262784d32453():
    return sl_f_1bb7262784d32453_v0()

def sl_f_4dcb06e5d68c3e74_v0(arg0, arg1, arg2):
    print(robo.move_to([arg1[0], arg1[1], arg0], gripper=-1, step_clip=0.8 * arg2, max_steps=9))
    return ()

def sl_call_4dcb06e5d68c3e74(arg0, arg1, arg2):
    return sl_f_4dcb06e5d68c3e74_v0(arg0, arg1, arg2)

def sl_f_9b45a8a9bccbf4dc_v0():
    print(robo.set_gripper(False, steps=6))
    return ()

def sl_call_9b45a8a9bccbf4dc():
    return sl_f_9b45a8a9bccbf4dc_v0()

def sl_f_a672a2e3ef1c5dbb_v0(arg0, arg1):
    print(robo.move_to([arg1[0], arg1[1], arg0], gripper=-1, max_steps=10))
    return ()

def sl_call_a672a2e3ef1c5dbb(arg0, arg1):
    return sl_f_a672a2e3ef1c5dbb_v0(arg0, arg1)

def sl_f_d50243878d913c98_v0(arg0, arg1, arg2):
    print(robo.move_to(arg1.tolist(), gripper=1, target_yaw=arg0, step_clip=0.3 * arg2, max_steps=10))
    return ()

def sl_call_d50243878d913c98(arg0, arg1, arg2):
    return sl_f_d50243878d913c98_v0(arg0, arg1, arg2)

def sl_f_f2b0b8966997dbf5_v0(arg0, arg1, arg2):
    print(robo.move_to([arg1[0], arg1[1], arg1[2] + 2.5 * arg2], gripper=1, target_yaw=arg0, step_clip=0.8 * arg2, max_steps=13))
    return ()

def sl_call_f2b0b8966997dbf5(arg0, arg1, arg2):
    return sl_f_f2b0b8966997dbf5_v0(arg0, arg1, arg2)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
print('Plan: hover and align ~10 steps; descend ~9; close 4; lift ~9; transport ~6; release 6. high=', high)
sl_call_f2b0b8966997dbf5(yaw, g, u)