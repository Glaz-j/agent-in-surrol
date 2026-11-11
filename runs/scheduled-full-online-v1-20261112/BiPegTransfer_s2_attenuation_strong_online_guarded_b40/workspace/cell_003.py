s0=robo.state(0); s1=robo.state(1)
# Approach the block's inward grasp point, avoiding the outer workspace edge.
g=np.array(s0.grasp_point)
print(robo.move_to(g.tolist(),1,arm=1,target_yaw=s0.object_yaw+math.pi,step_clip=.05,max_steps=5))
print(robo.state(1))