st = robo.state()
assert st.mode == 'track'
result = robo.track(steps=st.steps_left, tol_px=0.6)
print(result)
print('done:', robo.done)