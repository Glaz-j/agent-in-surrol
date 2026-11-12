

def sl_f_13f2d6dd1bd4de35_v0(arg0, arg1):
    print(robo.move_to([arg0[0], arg0[1], arg0[2] + 1 * arg1], gripper=1, step_clip=1 * arg1, max_steps=15))
    return ()

def sl_call_13f2d6dd1bd4de35(arg0, arg1):
    return sl_f_13f2d6dd1bd4de35_v0(arg0, arg1)

def sl_f_ee1059495beca54c_v0(arg0, arg1):
    print(robo.move_to(arg0.tolist(), gripper=1, step_clip=0.4 * arg1, max_steps=8))
    return ()

def sl_call_ee1059495beca54c(arg0, arg1):
    return sl_f_ee1059495beca54c_v0(arg0, arg1)

s = robo.state()
print(s)
g = np.array(s.desired_goal)
u = 0.01 * s.world_scale
sl_call_13f2d6dd1bd4de35(g, u)