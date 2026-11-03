u = 0.01*robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
p0 = [s0.tip_pos[0], s0.tip_pos[1] - 0.2052, s0.tip_pos[2]]
p1 = [2.9125, -0.1174, 3.7160]
r = robo.move_to_both(p0, -1.0, p1, 1.0, target_angle1=-0.5236, step_clip=0.5*u, max_steps=14)
print('FIRST  reached', r.first.reached, 'dist', round(r.first.final_dist,4), 'final', tuple(round(v,4) for v in r.first.final_xyz), 'steps', r.first.steps_used)
print('SECOND reached', r.second.reached, 'dist', round(r.second.final_dist,4), 'final', tuple(round(v,4) for v in r.second.final_xyz), 'ang', round(r.second.final_angle,4), 'ang_ok', r.second.angle_reached, 'steps', r.second.steps_used)
a0 = robo.state(0); a1 = robo.state(1)
def fmt(v): return None if v is None else tuple(round(x,4) for x in v)
for tag,s in (('A0',a0),('A1',a1)):
    print(tag,'tip',fmt(s.tip_pos),'eul',tuple(round(x,4) for x in s.tip_euler),'jaw',round(s.jaw_opening,3))
    print('   ach',fmt(s.achieved_goal),'grasp',fmt(s.grasp_point),'place',fmt(s.place_point),'dist',round(s.goal_dist,5),'hold',s.holding,'left',s.steps_left)
print('g1 = grasp1-ach', tuple(round(a-b,5) for a,b in zip(a1.grasp_point,a1.achieved_goal)))
print('g0 = grasp0-ach', tuple(round(a-b,5) for a,b in zip(a0.grasp_point,a0.achieved_goal)))
print('tip0-ach', tuple(round(a-b,5) for a,b in zip(a0.tip_pos,a0.achieved_goal)))
print('tip1-grasp1', tuple(round(a-b,5) for a,b in zip(a1.tip_pos,a1.grasp_point)))
print('done', robo.done)