

def sl_f_0bc3e8ede50edd92_v0(arg0, arg1, arg2):
    print(robo.move_to([arg0[0], arg0[1], arg0[2] + 2.5 * arg2], gripper=1, target_yaw=arg1.object_yaw, step_clip=0.8 * arg2, max_steps=12))
    return ()

def sl_call_0bc3e8ede50edd92(arg0, arg1, arg2):
    return sl_f_0bc3e8ede50edd92_v0(arg0, arg1, arg2)

def sl_f_1bb7262784d32453_v0():
    print(robo.set_gripper(True, steps=4))
    return ()

def sl_call_1bb7262784d32453():
    return sl_f_1bb7262784d32453_v0()

def sl_f_25628c7de37943e7_v0(arg0, arg1):
    print(robo.move_to([arg0[0], arg0[1], arg0[2] + 3.5 * arg1], gripper=-1, max_steps=12))
    return ()

def sl_call_25628c7de37943e7(arg0, arg1):
    return sl_f_25628c7de37943e7_v0(arg0, arg1)

def sl_f_2c67fc6683c27d0d_v0(arg0, arg1, arg2):
    print(robo.move_to(arg0.tolist(), gripper=1, target_yaw=arg1.object_yaw, step_clip=0.3 * arg2, max_steps=12))
    return ()

def sl_call_2c67fc6683c27d0d(arg0, arg1, arg2):
    return sl_f_2c67fc6683c27d0d_v0(arg0, arg1, arg2)

def sl_f_72599c4d15ef629e_v0(arg0, arg1):
    print(robo.move_to(arg0.tolist(), gripper=-1, step_clip=0.4 * arg1, max_steps=5))
    return ()

def sl_call_72599c4d15ef629e(arg0, arg1):
    return sl_f_72599c4d15ef629e_v0(arg0, arg1)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.desired_goal)
print('Plan: hover and align ~8 steps, descend ~9, close 4, lift ~9, goal ~3; total ~33.')
sl_call_0bc3e8ede50edd92(g, s, u)