high=g[2]+3.5*u
print('lift',robo.move_to([g[0],g[1],high],gripper=-1,max_steps=12))
s=robo.state(); print('holding',s.holding,'state',s)
if s.holding and not robo.done:
    print('transport',robo.move_to([goal[0],goal[1],high],gripper=-1,step_clip=0.8*u,max_steps=10))
if not robo.done and robo.state().holding:
    print('goal',robo.move_to(goal,gripper=-1,max_steps=5))
print('final',robo.state())