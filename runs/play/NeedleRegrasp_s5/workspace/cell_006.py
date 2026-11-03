for a in (0,1):
    s = robo.state(a)
    print('arm',a,'tip',[round(v,4) for v in s.tip_pos],'euler',[round(v,3) for v in s.tip_euler],'jaw',round(s.jaw_opening,3),'holding',s.holding)
    print('   obj_pos', [round(v,4) for v in s.object_pos], 'obj_yaw', round(s.object_yaw,4), 'grasp', [round(v,4) for v in s.grasp_point])
print('L', [round(v,4) for v in robo.state(0).achieved_goal], 'D', [round(v,4) for v in robo.state(0).desired_goal], 'gd', round(robo.state(0).goal_dist,4), 'left', robo.state(0).steps_left)