u = 0.01*robo.world_scale
s1 = robo.state(1)
ob = list(s1.object_pos); l1 = list(s1.achieved_goal)
g2 = [2*ob[0]-l1[0], 2*ob[1]-l1[1], 2*ob[2]-l1[2]]
print("other grasp link est:", [round(v,4) for v in g2], "| tip:", s1.tip_pos, "| steps_left:", s1.steps_left)
m = robo.move_to(g2, 1.0, arm=1, target_pitch=0.0, step_clip=1.0*u, max_steps=7)
print("reach:", m)
if m.reached:
    gr = robo.set_gripper(True, arm=1, steps=3)
    print("close:", gr)
    s = robo.state(1)
    print("post-grip s1:", s)
    if gr.jaw_opening_final > 0.05:
        off = [s.achieved_goal[i] - s.tip_pos[i] for i in range(3)]
        tgt = [s.desired_goal[i] - off[i] for i in range(3)]
        print("link1-tip offset:", [round(v,4) for v in off], "| carry target:", [round(v,4) for v in tgt])
        m2 = robo.move_to(tgt, -1.0, arm=1, step_clip=1.0*u, max_steps=8)
        print("carry:", m2)
        print("final s1:", robo.state(1))
print("done:", robo.done, "| steps_left:", robo.state(1).steps_left)