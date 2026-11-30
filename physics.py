import math

from pygame import Vector2


SHAPES = ("rectangle", "right_triangle", "triangle", "circle")
UNITS_PER_METER = 100


class Body:
    def __init__(self, shape, position, width=80, height=80, radius=40,
                 mass=1, restitution=0.7, fixed=False):
        if shape not in SHAPES:
            raise ValueError("Unknown shape")
        if min(width, height, radius, mass) <= 0:
            raise ValueError("Size and mass must be positive")
        self.shape = shape
        self.position = Vector2(position)
        self.velocity = Vector2()
        self.angular_velocity = 0
        self.width = width
        self.height = height
        self.radius = radius
        self.mass = mass
        self.restitution = max(0, min(1, restitution))
        self.fixed = fixed
        self.angle = 0
        self.flip_x = False
        self.flip_y = False
        self.direction = 0
        self.speed = 0

    @property
    def inverse_mass(self):
        return 0 if self.fixed else 1 / self.mass

    @property
    def inverse_inertia(self):
        if self.fixed:
            return 0
        if self.shape == "circle":
            inertia = self.mass * self.radius ** 2 / 2
        elif self.shape == "rectangle":
            inertia = self.mass * (self.width ** 2 + self.height ** 2) / 12
        elif self.shape == "right_triangle":
            inertia = self.mass * (self.width ** 2 + self.height ** 2) / 18
        else:
            inertia = self.mass * self.width ** 2 / 12
        return 1 / inertia

    def local_vertices(self):
        w, h = self.width, self.height
        if self.shape == "rectangle":
            points = [(-w / 2, -h / 2), (w / 2, -h / 2),
                      (w / 2, h / 2), (-w / 2, h / 2)]
        elif self.shape == "right_triangle":
            points = [(-w / 3, -2 * h / 3), (2 * w / 3, h / 3), (-w / 3, h / 3)]
        elif self.shape == "triangle":
            h = w * math.sqrt(3) / 2
            points = [(0, -2 * h / 3), (w / 2, h / 3), (-w / 2, h / 3)]
        else:
            return []
        sx = -1 if self.flip_x else 1
        sy = -1 if self.flip_y else 1
        return [Vector2(x * sx, y * sy) for x, y in points]

    def vertices(self):
        return [self.position + point.rotate(self.angle) for point in self.local_vertices()]

    def contains(self, point):
        point = Vector2(point)
        if self.shape == "circle":
            return point.distance_squared_to(self.position) <= self.radius ** 2
        vertices = self.vertices()
        sides = []
        for i, a in enumerate(vertices):
            b = vertices[(i + 1) % len(vertices)]
            sides.append((b - a).cross(point - a))
        return min(sides) >= -0.0001 or max(sides) <= 0.0001

    def bounding_radius(self):
        if self.shape == "circle":
            return self.radius
        return max(point.length() for point in self.local_vertices())

    def launch(self):
        angle = math.radians(self.direction)
        self.velocity = Vector2(math.cos(angle), -math.sin(angle)) * self.speed
        self.angular_velocity = 0
        if self.fixed:
            self.velocity.update(0, 0)

    def to_data(self):
        return {"shape": self.shape, "position": list(self.position),
                "width": self.width, "height": self.height, "radius": self.radius,
                "mass": self.mass, "restitution": self.restitution, "fixed": self.fixed,
                "angle": self.angle, "flip_x": self.flip_x, "flip_y": self.flip_y,
                "direction": self.direction, "speed": self.speed}

    @classmethod
    def from_data(cls, data):
        body = cls(data["shape"], data["position"], data["width"], data["height"],
                   data["radius"], data["mass"], data["restitution"], data["fixed"])
        for name in ("angle", "flip_x", "flip_y", "direction", "speed"):
            setattr(body, name, data[name])
        return body


def project(body, vertices, axis):
    if body.shape == "circle":
        center = body.position.dot(axis)
        return center - body.radius, center + body.radius
    values = [point.dot(axis) for point in vertices]
    return min(values), max(values)


