s = robo.state()
u = 0.01 * s.world_scale
p = list(s.place_point)
high = s.tip_pos[2]  # current carry height
print("carry from", s.tip_pos, "to place", p, "steps_left", s.steps_left)

def safe_move(xyz, gripper, clip, tag):
    if robo.done:
        print(tag, "SKIPPED - already terminated")
        return None
    try:
        m = robo.move_to(xyz, gripper, step_clip=clip)
        print(tag, "reached=", m.reached, "dist=", m.final_dist, "steps=", m.steps_used,
              "terminated=", m.terminated, "steps_left=", robo.state().steps_left)
        return m
    except EpisodeFinished as e:
        print(tag, "EpisodeFinished:", e)
        return None

# leg 2: translate at carry height
safe_move([p[0], p[1], high], -1.0, 0.8*u, "translate:")
# leg 3: descend onto goal
safe_move([p[0], p[1], p[2]], -1.0, 0.4*u, "descend:")

s = robo.state()
print("before release: tip=", s.tip_pos, "achieved=", s.achieved_goal, "goal_dist=", s.goal_dist,
      "holding=", s.holding, "terminated=", s.terminated)
if not robo.done:
    gr = robo.set_gripper(False, steps=4)
    print("release:", gr)
s = robo.state()
print("FINAL: step=", s.step, "steps_left=", s.steps_left, "achieved=", s.achieved_goal,
      "goal_dist=", s.goal_dist, "holding=", s.holding, "success=", s.success,
      "terminated=", s.terminated, "truncated=", s.truncated)
print("robo.done =", robo.done)