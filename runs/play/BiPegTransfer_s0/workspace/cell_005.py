import math
u = 0.01*robo.world_scale
def neq(cur,t): return t + math.pi*round((cur-t)/math.pi)

# 1) arm1 descend onto bar's current grasp point; arm0 pre-position at handoff hover
s0=robo.state(0); s1=robo.state(1)
g1=list(s1.grasp_point); pl=list(s0.place_point)
d=[s0.grasp_point[i]-s1.grasp_point[i] for i in range(3)]
Yh=0.0
r=robo.move_to_both([pl[0], Yh, 3.70], 1.0, g1, 1.0, step_clip=1.0*u, tol=0.005, max_steps=5)
print('1 descend: arm0', r.first.reached, r.first.steps_used, round(r.first.final_dist,4),
      '| arm1', r.second.reached, r.second.steps_used, round(r.second.final_dist,4), '| left', robo.state().steps_left)

gr=robo.set_gripper(True, arm=1, steps=2)
print('2 close1:', round(gr.jaw_opening_start,3), '->', round(gr.jaw_opening_final,3),
      'blocked', gr.jaws_blocked, 'steps', gr.steps_used, '| left', robo.state().steps_left)

s1=robo.state(1); g1=list(s1.grasp_point)
r=robo.move_to([g1[0], g1[1], g1[2]+2.4*u], -1.0, arm=1, step_clip=1.0*u, tol=0.02, max_steps=3)
print('3 lift:', r.reached, r.steps_used, round(r.final_dist,4), 'holding1', robo.state(1).holding, '| left', robo.state().steps_left)
print('  obj', [round(v,4) for v in robo.state(1).object_pos], 'g0', [round(v,4) for v in robo.state(0).grasp_point])