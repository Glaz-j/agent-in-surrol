s = robo.state()
print(s.terminated, s.truncated, s.lost, s.steps_left, s.image_err_px, robo.done)