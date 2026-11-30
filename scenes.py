from physics import Body


def create_scene():
    floor = Body("rectangle", (0, 220), width=880, height=40, fixed=True, restitution=1)
    return [floor]
