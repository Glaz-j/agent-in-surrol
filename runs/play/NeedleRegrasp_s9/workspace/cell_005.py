u = 0.01*robo.world_scale
s1 = robo.state(1)
link1 = list(s1.achieved_goal)
print("link1:", link1, "| tip1:", s1.tip_pos, "| jaw1:", s1.jaw_opening, "| hold1:", s1.holding)
tx, ty, tz = link1[0] + 0.004, link1[1], link1[2]
tgt = [tx, ty, tz]
d = ((tgt[0]-s1.tip_pos[0])**2 + (tgt[1]-s1.tip_pos[1])**2 + (tgt[2]-s1.tip_pos[2])**2)**0.5
print("grasp target:", tgt, "| dist:", round(d,4))
m = robo.move_to(tgt, 1.0, arm=1, step_clip=0.8*u, max_steps=12)
print("to target:", m)
if m.reached:
    gr = robo.set_gripper(True, arm=1, steps=4)
    print("close:", gr)
print("s1:", robo.state(1))
print("s0:", robo.state(0))
print("steps_left:", robo.state(1).steps_left)