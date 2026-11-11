u=.05
g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point)
high=g1[2]+3*u
handoff1=g1.copy(); handoff1[1]=-(g0[1]-g1[1])/2; handoff1[2]=high
hover0=g0+handoff1-g1; hover0[2]=3.725
hover1=g1.copy(); hover1[2]+=.10
print('planned',high,handoff1,hover0)
print(robo.move_to_both(hover0.tolist(),1,hover1.tolist(),1,target_angle0=s0.object_yaw,target_angle1=s1.object_yaw,step_clip=.05,max_steps=8))