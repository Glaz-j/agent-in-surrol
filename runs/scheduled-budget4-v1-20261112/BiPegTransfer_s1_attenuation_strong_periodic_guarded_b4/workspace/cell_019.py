import numpy as np
def running():
    st = robo.state(0)
    return not (st.terminated or st.truncated)
receiver = robo.state(0)
donor = robo.state(1)
print(receiver)
print(donor)
unit = 0.01 * receiver.world_scale
if running():
    retreat = [donor.tip_pos[0], donor.tip_pos[1], 0.745 * donor.world_scale]
    print(robo.move_to(retreat, gripper=1, arm=1, step_clip=unit, max_steps=min(2, receiver.steps_left)))