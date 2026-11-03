s = robo.state()
p = s.place_point
tip = s.tip_pos
lift = [tip[0], tip[1], p[2]]
m = robo.move_to(lift, -1.0, step_clip=0.04, max_steps=15)
print("lift:", m)
s = robo.state()
print("after lift holding", s.holding, "tip", s.tip_pos, "obj", s.object_pos, "grasp", s.grasp_point, "goal_dist", s.goal_dist, "left", s.steps_left, "terminated", s.terminated)
if s.holding and not s.terminated:
    m2 = robo.move_to([p[0], p[1], p[2]], -1.0, step_clip=0.04, max_steps=15)
    print("carry:", m2)
    s = robo.state()
    print("after carry holding", s.holding, "tip", s.tip_pos, "obj", s.object_pos, "goal_dist", s.goal_dist, "left", s.steps_left, "terminated", s.terminated)
    if not s.terminated:
        gr = robo.set_gripper(False, steps=6)
        print("release:", gr)
        s = robo.state()
        print("final: goal_dist", s.goal_dist, "success", s.success, "terminated", s.terminated, "left", s.steps_left, "obj", s.object_pos)