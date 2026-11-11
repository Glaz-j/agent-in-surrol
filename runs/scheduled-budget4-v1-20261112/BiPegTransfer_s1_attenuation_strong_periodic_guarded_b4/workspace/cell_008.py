if okay and live():
    r = move_checked(source, 1, 1, 0.3 * u, 4)
    if r is not None and (not r.reached) and live():
        if np.linalg.norm(np.array(robo.state(1).tip_pos) - source) < 0.9 * u:
            r = move_checked(source, -1, 1, 0.3 * u, 3)
    okay = bool(r is not None and r.reached)
    if okay:
        jaw(True, 1, 3)
    else:
        print('Source approach failed; not proceeding with an empty grasp.')