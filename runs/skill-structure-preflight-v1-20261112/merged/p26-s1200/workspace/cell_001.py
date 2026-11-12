

def sl_f_89b3df58e939e57d_v0(arg0, arg1, arg2):
    local0 = robo.state()
    print(local0)
    print(robo.move_to(list(local0.desired_goal), step_clip=arg0 * local0.world_scale, tol=arg1 * local0.success_radius, max_steps=min(arg2, local0.steps_left)))
    return (local0,)

def sl_call_89b3df58e939e57d(arg0, arg1, arg2):
    return sl_f_89b3df58e939e57d_v0(arg0, arg1, arg2)

st, = sl_call_89b3df58e939e57d(0.01, 0.2, 40)