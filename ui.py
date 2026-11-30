import math
import os
from pathlib import Path

import pygame
from pygame import Vector2


INK = (38, 38, 38)
GRAY = (118, 118, 118)
LINE = (219, 219, 219)
PAPER = (255, 255, 255)
BACKGROUND = (245, 245, 245)


class UI:
    def __init__(self, screen):
        self.screen = screen
        self.fonts = {}
        path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/malgun.ttf"
        self.font_path = str(path) if path.exists() else pygame.font.match_font("arial")
        self.mouse = (0, 0)

    def text(self, value, position, size=18, color=INK, center=False):
        if size not in self.fonts:
            self.fonts[size] = pygame.font.Font(self.font_path, size)
        image = self.fonts[size].render(str(value), True, color)
        rect = image.get_rect(center=position) if center else image.get_rect(topleft=position)
        self.screen.blit(image, rect)

    def button(self, rect, label="", icon=None, active=False, enabled=True, circle=False):
        fill = INK if active else PAPER
        color = PAPER if active else INK
        border = INK if active else LINE
        if not enabled:
            fill, color, border = (239, 239, 239), (181, 181, 181), (229, 229, 229)
        elif rect.collidepoint(self.mouse) and not active:
            fill, border = (234, 234, 234), (155, 155, 155)
        radius = rect.width // 2 if circle else 8
        pygame.draw.rect(self.screen, fill, rect, border_radius=radius)
        pygame.draw.rect(self.screen, border, rect, 1, border_radius=radius)
        lines = label.split("\n") if label else []
        if icon:
            y = rect.centery - (14 if lines else 0)
            self.icon(icon, (rect.centerx, y), color, min(19, rect.height // 4))
        if lines:
            gap = 15 if rect.height < 80 else 26
            y = rect.bottom - gap - (len(lines) - 1) * 21 if icon else rect.centery - (len(lines) - 1) * 11
            for i, line in enumerate(lines):
                self.text(line, (rect.centerx, y + i * 21), 15 if rect.height < 80 else 17, color, True)

    def icon(self, name, center, color=INK, size=16):
        x, y = center
        s = size
        if name in ("left", "right", "up", "down", "play"):
            points = [Vector2(-s * 0.65, -s), Vector2(s, 0), Vector2(-s * 0.65, s)]
            angle = {"left": 180, "right": 0, "up": -90, "down": 90, "play": 0}[name]
            pygame.draw.polygon(self.screen, color, [p.rotate(angle) + center for p in points])
        elif name == "pause":
            for dx in (-s * 0.65, s * 0.25):
                pygame.draw.rect(self.screen, color, (x + dx, y - s, s * 0.4, s * 2), border_radius=2)
        elif name == "stop":
            pygame.draw.rect(self.screen, color, (x - s, y - s, s * 2, s * 2), border_radius=2)
        elif name in ("plus", "minus"):
            pygame.draw.line(self.screen, color, (x - s, y), (x + s, y), 3)
            if name == "plus":
                pygame.draw.line(self.screen, color, (x, y - s), (x, y + s), 3)
        elif name in ("undo", "redo", "rotate_left", "rotate_right"):
            reverse = name in ("redo", "rotate_right")
            points = []
            for i in range(25):
                angle = math.radians(-140 + i * 270 / 24)
                px, py = math.cos(angle) * s, math.sin(angle) * s
                points.append((x + (-px if reverse else px), y + py))
            pygame.draw.lines(self.screen, color, False, points, 3)
            tip = Vector2(points[0])
            direction = (tip - Vector2(points[1])).normalize()
            side = Vector2(-direction.y, direction.x)
            pygame.draw.polygon(self.screen, color,
                                [tip + direction * 5, tip - direction * 6 + side * 6,
                                 tip - direction * 6 - side * 6])
        elif name == "delete":
            pygame.draw.rect(self.screen, color, (x - s * 0.65, y - s * 0.55, s * 1.3, s * 1.4), 2, 2)
            pygame.draw.line(self.screen, color, (x - s, y - s * 0.85), (x + s, y - s * 0.85), 3)
            pygame.draw.line(self.screen, color, (x - s * 0.3, y - s * 1.1), (x + s * 0.3, y - s * 1.1), 3)
            for dx in (-s * 0.2, s * 0.2):
                pygame.draw.line(self.screen, color, (x + dx, y - s * 0.25), (x + dx, y + s * 0.6), 2)
        elif name in ("flip_x", "flip_y"):
            for sign in (-1, 1):
                points = [Vector2(sign * s, 0), Vector2(sign * s * 0.3, -s * 0.7),
                          Vector2(sign * s * 0.3, s * 0.7)]
                if name == "flip_y":
                    points = [p.rotate(90) for p in points]
                pygame.draw.polygon(self.screen, color, [p + center for p in points], 2)
        elif name == "move":
            for direction, offset in (("left", (-s, 0)), ("right", (s, 0)),
                                      ("up", (0, -s)), ("down", (0, s))):
                self.icon(direction, (x + offset[0], y + offset[1]), color, s / 2)
        elif name == "build":
            pygame.draw.rect(self.screen, color, (x - s, y - s, s * 2, s * 2), 2)
        elif name == "edit":
            pygame.draw.line(self.screen, color, (x - s, y + s), (x + s * 0.7, y - s * 0.7), 5)
            pygame.draw.line(self.screen, color, (x + s * 0.3, y - s * 1.1), (x + s * 1.1, y - s * 0.3), 3)
        elif name == "lock":
            pygame.draw.rect(self.screen, color, (x - 5, y, 10, 8), 1, 2)
            pygame.draw.arc(self.screen, color, (x - 4, y - 6, 8, 10), 0, math.pi, 2)

    def checkbox(self, rect, label, checked, enabled=True):
        color = INK if enabled else GRAY
        pygame.draw.rect(self.screen, PAPER, rect, border_radius=4)
        pygame.draw.rect(self.screen, color, rect, 1, border_radius=4)
        if checked:
            points = [(rect.x + 5, rect.centery), (rect.x + 10, rect.bottom - 6),
                      (rect.right - 5, rect.y + 6)]
            pygame.draw.lines(self.screen, color, False, points, 3)
        self.text(label, (rect.right + 12, rect.centery - 13), 18, color)


class NumberBox:
    def __init__(self, key, label, rect, low, high):
        self.key = key
        self.label = label
        self.rect = pygame.Rect(rect)
        self.low, self.high = low, high
        self.text = ""
        self.cursor = 0
        self.selected = False

    def insert(self, text):
        if any(char not in "0123456789.+-" for char in text):
            return
        if self.selected:
            self.text = ""
            self.cursor = 0
            self.selected = False
        if len(self.text) + len(text) <= 14:
            self.text = self.text[:self.cursor] + text + self.text[self.cursor:]
            self.cursor += len(text)

    def handle_key(self, event):
        if event.key == pygame.K_a and getattr(event, "mod", 0) & pygame.KMOD_CTRL:
            self.selected = True
        elif event.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
            if self.selected:
                self.text = ""
                self.cursor = 0
            elif event.key == pygame.K_BACKSPACE and self.cursor > 0:
                self.text = self.text[:self.cursor - 1] + self.text[self.cursor:]
                self.cursor -= 1
            elif event.key == pygame.K_DELETE:
                self.text = self.text[:self.cursor] + self.text[self.cursor + 1:]
            self.selected = False
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_HOME, pygame.K_END):
            if event.key == pygame.K_HOME:
                self.cursor = 0
            elif event.key == pygame.K_END:
                self.cursor = len(self.text)
            else:
                self.cursor = max(0, min(len(self.text), self.cursor + (-1 if event.key == pygame.K_LEFT else 1)))
            self.selected = False

    def value(self):
        try:
            value = float(self.text)
        except ValueError:
            return None
        if not math.isfinite(value):
            return None
        return max(self.low, min(self.high, value))

    def draw(self, ui, value, active):
        if self.label:
            ui.text(self.label, (self.rect.x, self.rect.y - 36), 18)
        pygame.draw.rect(ui.screen, PAPER, self.rect, border_radius=6)
        pygame.draw.rect(ui.screen, INK if active else LINE, self.rect, 2 if active else 1, border_radius=6)
        text = self.text if active else f"{value:g}"
        color = INK
        if active and self.selected:
            pygame.draw.rect(ui.screen, INK, self.rect.inflate(-22, -14), border_radius=2)
            color = PAPER
        ui.text(text, (self.rect.x + 16, self.rect.y + 10), 18, color)
        if active and not self.selected:
            width = ui.fonts[18].size(text[:self.cursor])[0]
            x = self.rect.x + 16 + width
            pygame.draw.line(ui.screen, INK, (x, self.rect.y + 10), (x, self.rect.bottom - 10))


class Slider:
    def __init__(self, key, label, rect, low, high, step=1, suffix=""):
        self.key = key
        self.label = label
        self.rect = pygame.Rect(rect)
        self.low, self.high, self.step = low, high, step
        self.suffix = suffix

    def value_at(self, x):
        ratio = max(0, min(1, (x - self.rect.x) / self.rect.width))
        value = self.low + (self.high - self.low) * ratio
        value = self.low + round((value - self.low) / self.step) * self.step
        return round(max(self.low, min(self.high, value)), 4)

    def draw(self, ui, value, show_value=True):
        rect = self.rect
        ratio = max(0, min(1, (value - self.low) / (self.high - self.low)))
        x = rect.x + rect.width * ratio
        ui.text(self.label, (rect.x, rect.y - 29), 17)
        pygame.draw.line(ui.screen, LINE, (rect.x, rect.centery), (rect.right, rect.centery), 4)
        pygame.draw.line(ui.screen, INK, (rect.x, rect.centery), (x, rect.centery), 4)
        pygame.draw.circle(ui.screen, PAPER, (round(x), rect.centery), 9)
        pygame.draw.circle(ui.screen, INK, (round(x), rect.centery), 9, 2)
        if not show_value:
            return
        box = pygame.Rect(rect.right + 18, rect.y - 9, 112, 38)
        pygame.draw.rect(ui.screen, BACKGROUND, box, border_radius=5)
        ui.text(f"{value:g}{self.suffix}", box.center, 16, INK, True)


def draw_body(ui, body, center, scale, selected=False):
    color = (114, 114, 114) if body.fixed else (213, 213, 213)
    center = Vector2(center)
    if body.shape == "circle":
        radius = max(1, round(body.radius * scale))
        pygame.draw.circle(ui.screen, color, center, radius)
        if selected:
            pygame.draw.circle(ui.screen, PAPER, center, radius + 3, 3)
        pygame.draw.circle(ui.screen, INK, center, radius, 3 if selected else 1)
    else:
        vertices = [point.rotate(body.angle) * scale + center for point in body.local_vertices()]
        pygame.draw.polygon(ui.screen, color, vertices)
        if selected:
            pygame.draw.polygon(ui.screen, PAPER, vertices, 7)
        pygame.draw.polygon(ui.screen, INK, vertices, 3 if selected else 1)
    if body.fixed:
        ui.icon("lock", center, PAPER)
    elif selected:
        pygame.draw.circle(ui.screen, PAPER, center, 4)
        pygame.draw.circle(ui.screen, INK, center, 2)


def draw_arrow(screen, start, end, color=INK, width=2):
    start, end = Vector2(start), Vector2(end)
    offset = end - start
    if offset.length_squared() < 1:
        return
    direction = offset.normalize()
    side = Vector2(-direction.y, direction.x)
    pygame.draw.line(screen, color, start, end, width)
    pygame.draw.polygon(screen, color,
                        [end, end - direction * 10 + side * 5, end - direction * 10 - side * 5])
