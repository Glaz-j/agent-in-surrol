u=.05; g1=np.array(s1.grasp_point); g0=np.array(s0.grasp_point); high=g1[2]+3*u; hand=g1.copy(); hand[1]=-(g0[1]-g1[1])/2; hand[2]=high; hover0=g0+(hand-g1); hover0[2]=3.72
# 6 travel, 4 descent, 3 close, 8 lift, 2 carry, 3 receive, 5 handoff, 9 place/drop.
r=robo.move_to_both(hover0.tolist(),1,[g1[0],g1[1],g1[2]+.1],1,target_angle0=s0.object_yaw+math.pi,target_angle1=s1.object_yaw,step_clip=.05,max_steps=9); print('approach',r)
r=robo.move_to(g1.tolist(),1,arm=1,step_clip=.025,max_steps=6); print('descend',r)
if r.reached: print('close',robo.set_gripper(True,arm=1,steps=3))