s0 = robo.state(0)
s1 = robo.state(1)
def dump(s):
    d = {k: getattr(s, k) for k in ['step','steps_left','tip_pos','tip_euler','jaw_opening','object_pos','object_yaw','grasp_point','achieved_goal','desired_goal','goal_dist','holding','success','terminated','truncated','place_point','arm','n_arms']}
    return d
print("ARM0:", dump(s0))
print("ARM1:", dump(s1))
print("world_scale", robo.world_scale, "task", robo.task, "n_arms", robo.n_arms, "done", robo.done)
print("u =", 0.01*robo.world_scale)