def contact(a, b):
    offset = b.position - a.position
    radius_sum = a.bounding_radius() + b.bounding_radius()
    if offset.length_squared() > radius_sum ** 2:
        return None
    if a.shape == b.shape == "circle":
        distance = offset.length()
        normal = offset / distance if distance > 0.000001 else Vector2(1, 0)
        return normal, radius_sum - distance
    av, bv = a.vertices(), b.vertices()
    axes = []
    for vertices in (av, bv):
        for i, point in enumerate(vertices):
            edge = vertices[(i + 1) % len(vertices)] - point
            axes.append(Vector2(-edge.y, edge.x).normalize())
    if a.shape == "circle" or b.shape == "circle":
        circle, vertices = (a, bv) if a.shape == "circle" else (b, av)
        closest = min(vertices, key=lambda point: point.distance_squared_to(circle.position))
        axis = closest - circle.position
        if axis.length_squared() > 0.000001:
            axes.append(axis.normalize())
    depth = float("inf")
    normal = Vector2(1, 0)
    for axis in axes:
        amin, amax = project(a, av, axis)
        bmin, bmax = project(b, bv, axis)
        forward, backward = amax - bmin, bmax - amin
        if forward < 0 or backward < 0:
            return None
        overlap = min(forward, backward)
        if overlap < depth:
            depth = overlap
            normal = axis if forward <= backward else -axis
    return normal, depth


def closest_on_segment(point, start, end):
    edge = end - start
    fraction = (point - start).dot(edge) / edge.length_squared()
    return start + edge * max(0, min(1, fraction))


def collision_point(a, b, normal):
    if a.shape == b.shape == "circle":
        return a.position + normal * a.radius
    av, bv = a.vertices(), b.vertices()
    if a.shape == "circle" or b.shape == "circle":
        circle, vertices = (a, bv) if a.shape == "circle" else (b, av)
        points = [closest_on_segment(circle.position, p, vertices[(i + 1) % len(vertices)])
                  for i, p in enumerate(vertices)]
        return min(points, key=lambda p: p.distance_squared_to(circle.position))
    candidates = []
    for points, edges in ((av, bv), (bv, av)):
        for point in points:
            for i, start in enumerate(edges):
                closest = closest_on_segment(point, start, edges[(i + 1) % len(edges)])
                candidates.append((point.distance_squared_to(closest), closest))
    candidates.sort(key=lambda pair: pair[0])
    distance, first = candidates[0]
    for other_distance, second in candidates[1:]:
        if other_distance - distance > 0.05:
            break
        if first.distance_squared_to(second) > 1:
            if a.fixed or b.fixed:
                center = b.position if a.fixed else a.position
                return closest_on_segment(center, first, second)
            return (first + second) / 2
    return first


def point_velocity(body, offset):
    if body.fixed:
        return Vector2()
    return body.velocity + Vector2(-offset.y, offset.x) * body.angular_velocity


def collide(a, b):
    inverse_sum = a.inverse_mass + b.inverse_mass
    if inverse_sum == 0:
        return False
    result = contact(a, b)
    if result is None:
        return False
    normal, depth = result
    correction = normal * (max(depth - 0.01, 0) * 0.85 / inverse_sum)
    a.position -= correction * a.inverse_mass
    b.position += correction * b.inverse_mass
    point = collision_point(a, b, normal)
    ra, rb = point - a.position, point - b.position
    speed = (point_velocity(b, rb) - point_velocity(a, ra)).dot(normal)
    if speed >= 0:
        return False
    restitution = min(a.restitution, b.restitution) if speed < -8 else 0
    denominator = inverse_sum + ra.cross(normal) ** 2 * a.inverse_inertia + rb.cross(normal) ** 2 * b.inverse_inertia
    impulse = normal * (-(1 + restitution) * speed / denominator)
    a.velocity -= impulse * a.inverse_mass
    b.velocity += impulse * b.inverse_mass
    a.angular_velocity -= ra.cross(impulse) * a.inverse_inertia
    b.angular_velocity += rb.cross(impulse) * b.inverse_inertia
    return True


class World:
    def __init__(self, bodies=None, gravity=(0, 980)):
        self.bodies = bodies if bodies is not None else []
        self.gravity = Vector2(gravity)
        self.collisions = 0
        self.time = 0

    def step(self, dt):
        if dt <= 0:
            return
        moving = [body for body in self.bodies if not body.fixed]
        for body in moving:
            body.velocity += self.gravity * dt
            body.position += body.velocity * dt
            body.angle = (body.angle + math.degrees(body.angular_velocity * dt)) % 360
        for _ in range(4):
            for i, a in enumerate(self.bodies):
                for b in self.bodies[i + 1:]:
                    self.collisions += int(collide(a, b))
        self.time += dt


class FixedStepper:
    def __init__(self, dt=1 / 240):
        self.dt = dt
        self.accumulator = 0

    def advance(self, elapsed, world):
        self.accumulator += max(0, min(elapsed, 0.1))
        while self.accumulator + 1e-10 >= self.dt:
            world.step(self.dt)
            self.accumulator -= self.dt
