import math
u = 0.05

def snap(tag=""):
    a = robo.state(0); b = robo.state(1)
    print(f"[{tag}] step={a.step} left={a.steps_left} | "
          f"t0=({a.tip_pos[0]:.4f},{a.tip_pos[1]:.4f},{a.tip_pos[2]:.4f}) yaw0={a.tip_euler[2]:.3f} j0={a.jaw_opening:.3f} h0={a.holding} | "
          f"t1=({b.tip_pos[0]:.4f},{b.tip_pos[1]:.4f},{b.tip_pos[2]:.4f}) yaw1={b.tip_euler[2]:.3f} j1={b.jaw_opening:.3f} h1={b.holding} | "
          f"obj=({a.object_pos[0]:.4f},{a.object_pos[1]:.4f},{a.object_pos[2]:.4f}) "
          f"g0=({a.grasp_point[0]:.4f},{a.grasp_point[1]:.4f},{a.grasp_point[2]:.4f}) "
          f"g1=({b.grasp_point[0]:.4f},{b.grasp_point[1]:.4f},{b.grasp_point[2]:.4f}) "
          f"gd={a.goal_dist:.4f} succ={a.success}")

snap("init")

s0 = robo.state(0); s1 = robo.state(1)
g1 = [float(v) for v in s1.grasp_point]
g0 = [float(v) for v in s0.grasp_point]
yaw1_t = float(s1.object_yaw)          # 2.02154
yaw0_t = float(s0.object_yaw) + math.pi  # 0.97434 equivalent grasp
LIFT = 2.0 * u                          # 0.10
HOVER1 = [g1[0], g1[1], g1[2] + LIFT]
CARRY1 = [2.73, 0.0]                    # psm2 grip target at the midline
off01 = [g0[0]-g1[0], g0[1]-g1[1], g0[2]-g1[2]]
P1HOVER = [CARRY1[0]+off01[0], CARRY1[1]+off01[1], 3.725]
print("A tgt psm1", P1HOVER, "yaw", yaw0_t, "| psm2", HOVER1, "yaw", yaw1_t)

r = robo.move_to_both(P1HOVER, 1.0, HOVER1, 1.0,
                      target_angle0=yaw0_t, target_angle1=yaw1_t,
                      step_clip=1.0*u, max_steps=20)
print("A psm1: reached", r.first.reached, "dist", round(r.first.final_dist,4),
      "yaw", round(r.first.final_yaw,3), "ang_err", round(r.first.angle_error,3), "ang_ok", r.first.angle_reached,
      "steps", r.first.steps_used)
print("A psm2: reached", r.second.reached, "dist", round(r.second.final_dist,4),
      "yaw", round(r.second.final_yaw,3), "ang_err", round(r.second.angle_error,3), "ang_ok", r.second.angle_reached,
      "steps", r.second.steps_used)
snap("afterA")