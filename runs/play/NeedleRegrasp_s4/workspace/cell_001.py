def show(tag=""):
    for a in range(robo.n_arms):
        s = robo.state(a)
        print(f"{tag} arm{a}: tip={tuple(round(v,4) for v in s.tip_pos)} euler={tuple(round(v,4) for v in s.tip_euler)} jaw={s.jaw_opening:.4f} hold={s.holding}")
        print(f"       grasp={s.grasp_point} place={s.place_point}")
        print(f"       ach={tuple(round(v,4) for v in s.achieved_goal)} des={tuple(round(v,4) for v in s.desired_goal)} gd={s.goal_dist:.4f} step={s.step} left={s.steps_left} succ={s.success}")

print("task:", robo.task, "| n_arms:", robo.n_arms, "| world_scale:", robo.world_scale, "| done:", robo.done)
show("T0")
s0 = robo.state(0); s1 = robo.state(1)
print("full s0:", s0)
print("full s1:", s1)
u = 0.01*robo.world_scale
print("u =", u)
print("tip0-ach0 =", tuple(round(t-a,5) for t,a in zip(s0.tip_pos, s0.achieved_goal)))
print("grasp1-ach0 =", tuple(round(g-a,5) for g,a in zip(s1.grasp_point, s0.achieved_goal)))
print("dist tip0->place0:", round(np.linalg.norm(np.array(s0.place_point)-np.array(s0.tip_pos)),4))
print("dist tip1->grasp1:", round(np.linalg.norm(np.array(s1.grasp_point)-np.array(s1.tip_pos)),4))