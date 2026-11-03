s0 = robo.state(0); s1 = robo.state(1)
fields = list(s0.__dataclass_fields__)
for nm, s in (("arm0", s0), ("arm1", s1)):
    print("=====", nm)
    for f in fields:
        print("  ", f, "=", getattr(s, f))
print("task:", robo.task, "n_arms:", robo.n_arms, "ws:", robo.world_scale, "done:", robo.done)
A0 = np.array(s0.achieved_goal); D = np.array(s0.desired_goal)
print("ach-des:", A0 - D, "norm", np.linalg.norm(A0-D))
print("tip0-ach:", np.array(s0.tip_pos) - A0, "norm", np.linalg.norm(np.array(s0.tip_pos)-A0))
print("tip1-ach:", np.array(s1.tip_pos) - A0, "norm", np.linalg.norm(np.array(s1.tip_pos)-A0))
print("obj:", s0.object_pos, " base-ach:", np.array(s0.object_pos)-A0)
for nm, s in (("arm0", s0), ("arm1", s1)):
    if s.grasp_point is not None:
        print(nm, "grasp-ach:", np.array(s.grasp_point)-A0, "| grasp-obj:", np.array(s.grasp_point)-np.array(s0.object_pos))
    if s.place_point is not None:
        print(nm, "place-des:", np.array(s.place_point)-D)