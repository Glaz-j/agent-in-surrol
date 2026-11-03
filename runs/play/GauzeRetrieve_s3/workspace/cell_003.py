s = robo.state()
u = 0.01 * s.world_scale
des = list(s.desired_goal)

def off(s):
    return [s.tip_pos[i] - s.achieved_goal[i] for i in range(3)]

target = [des[i] + off(s)[i] for i in range(3)]
print("pre  offset:", off(s), "target_tip:", target, "tip:", s.tip_pos)

try:
    mv = robo.move_to(target, -1.0, step_clip=0.8*u, max_steps=20)
    print("transport:", mv)
except BaseException as e:
    print("transport raised:", type(e).__name__, e)

s = robo.state()
print("post transport -> step:", s.step, "left:", s.steps_left, "goal_dist:", s.goal_dist,
      "holding:", s.holding, "success:", s.success, "terminated:", s.terminated)
print("  achieved:", s.achieved_goal, "tip:", s.tip_pos)

# Fine correction if not yet successful: re-measure offset and drive the object exactly onto the goal
if not s.terminated and s.goal_dist > 0.005:
    target2 = [des[i] + off(s)[i] for i in range(3)]
    print("correction target:", target2)
    try:
        mv2 = robo.move_to(target2, -1.0, step_clip=0.4*u, max_steps=10)
        print("correction:", mv2)
    except BaseException as e:
        print("correction raised:", type(e).__name__, e)
    s = robo.state()
    print("post correction -> step:", s.step, "left:", s.steps_left, "goal_dist:", s.goal_dist,
          "holding:", s.holding, "success:", s.success, "terminated:", s.terminated)
    print("  achieved:", s.achieved_goal, "tip:", s.tip_pos)

print("robo.done:", robo.done)