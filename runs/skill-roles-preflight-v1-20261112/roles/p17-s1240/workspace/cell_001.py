

def sl_f_cb4fdc39cd6240fe_v0(arg0, arg1, arg2, arg3):
    return (robo.move_to(xyz=arg0, tol=arg1, step_clip=arg2, max_steps=arg3),)

def sl_call_cb4fdc39cd6240fe(arg0, arg1, arg2, arg3):
    return sl_f_cb4fdc39cd6240fe_v0(arg0, arg1, arg2, arg3)

st = robo.state()
print(st)
if st.mode == 'move' and (not st.terminated):
    print(sl_call_cb4fdc39cd6240fe(arg0=list(st.desired_goal), arg2=0.01 * st.world_scale, arg1=0.2 * st.success_radius, arg3=min(40, st.steps_left))[0])