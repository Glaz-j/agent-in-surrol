

def sl_f_41814472620f8150_v0(arg0, arg1, arg2, arg3):
    print(robo.move_to(list(arg0.desired_goal), step_clip=arg1 * arg0.world_scale, tol=arg2 * arg0.success_radius, max_steps=min(arg3, arg0.steps_left)))
    return ()

def sl_call_41814472620f8150(arg0, arg1, arg2, arg3):
    return sl_f_41814472620f8150_v0(arg0, arg1, arg2, arg3)

st = robo.state()
print(st)
if st.mode == 'move' and (not st.terminated):
    sl_call_41814472620f8150(st, 0.01, 0.2, 40)