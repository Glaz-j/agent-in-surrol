s = robo.state()
p = s.place_point
m = robo.move_to([p[0], p[1], p[2]], -1.0, step_clip=0.8*u)
st = robo.state()
print("carry", m.reached, m.final_dist, m.steps_used, "holding", st.holding, "goal_dist", st.goal_dist, "left", st.steps_left)
if not st.terminated:
    gr = robo.set_gripper(False, steps=5)
    st = robo.state()
    print("release: constraint", gr.grasp_constraint, "goal_dist", st.goal_dist, "success", st.success, "terminated", st.terminated, "left", st.steps_left)
print("final achieved", st.achieved_goal, "desired", st.desired_goal)