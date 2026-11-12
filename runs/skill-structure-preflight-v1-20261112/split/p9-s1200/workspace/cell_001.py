

def sl_f_cff5f2c1e2c460a5_v0(arg0):
    print(robo.move_to(list(arg0.desired_goal), step_clip=0.01 * arg0.world_scale, tol=0.2 * arg0.success_radius, max_steps=min(40, arg0.steps_left)))
    return ()

def sl_call_cff5f2c1e2c460a5(arg0):
    return sl_f_cff5f2c1e2c460a5_v0(arg0)

st = robo.state()
print(st)
if st.mode == 'move' and (not st.terminated):
    sl_call_cff5f2c1e2c460a5(st)