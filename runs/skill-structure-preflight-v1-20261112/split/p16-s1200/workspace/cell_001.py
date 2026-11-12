

def sl_f_0480ee52ab19a4ed_v0():
    print(robo.set_gripper(False, arm=0, steps=6))
    return ()

def sl_call_0480ee52ab19a4ed():
    return sl_f_0480ee52ab19a4ed_v0()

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

def sl_f_22517840f2dcbc24_v0():
    print(robo.move_to([2.65278, -0.02519, 3.725], 1, arm=1, step_clip=0.035, max_steps=3))
    return ()

def sl_call_22517840f2dcbc24():
    return sl_f_22517840f2dcbc24_v0()

def sl_f_443fddeca537f372_v0(arg0, arg1):
    print(robo.move_to([arg0[0], arg0[1], arg1.tip_pos[2]], -1, arm=0, step_clip=0.035, max_steps=11))
    return ()

def sl_call_443fddeca537f372(arg0, arg1):
    return sl_f_443fddeca537f372_v0(arg0, arg1)

def sl_f_6fc07e9bbc059feb_v0():
    print(robo.set_gripper(False, arm=1, steps=2))
    return ()

def sl_call_6fc07e9bbc059feb():
    return sl_f_6fc07e9bbc059feb_v0()

def sl_f_bf547f5312a30a71_v0(arg0, arg1):
    print(robo.move_to([arg1[0], arg1[1], arg0], -1, arm=1, step_clip=0.035, max_steps=7))
    return ()

def sl_call_bf547f5312a30a71(arg0, arg1):
    return sl_f_bf547f5312a30a71_v0(arg0, arg1)

def sl_f_d2b02af1b943b0e1_v0(arg0):
    print(robo.move_to(arg0, 1, arm=0, step_clip=0.02, max_steps=4))
    return ()

def sl_call_d2b02af1b943b0e1(arg0):
    return sl_f_d2b02af1b943b0e1_v0(arg0)

def sl_f_dc7d493bf3d83eb5_v0(arg0, arg1, arg2):
    print(robo.move_to([arg2[0], arg0, arg1], -1, arm=1, step_clip=0.035, max_steps=3))
    return ()

def sl_call_dc7d493bf3d83eb5(arg0, arg1, arg2):
    return sl_f_dc7d493bf3d83eb5_v0(arg0, arg1, arg2)

def sl_f_f0c08607802c64d4_v0(arg0, arg1):
    print(robo.move_to([arg0[0], arg0[1], 3.725], 1, arm=0, target_yaw=arg1.object_yaw + math.pi, step_clip=0.05, max_steps=4))
    return ()

def sl_call_f0c08607802c64d4(arg0, arg1):
    return sl_f_f0c08607802c64d4_v0(arg0, arg1)

def sl_f_f868462342044739_v0(arg0, arg1, arg2, arg3):
    print(robo.move_to_both(arg0, 1, arg1, 1, target_angle0=arg2, target_angle1=arg3, step_clip=0.05, max_steps=9))
    return ()

def sl_call_f868462342044739(arg0, arg1, arg2, arg3):
    return sl_f_f868462342044739_v0(arg0, arg1, arg2, arg3)

def sl_f_fb15919c790dff76_v0():
    print(robo.set_gripper(True, arm=0, steps=3))
    return ()

def sl_call_fb15919c790dff76():
    return sl_f_fb15919c790dff76_v0()

s0 = robo.state(0)
s1 = robo.state(1)
print(s0)
print(s1)