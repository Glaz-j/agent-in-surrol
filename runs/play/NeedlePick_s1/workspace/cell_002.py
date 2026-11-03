s = robo.state()
u = 0.01 * s.world_scale
g = s.grasp_point
print("steps_left before:", s.steps_left)
m = robo.move_to([g[0], g[1], g[2]], gripper=1.0, target_yaw=s.object_yaw, step_clip=0.3 * u)
print("descend:", m)
if m.final_dist < 0.5 * u:
    gr = robo.set_gripper(True, steps=4)
    print("close:", gr)
    lift = [g[0], g[1], g[2] + 3.5 * u]
    m2 = robo.move_to(lift, gripper=-1.0)
    print("lift:", m2)
    s3 = robo.state()
    print("holding:", s3.holding, "jaw:", s3.jaw_opening, "tip:", s3.tip_pos)
    print("achieved:", s3.achieved_goal, "desired:", s3.desired_goal, "goal_dist:", s3.goal_dist)
    print("steps_left:", s3.steps_left, "terminated:", s3.terminated)
else:
    print("DESCENT FAILED", m)