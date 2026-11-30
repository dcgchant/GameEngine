import math

from pygame import Vector2

from physics import Body, FixedStepper, World
from scenes import create_scene


GRID = 40


class Camera:
    def __init__(self, rect):
        self.rect = rect
        self.center = Vector2()
        self.zoom = 1

    def to_screen(self, point):
        return (Vector2(point) - self.center) * self.zoom + Vector2(self.rect.center)

    def to_world(self, point):
        return (Vector2(point) - Vector2(self.rect.center)) / self.zoom + self.center

    def change_zoom(self, factor, anchor=None):
        anchor = self.rect.center if anchor is None else anchor
        before = self.to_world(anchor)
        self.zoom = max(0.25, min(3, self.zoom * factor))
        self.center += before - self.to_world(anchor)


class Editor:
    def __init__(self, empty=False):
        self.bodies = [] if empty else create_scene()
        self.selected = None
        self.tab = "Build"
        self.build_shape = None
        self.free_move = False
        self.free_rotate = False
        self.state = "editing"
        self.gravity_strength = 980
        self.gravity_direction = 270
        self.undo_stack = []
        self.redo_stack = []
        self.world = None
        self.stepper = FixedStepper()

    @property
    def selected_body(self):
        if self.selected is None or self.selected >= len(self.bodies):
            return None
        return self.bodies[self.selected]

    @property
    def gravity(self):
        angle = math.radians(self.gravity_direction)
        return Vector2(math.cos(angle), -math.sin(angle)) * self.gravity_strength

    def snapshot(self):
        return {"bodies": [body.to_data() for body in self.bodies],
                "selected": self.selected, "gravity_strength": self.gravity_strength,
                "gravity_direction": self.gravity_direction}

    def restore(self, data):
        self.bodies = [Body.from_data(body) for body in data["bodies"]]
        self.selected = data["selected"]
        self.gravity_strength = data["gravity_strength"]
        self.gravity_direction = data["gravity_direction"]

    def commit(self, before):
        after = self.snapshot()
        if any(before[key] != after[key] for key in after if key != "selected"):
            self.undo_stack.append(before)
            self.undo_stack = self.undo_stack[-100:]
            self.redo_stack.clear()

    def undo(self):
        if self.state == "editing" and self.undo_stack:
            self.redo_stack.append(self.snapshot())
            self.restore(self.undo_stack.pop())

    def redo(self):
        if self.state == "editing" and self.redo_stack:
            self.undo_stack.append(self.snapshot())
            self.restore(self.redo_stack.pop())

    def place(self, point):
        if self.state != "editing" or self.build_shape is None:
            return
        before = self.snapshot()
        point = Vector2(round(point[0] / GRID) * GRID, round(point[1] / GRID) * GRID)
        self.bodies.append(Body(self.build_shape, point))
        self.selected = len(self.bodies) - 1
        self.commit(before)

    def pick(self, point):
        self.selected = None
        for i in range(len(self.bodies) - 1, -1, -1):
            if self.bodies[i].contains(point):
                self.selected = i
                break

    def delete(self):
        if self.state != "editing" or self.selected_body is None:
            return
        before = self.snapshot()
        self.bodies.pop(self.selected)
        self.selected = None
        self.commit(before)

    def move(self, x, y):
        if self.state != "editing" or self.selected_body is None:
            return
        before = self.snapshot()
        self.selected_body.position += Vector2(x, y) * GRID
        self.commit(before)

    def rotate(self, angle):
        if self.state != "editing" or self.selected_body is None:
            return
        before = self.snapshot()
        self.selected_body.angle = (self.selected_body.angle + angle) % 360
        self.commit(before)

    def flip(self, horizontal):
        if self.state != "editing" or self.selected_body is None:
            return
        before = self.snapshot()
        body = self.selected_body
        if horizontal:
            body.flip_x = not body.flip_x
        else:
            body.flip_y = not body.flip_y
        body.angle = -body.angle % 360
        self.commit(before)

    def play(self):
        if self.state == "paused":
            self.state = "playing"
        elif self.state == "editing":
            bodies = [Body.from_data(body.to_data()) for body in self.bodies]
            for body in bodies:
                body.launch()
            self.world = World(bodies, self.gravity)
            self.stepper = FixedStepper()
            self.state = "playing"

    def pause(self):
        if self.state == "playing":
            self.state = "paused"
        elif self.state == "paused":
            self.state = "playing"

    def stop(self):
        self.state = "editing"
        self.world = None
        self.stepper = FixedStepper()

    def update(self, elapsed):
        if self.state == "playing":
            self.world.gravity = self.gravity
            self.stepper.advance(elapsed, self.world)
