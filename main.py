import argparse
import math
import os
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame
from pygame import Vector2

from editor import Camera, Editor, GRID
from physics import Body, SHAPES
from ui import BACKGROUND, GRAY, INK, LINE, PAPER, NumberBox, Slider, UI, draw_arrow, draw_body


WIDTH, HEIGHT = 1280, 800
WINDOW_SIZE = (1120, 700)
AREA = pygame.Rect(104, 88, 988, 532)
NAMES = {"rectangle": "Rectangle", "right_triangle": "Right triangle",
         "triangle": "Equilateral triangle", "circle": "Circle"}


class App:
    def __init__(self, screen, empty=False):
        self.screen = screen
        self.ui = UI(screen)
        self.editor = Editor(empty)
        self.camera = Camera(AREA)
        self.mouse = (0, 0)
        self.drag = None
        self.slider = None
        self.slider_before = None
        self.dialog = None
        self.dialog_sliders = []
        self.number_box = None
        self.number_before = None
        self.rects = {
            "undo": pygame.Rect(18, 18, 62, 52),
            "redo": pygame.Rect(90, 18, 62, 52),
            "delete": pygame.Rect(162, 18, 62, 52),
            "play": pygame.Rect(22, 212, 62, 62),
            "pause": pygame.Rect(22, 212, 62, 62),
            "stop": pygame.Rect(22, 294, 62, 62),
            "zoom_in": pygame.Rect(26, 444, 54, 54),
            "zoom_out": pygame.Rect(26, 512, 54, 54),
            "object": pygame.Rect(1110, 150, 152, 72),
            "shape": pygame.Rect(1110, 240, 152, 72),
            "deselect": pygame.Rect(1110, 330, 152, 60),
            "Build": pygame.Rect(18, 646, 96, 64),
            "Edit": pygame.Rect(126, 646, 96, 64),
            "View": pygame.Rect(18, 724, 204, 52),
            "up": pygame.Rect(316, 644, 50, 44),
            "left": pygame.Rect(258, 692, 50, 44),
            "right": pygame.Rect(374, 692, 50, 44),
            "down": pygame.Rect(316, 740, 50, 44),
            "flip_x": pygame.Rect(454, 650, 88, 58),
            "flip_y": pygame.Rect(454, 718, 88, 58),
            "left90": pygame.Rect(558, 650, 86, 58),
            "right90": pygame.Rect(654, 650, 86, 58),
            "left45": pygame.Rect(558, 718, 86, 58),
            "right45": pygame.Rect(654, 718, 86, 58),
            "free_rotate": pygame.Rect(758, 650, 136, 126),
            "free_move": pygame.Rect(910, 650, 136, 126),
            "ok": pygame.Rect(560, 594, 160, 52),
            "fixed": pygame.Rect(328, 538, 26, 26)
        }
        for i, shape in enumerate(SHAPES):
            self.rects[shape] = pygame.Rect(258 + i * 210, 650, 194, 126)
        self.view_boxes = [
            NumberBox("gravity_direction", "", (902, 671, 112, 38), 0, 360),
            NumberBox("gravity_strength", "", (902, 741, 112, 38), 0, 10000)
        ]

        self.view_sliders = [
            Slider("gravity_direction", "Gravity direction", (284, 680, 600, 20), 0, 360),
            Slider("gravity_strength", "Gravity Strength (cm/s²)", (284, 750, 600, 20), 0, 10000)
        ]

    def controls(self):
        e = self.editor
        editing = e.state == "editing"
        selected = editing and e.selected_body is not None
        items = [
            ("undo", "Undo", None, False, editing and bool(e.undo_stack), False),
            ("redo", "Redo", None, False, editing and bool(e.redo_stack), False),
            ("delete", "Delete", None, False, selected, False),
            ("object", "Edit Object", None, False, selected, False),
            ("shape", "Edit Shape", None, False, selected, False),
            ("deselect", "De-Select", None, False, selected, False),
            ("zoom_in", "", "plus", False, self.camera.zoom < 3, True),
            ("zoom_out", "", "minus", False, self.camera.zoom > 0.25, True),
            ("Build", "Build", None, e.tab == "Build", editing, False),
            ("Edit", "Edit", None, e.tab == "Edit", editing, False),
            ("View", "View", None, e.tab == "View", True, False)
        ]
        if editing:
            items.append(("play", "", "play", True, True, True))
        else:
            icon = "pause" if e.state == "playing" else "play"
            items.extend([("pause", "", icon, True, True, True),
                          ("stop", "", "stop", False, True, True)])
        if e.tab == "Build":
            for shape in SHAPES:
                items.append((shape, "", None, e.build_shape == shape, editing, False))
        elif e.tab == "Edit":
            for name in ("left", "right", "up", "down"):
                items.append((name, "", name, False, selected, False))
            items.extend([
                ("flip_x", "좌우 반전", None, False, selected, False),
                ("flip_y", "상하 반전", None, False, selected, False),
                ("left90", "90°", "rotate_left", False, selected, False),
                ("right90", "90°", "rotate_right", False, selected, False),
                ("left45", "45°", "rotate_left", False, selected, False),
                ("right45", "45°", "rotate_right", False, selected, False),
                ("free_rotate", "Free Rotate", "rotate_right", e.free_rotate, selected, False),
                ("free_move", "Free Move", "move", e.free_move, selected, False)
            ])
        return items

    def activate(self, name):
        e = self.editor
        if name in ("Build", "Edit", "View"):
            e.tab = name
        elif name in SHAPES:
            e.build_shape = None if e.build_shape == name else name
        elif name == "undo":
            e.undo()
        elif name == "redo":
            e.redo()
        elif name == "delete":
            e.delete()
        elif name == "deselect":
            e.selected = None
        elif name in ("object", "shape"):
            self.open_dialog(name)
        elif name == "play":
            e.play()
        elif name == "pause":
            e.pause()
        elif name == "stop":
            e.stop()
            self.camera.center.update(0, 0)
        elif name in ("zoom_in", "zoom_out"):
            self.camera.change_zoom((self.camera.zoom + (0.25 if name == "zoom_in" else -0.25)) / self.camera.zoom)
        elif name in ("left", "right", "up", "down"):
            e.move(*{"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}[name])
        elif name in ("left90", "right90", "left45", "right45"):
            e.rotate({"left90": -90, "right90": 90, "left45": -45, "right45": 45}[name])
        elif name in ("flip_x", "flip_y"):
            e.flip(name == "flip_x")
        elif name == "free_move":
            e.free_move = not e.free_move
            e.free_rotate = False
        elif name == "free_rotate":
            e.free_rotate = not e.free_rotate
            e.free_move = False

    def focus_number(self, box):
        self.number_before = self.editor.snapshot()
        self.number_box = box
        target = self.editor.selected_body if self.dialog else self.editor
        box.text = f"{getattr(target, box.key):g}"
        box.cursor = len(box.text)
        box.selected = True
        pygame.key.start_text_input()

    def finish_number(self, cancel=False):
        if self.number_box is None:
            return
        if not cancel:
            value = self.number_box.value()
            if value is not None:
                target = self.editor.selected_body if self.dialog else self.editor
                setattr(target, self.number_box.key, value)
            if not self.dialog:
                self.editor.commit(self.number_before)
        self.number_box = None
        self.number_before = None
        pygame.key.stop_text_input()

    def open_dialog(self, kind):
        body = self.editor.selected_body
        if body is None or self.editor.state != "editing":
            return
        self.dialog = {"kind": kind, "before": self.editor.snapshot()}
        if kind == "object":
            specs = [("mass", "Mass", 0.1, 20, 0.1, ""),
                     ("restitution", "Restitution", 0, 1, 0.01, ""),
                     ("direction", "Initial direction", 0, 360, 1, "°"),
                     ("speed", "Initial speed (cm/s)", 0, 2400, 10, "")]
        elif body.shape == "circle":
            specs = [("radius", "Radius (cm)", 6, 300, 1, "")]
        elif body.shape == "triangle":
            specs = [("width", "Side length (cm)", 12, 600, 1, "")]
        else:
            specs = [("width", "Width (cm)", 12, 1000, 1, ""),
                     ("height", "Height (cm)", 12, 1000, 1, "")]
        self.dialog_sliders = []
        self.dialog_boxes = []
        for i, (key, label, low, high, step, suffix) in enumerate(specs):
            self.dialog_sliders.append(Slider(key, label, (328, 232 + i * 82, 476, 20),
                                              low, high, step, suffix))
            self.dialog_boxes.append(NumberBox(key, "", (822, 223 + i * 82, 112, 38), low, high))

    def close_dialog(self, cancel=False):
        self.finish_number(cancel)
        if cancel:
            self.editor.restore(self.dialog["before"])
        else:
            self.editor.commit(self.dialog["before"])
        self.dialog = None
        self.dialog_sliders = []
        self.slider = None

    def set_slider(self, x):
        target = self.editor.selected_body if self.dialog else self.editor
        setattr(target, self.slider.key, self.slider.value_at(x))

    def finish_gesture(self, cancel=False):
        before = self.drag.get("before") if self.drag else self.slider_before
        if before is not None:
            if cancel:
                self.editor.restore(before)
            else:
                self.editor.commit(before)
        self.drag = None
        self.slider = None
        self.slider_before = None

    def rotation_ring(self):
        body = self.editor.selected_body
        if body is None:
            return None
        center = self.camera.to_screen(body.position)
        radius = max(78, min(180, body.bounding_radius() * self.camera.zoom + 32))
        handle = center + Vector2(radius, 0).rotate(body.angle)
        return center, radius, handle

    def handle_dialog(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.close_dialog()
            elif event.key == pygame.K_ESCAPE:
                self.close_dialog(True)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rects["ok"].collidepoint(event.pos):
                self.close_dialog()
            elif self.dialog["kind"] == "object" and pygame.Rect(328, 534, 180, 34).collidepoint(event.pos):
                body = self.editor.selected_body
                body.fixed = not body.fixed
            else:
                for box in self.dialog_boxes:
                    if box.rect.collidepoint(event.pos):
                        self.focus_number(box)
                        return
                for slider in self.dialog_sliders:
                    if slider.rect.inflate(18, 16).collidepoint(event.pos):
                        self.slider = slider
                        self.set_slider(event.pos[0])
                        break
        elif event.type == pygame.MOUSEMOTION and self.slider:
            self.set_slider(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.slider = None
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.slider = None

    def handle_event(self, event):
        if hasattr(event, "pos"):
            self.mouse = event.pos
        e = self.editor
        if self.number_box:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB:
                    boxes = self.dialog_boxes if self.dialog else self.view_boxes
                    index = boxes.index(self.number_box)
                    self.finish_number()
                    self.focus_number(boxes[(index + 1) % len(boxes)])
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                    self.finish_number(event.key == pygame.K_ESCAPE)
                else:
                    self.number_box.handle_key(event)
                return
            if event.type == pygame.TEXTINPUT:
                self.number_box.insert(event.text)
                return
            if event.type == pygame.MOUSEBUTTONDOWN:
                if self.number_box.rect.collidepoint(event.pos):
                    self.number_box.selected = True
                    return
                self.finish_number()
            elif event.type == pygame.WINDOWFOCUSLOST:
                self.finish_number()
        if self.dialog:
            self.handle_dialog(event)
            return
        if event.type == pygame.KEYDOWN:
            if self.drag or self.slider:
                self.finish_gesture(event.key == pygame.K_ESCAPE)
                return
            modifiers = getattr(event, "mod", 0)
            if modifiers & pygame.KMOD_CTRL and event.key == pygame.K_z:
                e.redo() if modifiers & pygame.KMOD_SHIFT else e.undo()
            elif modifiers & pygame.KMOD_CTRL and event.key == pygame.K_y:
                e.redo()
            elif event.key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                e.delete()
            elif event.key == pygame.K_SPACE:
                e.play() if e.state == "editing" else e.pause()
            elif event.key == pygame.K_ESCAPE:
                if e.state != "editing":
                    e.stop()
                    self.camera.center.update(0, 0)
                else:
                    e.selected = None
            elif e.state == "editing":
                arrows = {pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
                          pygame.K_UP: "up", pygame.K_DOWN: "down"}
                if event.key in arrows and e.tab == "Edit":
                    self.activate(arrows[event.key])
                elif event.key in (pygame.K_b, pygame.K_e, pygame.K_v):
                    e.tab = {pygame.K_b: "Build", pygame.K_e: "Edit", pygame.K_v: "View"}[event.key]
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.drag or self.slider:
                return
            if event.button == 2 and AREA.collidepoint(event.pos):
                self.start_pan(event.pos, 2)
                return
            if event.button != 1:
                return
            for name, _, _, _, enabled, _ in self.controls():
                if self.rects[name].collidepoint(event.pos):
                    if enabled:
                        self.activate(name)
                    return
            if e.tab == "View":
                for box in self.view_boxes:
                    if box.rect.collidepoint(event.pos):
                        self.focus_number(box)
                        return
                for slider in self.view_sliders:
                    if slider.rect.inflate(18, 16).collidepoint(event.pos):
                        self.slider_before = e.snapshot()
                        self.slider = slider
                        self.set_slider(event.pos[0])
                        return
            if not AREA.collidepoint(event.pos):
                return
            if e.state != "editing" or e.tab == "View" or (e.tab == "Build" and e.build_shape is None):
                self.start_pan(event.pos)
                return
            point = self.camera.to_world(event.pos)
            if e.tab == "Build":
                e.place(point)
            elif e.tab == "Edit":
                if e.free_rotate and e.selected_body:
                    center, radius, handle = self.rotation_ring()
                    if abs(Vector2(event.pos).distance_to(center) - radius) <= 12:
                        offset = Vector2(event.pos) - center
                        angle = math.degrees(math.atan2(offset.y, offset.x))
                        self.drag = {"type": "rotate", "before": e.snapshot(),
                                     "offset": e.selected_body.angle - angle}
                        return
                selected = e.selected
                e.pick(point)
                if e.selected_body is None:
                    e.selected = selected
                    self.start_pan(event.pos)
                    return
                if e.free_move and e.selected_body:
                    self.drag = {"type": "move", "before": e.snapshot(),
                                 "offset": e.selected_body.position - point}
                elif e.build_shape is None or e.selected_body is None:
                    self.start_pan(event.pos)
        elif event.type == pygame.MOUSEMOTION:
            if self.slider:
                self.set_slider(event.pos[0])
            elif self.drag:
                if self.drag["type"] == "move":
                    e.selected_body.position = self.camera.to_world(event.pos) + self.drag["offset"]
                elif self.drag["type"] == "rotate":
                    offset = Vector2(event.pos) - self.camera.to_screen(e.selected_body.position)
                    if offset.length_squared() > 1:
                        angle = math.degrees(math.atan2(offset.y, offset.x))
                        e.selected_body.angle = (angle + self.drag["offset"]) % 360
                else:
                    self.camera.center = self.drag["center"] - (Vector2(event.pos) - self.drag["start"]) / self.camera.zoom
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1 and self.slider:
                self.finish_gesture()
            elif self.drag and event.button == self.drag.get("button", 1):
                self.finish_gesture()
        elif event.type == pygame.MOUSEWHEEL:
            if not self.drag and not self.slider and AREA.collidepoint(self.mouse):
                self.camera.change_zoom((self.camera.zoom + 0.25 * event.y) / self.camera.zoom, self.mouse)
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.finish_gesture()

    def start_pan(self, point, button=1):
        self.drag = {"type": "pan", "start": Vector2(point),
                     "center": self.camera.center.copy(), "button": button}

    def draw_world(self):
        self.screen.set_clip(AREA)
        pygame.draw.rect(self.screen, (250, 250, 250), AREA)
        top_left = self.camera.to_world(AREA.topleft)
        bottom_right = self.camera.to_world(AREA.bottomright)
        for x in range(math.floor(top_left.x / GRID), math.ceil(bottom_right.x / GRID) + 1):
            px = round(self.camera.to_screen((x * GRID, 0)).x)
            color = (215, 215, 215) if x % 5 == 0 else (235, 235, 235)
            pygame.draw.line(self.screen, color, (px, AREA.top), (px, AREA.bottom))
        for y in range(math.floor(top_left.y / GRID), math.ceil(bottom_right.y / GRID) + 1):
            py = round(self.camera.to_screen((0, y * GRID)).y)
            color = (215, 215, 215) if y % 5 == 0 else (235, 235, 235)
            pygame.draw.line(self.screen, color, (AREA.left, py), (AREA.right, py))
        e = self.editor
        bodies = e.world.bodies if e.world else e.bodies
        for i, body in enumerate(bodies):
            center = self.camera.to_screen(body.position)
            draw_body(self.ui, body, center, self.camera.zoom, e.selected == i)
        body = e.selected_body
        if body and e.state == "editing":
            center = self.camera.to_screen(body.position)
            if body.speed > 0 and not body.fixed:
                length = min(110, 35 + body.speed * 0.06) * self.camera.zoom
                tip = center + Vector2(length, 0).rotate(-body.direction)
                draw_arrow(self.screen, center, tip)
            if e.tab == "Edit" and e.free_rotate:
                center, radius, handle = self.rotation_ring()
                pygame.draw.circle(self.screen, GRAY, center, round(radius), 1)
                pygame.draw.circle(self.screen, PAPER, handle, 11)
                pygame.draw.circle(self.screen, INK, handle, 11, 3)
                label = pygame.Rect(0, 0, 82, 32)
                label.center = (center.x + radius + 56, center.y)
                label.clamp_ip(AREA.inflate(-12, -12))
                pygame.draw.rect(self.screen, PAPER, label, border_radius=5)
                self.ui.text(f"{body.angle:.1f}°", label.center, 17, INK, True)
        self.screen.set_clip(None)
        pygame.draw.rect(self.screen, LINE, AREA, 1)

    def draw_view(self):
        e = self.editor
        for slider in self.view_sliders:
            slider.draw(self.ui, getattr(e, slider.key), show_value=False)
        for box in self.view_boxes:
            box.draw(self.ui, getattr(e, box.key), box is self.number_box)
        center = Vector2(1165, 715)
        pygame.draw.circle(self.screen, LINE, center, 40, 1)
        tip = center + Vector2(32, 0).rotate(-e.gravity_direction)
        draw_arrow(self.screen, center, tip)
        for text, offset in (("0°", (59, 0)), ("90°", (0, -55)),
                             ("180°", (-64, 0)), ("270°", (0, 56))):
            self.ui.text(text, center + offset, 13, GRAY, True)

    def draw_dialog(self):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 105))
        self.screen.blit(shade, (0, 0))
        rect = pygame.Rect(280, 108, 720, 560)
        pygame.draw.rect(self.screen, PAPER, rect, border_radius=14)
        pygame.draw.rect(self.screen, LINE, rect, 2, border_radius=14)
        kind = self.dialog["kind"]
        self.ui.text("Edit Object" if kind == "object" else "Edit Shape", (328, 138), 26)
        body = self.editor.selected_body
        self.ui.text(NAMES[body.shape], (328, 176), 15, GRAY)
        for slider in self.dialog_sliders:
            slider.draw(self.ui, getattr(body, slider.key), show_value=False)
        for box in self.dialog_boxes:
            box.draw(self.ui, getattr(body, box.key), box is self.number_box)
        if kind == "object":
            self.ui.checkbox(self.rects["fixed"], "Fix Object", body.fixed)
            center = Vector2(917, 164)
            pygame.draw.circle(self.screen, LINE, center, 23, 1)
            draw_arrow(self.screen, center, center + Vector2(19, 0).rotate(-body.direction))
        else:
            scale = min(1.4, 88 / body.bounding_radius())
            draw_body(self.ui, body, (640, 465), scale, True)
        self.ui.button(self.rects["ok"], "OK", active=True)

    def draw(self):
        e = self.editor
        self.ui.mouse = self.mouse
        self.screen.fill(BACKGROUND)
        pygame.draw.rect(self.screen, PAPER, (0, 0, WIDTH, 82))
        pygame.draw.line(self.screen, LINE, (0, 81), (WIDTH, 81))
        self.ui.text("PHYSICS LAB", (260, 16), 24)
        self.ui.text(f"{e.tab.upper()}   /   {len(e.bodies)} OBJECTS", (262, 51), 13, GRAY)
        state = {"editing": "EDITING", "playing": "PLAYING", "paused": "PAUSED"}[e.state]
        self.ui.text(state, (1110, 29), 17)
        if e.world:
            self.ui.text(f"{e.world.time:.2f} s", (974, 31), 15, GRAY)
        self.draw_world()
        pygame.draw.rect(self.screen, PAPER, (0, 632, WIDTH, 168))
        pygame.draw.line(self.screen, LINE, (0, 632), (WIDTH, 632))
        pygame.draw.line(self.screen, LINE, (240, 650), (240, 780))
        for name, label, icon, active, enabled, circle in self.controls():
            self.ui.button(self.rects[name], label, icon, active, enabled, circle)
        self.ui.text(f"{self.camera.zoom * 100:.0f}%", (53, 590), 14, GRAY, True)
        self.ui.text("OBJECT", (1112, 103), 13, GRAY)
        body = e.selected_body
        if e.world and e.selected is not None:
            body = e.world.bodies[e.selected]
        if body:
            title = NAMES[body.shape].replace("Equilateral triangle", "Equilateral")
            self.ui.text(title, (1112, 422), 16)
            self.ui.text("Fixed" if body.fixed else f"Mass  {body.mass:g}", (1112, 456), 15, GRAY)
            self.ui.text(f"e  {body.restitution:.2f}", (1112, 487), 15, GRAY)
            self.ui.text(f"{body.angle:.1f}°", (1112, 518), 15, GRAY)
        if e.tab == "Build":
            for shape in SHAPES:
                rect = self.rects[shape]
                active = shape == e.build_shape
                preview = Body(shape, (0, 0), width=48, height=48, radius=24)
                center = (rect.centerx, rect.y + 47)
                draw_body(self.ui, preview, center, 1)
                color = PAPER if active and e.state == "editing" else INK
                self.ui.text(NAMES[shape], (rect.centerx, rect.bottom - 24), 15, color, True)
        elif e.tab == "Edit" and body:
            self.ui.text("POSITION", (1080, 660), 12, GRAY)
            self.ui.text(f"X  {body.position.x:.1f}", (1080, 691), 15)
            self.ui.text(f"Y  {body.position.y:.1f}", (1080, 723), 15)
            self.ui.text(f"{body.angle:.1f}°", (1080, 755), 15, GRAY)
        elif e.tab == "View":
            self.draw_view()
        if self.dialog:
            self.draw_dialog()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=0)
    parser.add_argument("--screenshot")
    parser.add_argument("--empty", action="store_true")
    args = parser.parse_args()
    pygame.init()
    window = pygame.display.set_mode(WINDOW_SIZE)
    screen = pygame.Surface((WIDTH, HEIGHT))
    pygame.display.set_caption("Physics Editor")
    app = App(screen, args.empty)
    clock = pygame.time.Clock()
    running = True
    frame = 0
    while running:
        elapsed = clock.tick(60) / 1000
        for event in pygame.event.get():
            if hasattr(event, "pos"):
                event.pos = (event.pos[0] * WIDTH / WINDOW_SIZE[0],
                             event.pos[1] * HEIGHT / WINDOW_SIZE[1])
            if event.type == pygame.QUIT:
                running = False
            else:
                app.handle_event(event)
        app.editor.update(elapsed)
        app.draw()
        pygame.transform.smoothscale(screen, WINDOW_SIZE, window)
        pygame.display.flip()
        frame += 1
        if args.frames and frame >= args.frames:
            running = False
    if args.screenshot:
        path = Path(args.screenshot)
        path.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(screen, str(path))
    pygame.quit()


if __name__ == "__main__":
    main()
