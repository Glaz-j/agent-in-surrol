s=robo.state(0)
g=np.array(s.grasp_point)
print('arm0 direct approach',robo.move_to(g.tolist(),1,arm=0,step_clip=.025,max_steps=9))
print(robo.state(0))