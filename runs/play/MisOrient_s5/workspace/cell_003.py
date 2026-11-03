res = robo.roll_to(5.4674, max_steps=25)
print(res)
st = robo.state()
print("final:", st.roll_deg, st.misorientation, st.goal_dist, st.success, st.terminated, st.steps_left)