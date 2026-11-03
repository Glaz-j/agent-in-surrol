s = robo.state()
u = 0.01 * s.world_scale
p = s.place_point or s.desired_goal
up = s.tip_pos[2]
print("transport high target:", [p[0], p[1], up], " place:", p, " steps_left:", s.steps_left)

try:
    m = robo.move_to([p[0], p[1], up], -1.0, step_clip=0.8*u, max_steps=10)
    print("TRANSLATE:", m)
    st = robo.state()
    print("after translate: step=%d left=%d goal_dist=%.5f holding=%s done=%s" %
          (st.step, st.steps_left, st.goal_dist, st.holding, robo.done))
    if not robo.done:
        m2 = robo.move_to([p[0], p[1], p[2]], -1.0, step_clip=0.4*u, max_steps=6)
        print("DESCEND-TO-PLACE:", m2)
        st = robo.state()
        print("after descend: step=%d left=%d goal_dist=%.5f holding=%s done=%s" %
              (st.step, st.steps_left, st.goal_dist, st.holding, robo.done))
except BaseException as e:
    if type(e).__name__ == "EpisodeFinished":
        print("EpisodeFinished during transport (success):", e)
    else:
        raise

st = robo.state()
print("FINAL: step=%d steps_left=%d goal_dist=%.6f holding=%s success=%s terminated=%s truncated=%s" %
      (st.step, st.steps_left, st.goal_dist, st.holding, st.success, st.terminated, st.truncated))
print("robo.done =", robo.done)