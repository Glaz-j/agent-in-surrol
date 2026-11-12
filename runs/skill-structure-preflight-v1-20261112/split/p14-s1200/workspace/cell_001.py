

def sl_f_38325d01cf5aad0c_v0():
    print('close', robo.set_gripper(True, steps=4))
    return ()

def sl_call_38325d01cf5aad0c():
    return sl_f_38325d01cf5aad0c_v0()

def sl_f_62ff660c3c32ac52_v0(arg0, arg1, arg2):
    print('descend', robo.move_to(arg1.tolist(), 1, target_yaw=arg0, step_clip=0.3 * arg2, max_steps=10))
    return ()

def sl_call_62ff660c3c32ac52(arg0, arg1, arg2):
    return sl_f_62ff660c3c32ac52_v0(arg0, arg1, arg2)

def sl_f_90c9a14327c51477_v0(arg0, arg1, arg2):
    print(robo.move_to([arg1[0], arg1[1], arg1[2] + 2.5 * arg2], 1, target_yaw=arg0, step_clip=0.8 * arg2, max_steps=16))
    return ()

def sl_call_90c9a14327c51477(arg0, arg1, arg2):
    return sl_f_90c9a14327c51477_v0(arg0, arg1, arg2)

def sl_f_d45031fc8333971c_v0(arg0, arg1):
    print('lift', robo.move_to([arg1[0], arg1[1], arg0], -1, max_steps=10))
    return ()

def sl_call_d45031fc8333971c(arg0, arg1):
    return sl_f_d45031fc8333971c_v0(arg0, arg1)

def sl_f_f0cc74d7ded2bb42_v0():
    print('release', robo.set_gripper(False, steps=5))
    return ()

def sl_call_f0cc74d7ded2bb42():
    return sl_f_f0cc74d7ded2bb42_v0()

def sl_f_f0f28290dfb203d7_v0(arg0, arg1):
    print('transport', robo.move_to([arg1[0], arg1[1], arg0], -1, step_clip=0.045, max_steps=11))
    return ()

def sl_call_f0f28290dfb203d7(arg0, arg1):
    return sl_f_f0f28290dfb203d7_v0(arg0, arg1)

s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
place = np.array(s.place_point)
high = g[2] + 3.5 * u
yaw = s.object_yaw + math.pi
print('plan hover/descent/close/lift/transport/drop; estimated 45 steps', 'high', high)
sl_call_90c9a14327c51477(yaw, g, u)