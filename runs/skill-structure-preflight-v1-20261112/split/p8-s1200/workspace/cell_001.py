

def sl_f_0480ee52ab19a4ed_v0():
    print(robo.set_gripper(False, arm=0, steps=6))
    return ()

def sl_call_0480ee52ab19a4ed():
    return sl_f_0480ee52ab19a4ed_v0()

def sl_f_15b6f24b8e65b67e_v0(arg0, arg1, arg2, arg3):
    print(robo.move_to_both(arg0, 1, arg1, 1, target_angle0=arg3.object_yaw + math.pi, target_angle1=arg2.object_yaw, step_clip=0.05, max_steps=8))
    return ()

def sl_call_15b6f24b8e65b67e(arg0, arg1, arg2, arg3):
    return sl_f_15b6f24b8e65b67e_v0(arg0, arg1, arg2, arg3)

def sl_f_1686167ba7ef977f_v0(arg0):
    print(robo.move_to(arg0, 1, arm=1, step_clip=0.025, max_steps=6))
    return ()

def sl_call_1686167ba7ef977f(arg0):
    return sl_f_1686167ba7ef977f_v0(arg0)

def sl_f_1ac21024273cf0d6_v0():
    print(robo.set_gripper(True, arm=1, steps=3))
    return ()

def sl_call_1ac21024273cf0d6():
    return sl_f_1ac21024273cf0d6_v0()

def sl_f_3fbdd32a43a43f1b_v0(arg0):
    print(robo.move_to([arg0[0], arg0[1], 3.725], 1, arm=0, target_yaw=robo.state(0).object_yaw + math.pi, step_clip=0.05, max_steps=3))
    return ()

def sl_call_3fbdd32a43a43f1b(arg0):
    return sl_f_3fbdd32a43a43f1b_v0(arg0)

def sl_f_49b4199fffe78b4d_v0(arg0):
    print(robo.move_to(arg0, 1, arm=0, step_clip=0.02, max_steps=3))
    return ()

def sl_call_49b4199fffe78b4d(arg0):
    return sl_f_49b4199fffe78b4d_v0(arg0)

def sl_f_6fc07e9bbc059feb_v0():
    print(robo.set_gripper(False, arm=1, steps=2))
    return ()

def sl_call_6fc07e9bbc059feb():
    return sl_f_6fc07e9bbc059feb_v0()

def sl_f_84e43c7149a47cb5_v0(arg0, arg1):
    print(robo.move_to([arg1[0], arg1[1], arg0], -1, arm=1, step_clip=0.035, max_steps=6))
    return ()

def sl_call_84e43c7149a47cb5(arg0, arg1):
    return sl_f_84e43c7149a47cb5_v0(arg0, arg1)

def sl_f_a8b6d8ae89622293_v0(arg0):
    print(robo.move_to([arg0.tip_pos[0], arg0.tip_pos[1], 3.725], 1, arm=1, step_clip=0.05, max_steps=2))
    return ()

def sl_call_a8b6d8ae89622293(arg0):
    return sl_f_a8b6d8ae89622293_v0(arg0)

def sl_f_c1a2b3bfa5310d12_v0(arg0, arg1):
    print(robo.move_to([arg0[0], arg0[1], arg1.tip_pos[2]], -1, arm=0, step_clip=0.035, max_steps=7))
    return ()

def sl_call_c1a2b3bfa5310d12(arg0, arg1):
    return sl_f_c1a2b3bfa5310d12_v0(arg0, arg1)

def sl_f_e270f792eba00599_v0(arg0, arg1):
    print(robo.move_to([arg1[0], -0.025, arg0], -1, arm=1, step_clip=0.035, max_steps=8))
    return ()

def sl_call_e270f792eba00599(arg0, arg1):
    return sl_f_e270f792eba00599_v0(arg0, arg1)

def sl_f_fb15919c790dff76_v0():
    print(robo.set_gripper(True, arm=0, steps=3))
    return ()

def sl_call_fb15919c790dff76():
    return sl_f_fb15919c790dff76_v0()

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)