s0=robo.state(0); s1=robo.state(1)
# Bring the held block to the workspace overlap; receive at its free end.
t1=np.array([2.70,.018,3.65]); delta=t1-np.array(s1.tip_pos)
t0=np.array(s1.grasp_point)+delta
print('handoff targets',t0,t1)
print(robo.move_to_both(t0.tolist(),1,t1.tolist(),-1,target_angle0=s1.object_yaw,step_clip=.05,max_steps=5))
print(robo.state(0)); print(robo.state(1))