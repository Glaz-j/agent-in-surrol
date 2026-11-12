

def sl_f_24c7ec86a06a8ada_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return (robo.move_to(xyz=arg0, gripper=arg1, arm=arg2, target_yaw=arg3, target_pitch=arg4, tol=arg5, step_clip=arg6, max_steps=arg7),)

def sl_call_24c7ec86a06a8ada(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return sl_f_24c7ec86a06a8ada_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

def sl_f_8ec1f2bacad6e69f_v0(arg0, arg1, arg2):
    return (robo.set_gripper(close=arg0, arm=arg1, steps=arg2),)

def sl_call_8ec1f2bacad6e69f(arg0, arg1, arg2):
    return sl_f_8ec1f2bacad6e69f_v0(arg0, arg1, arg2)

s = robo.state()
print(s)
g = np.array(s.grasp_point)
goal = np.array(s.place_point)
u = 0.01 * s.world_scale
print('Plan: hover ~10, descent ~9, close 4, lift ~9, transport ~8, final ~3; under 50 steps.')
print(sl_call_24c7ec86a06a8ada(arg0=g + [0, 0, 2.5 * u], arg1=1, arg6=0.8 * u, arg7=13, arg2=0, arg3=None, arg4=None, arg5=None)[0])