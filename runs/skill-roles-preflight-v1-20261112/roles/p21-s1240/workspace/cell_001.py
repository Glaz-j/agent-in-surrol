

def sl_f_24c7ec86a06a8ada_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return (robo.move_to(xyz=arg0, gripper=arg1, arm=arg2, target_yaw=arg3, target_pitch=arg4, tol=arg5, step_clip=arg6, max_steps=arg7),)

def sl_call_24c7ec86a06a8ada(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
    return sl_f_24c7ec86a06a8ada_v0(arg0, arg1, arg2, arg3, arg4, arg5, arg6, arg7)

s = robo.state()
print(s)
g = np.array(s.desired_goal)
u = 0.01 * s.world_scale
print(sl_call_24c7ec86a06a8ada(arg0=[g[0], g[1], g[2] + 1 * u], arg1=1, arg6=1 * u, arg7=15, arg2=0, arg3=None, arg4=None, arg5=None)[0])