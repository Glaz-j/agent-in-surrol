print(robo.move_to(robo.state(1).grasp_point,1,arm=1,target_yaw=s1.object_yaw-math.pi,step_clip=.05,max_steps=7))
print(robo.state(1))