s=robo.state(0); g=np.array(s.grasp_point)
print('arm0 approach',robo.move_to([g[0],g[1],3.64],1,arm=0,step_clip=.05,max_steps=3))
print('arm0 grasp descent',robo.move_to(g.tolist(),1,arm=0,step_clip=.025,max_steps=6))
print(robo.state(0))