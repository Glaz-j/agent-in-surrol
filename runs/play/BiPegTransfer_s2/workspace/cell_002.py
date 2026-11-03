u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
g1 = s1.grasp_point; g0 = s0.grasp_point
yaw0 = s0.object_yaw; yaw1 = s1.object_yaw
print("g0", g0, "g1", g1, "bar_len", np.hypot(g0[0]-g1[0], g0[1]-g1[1]))

def rep(tag, mv, arm=0):
    print(tag, "reached", mv.reached, "dist", round(mv.final_dist,4), "steps", mv.steps_used,
          "final", tuple(round(v,3) for v in mv.final_xyz),
          "ang", round(mv.final_angle,3), "err", round(mv.angle_error,3), "ang_ok", mv.angle_reached,
          "| hold", robo.state(arm).holding, "step", robo.state(arm).step)

# Phase 1: both arms travel together. arm1 -> hover above its grasp point (+yaw align)
#          arm0 -> handoff hover point at the midline (+yaw align)
hover1 = [g1[0], g1[1], g1[2] + 1.8*u]
hand0  = [2.660, 0.000, 3.700]
print("hover1", [round(v,3) for v in hover1], "hand0", hand0)
r = robo.move_to_both(hand0, 1.0, hover1, 1.0,
                      target_angle0=yaw0, target_angle1=yaw1,
                      step_clip=1.0*u, max_steps=12)
rep("arm0 travel", r.first, 0); rep("arm1 travel", r.second, 1)
print("tip0", tuple(round(v,3) for v in robo.state(0).tip_pos), "yaw0", round(robo.state(0).tip_euler[2],3))
print("tip1", tuple(round(v,3) for v in robo.state(1).tip_pos), "yaw1", round(robo.state(1).tip_euler[2],3))