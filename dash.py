from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import random
import math
from PIL import Image
import numpy as np

# ═══════════════════════════════════════════════════════════════
#  WINDOW & LAYOUT
# ═══════════════════════════════════════════════════════════════
WIN_W = 700
WIN_H = 500
GROUND_Y = 50
CEILING_Y = 450
PLAY_H = CEILING_Y - GROUND_Y

SHIP_W = 36
SHIP_H = 24
PLAYER_X = 150.0

GRAVITY = -0.35
LIFT_ACC = 0.75
MAX_VEL = 6.5

# ═══════════════════════════════════════════════════════════════
#  GLOBALS
# ═══════════════════════════════════════════════════════════════
state = "menu"
show_hitbox = False
playerY = float(GROUND_Y + PLAY_H // 2)
velY = 0.0
space_held = False
scroll_speed = 4.0
score = 0
obstacles = []
current_level = "easy"
high_scores = {"easy": 0, "medium": 0, "hard": 0}

OBS_SPACING = {"easy": 120, "medium": 155, "hard": 130}

ship_texture_id = None


# ═══════════════════════════════════════════════════════════════
#  TEXTURE LOADER
# ═══════════════════════════════════════════════════════════════
def load_ship_texture(path="ship.png"):
    global ship_texture_id
    try:
        img = Image.open(path).convert("RGBA")
        img = img.transpose(Image.FLIP_TOP_BOTTOM)
        img_data = np.array(img, dtype=np.uint8)

        tex_id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex_id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA,
            img.width,
            img.height,
            0,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            img_data,
        )
        ship_texture_id = tex_id
        print(f"[OK] ship texture loaded from '{path}'")
    except Exception as e:
        print(f"[WARNING] Could not load ship texture: {e}")
        print("[INFO] Falling back to default drawn ship.")
        ship_texture_id = None


# ═══════════════════════════════════════════════════════════════
#  DRAW HELPERS
# ═══════════════════════════════════════════════════════════════
def draw_rect(x, y, w, h, r, g, b, a=1.0):
    glColor4f(r, g, b, a)
    glBegin(GL_QUADS)
    glVertex2f(x, y)
    glVertex2f(x + w, y)
    glVertex2f(x + w, y + h)
    glVertex2f(x, y + h)
    glEnd()


def draw_text(x, y, text, r=1, g=1, b=1, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(r, g, b)
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))


def draw_text_big(x, y, text, r=1, g=1, b=1):
    draw_text(x, y, text, r, g, b, GLUT_BITMAP_TIMES_ROMAN_24)


# ═══════════════════════════════════════════════════════════════
#  COLLISION HELPERS
# ═══════════════════════════════════════════════════════════════
def segment_intersects_rect(x1, y1, x2, y2, rx, ry, rw, rh):
    dx = x2 - x1
    dy = y2 - y1
    p = [-dx, dx, -dy, dy]
    q = [x1 - rx, rx + rw - x1, y1 - ry, ry + rh - y1]
    t0, t1 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if pi == 0:
            if qi < 0:
                return False
        elif pi < 0:
            t0 = max(t0, qi / pi)
        else:
            t1 = min(t1, qi / pi)
        if t0 > t1:
            return False
    return True


def rect_overlap(x1, y1, w1, h1, x2, y2, w2, h2):
    return not (x1 + w1 < x2 or x1 > x2 + w2 or y1 + h1 < y2 or y1 > y2 + h2)


# ═══════════════════════════════════════════════════════════════
#  EASY LEVEL SPAWN  (GL_LINES only)
# ═══════════════════════════════════════════════════════════════
def next_x():
    if not obstacles:
        return float(WIN_W + 80)
    xs = []
    for o in obstacles:
        if o["type"] == "line":
            xs.append(o["x1"])
        elif o["type"] == "rotating_tri":
            xs.append(o["cx"])
        else:
            xs.append(o["x"])
    return max(xs) + OBS_SPACING[current_level]


def spawn_easy():
    sx = next_x()
    p = random.choice(["horizontal", "vertical", "diagonal", "scattered"])
    if p == "horizontal":
        y = random.randint(GROUND_Y + 40, CEILING_Y - 40)
        obstacles.append(
            {
                "type": "line",
                "x1": sx,
                "y1": y,
                "x2": sx + random.randint(50, 130),
                "y2": y,
            }
        )
    elif p == "vertical":
        x = sx + random.randint(0, 30)
        y1b = random.randint(GROUND_Y + 30, GROUND_Y + 100)
        y2b = min(y1b + random.randint(40, 90), CEILING_Y - 80)
        obstacles.append({"type": "line", "x1": x, "y1": y1b, "x2": x, "y2": y2b})
        y1t = random.randint(CEILING_Y - 120, CEILING_Y - 50)
        y2t = min(y1t + random.randint(40, 70), CEILING_Y - 10)
        if y1t > y2b + 55:
            obstacles.append({"type": "line", "x1": x, "y1": y1t, "x2": x, "y2": y2t})
    elif p == "diagonal":
        x1 = sx
        y1 = random.randint(GROUND_Y + 30, CEILING_Y - 30)
        ln = random.randint(60, 140)
        ag = random.uniform(-60, 60)
        x2 = x1 + ln * math.cos(math.radians(ag))
        y2 = max(GROUND_Y + 5, min(CEILING_Y - 5, y1 + ln * math.sin(math.radians(ag))))
        obstacles.append({"type": "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2})
    else:
        for _ in range(random.randint(3, 5)):
            x1 = sx + random.randint(0, 100)
            y1 = random.randint(GROUND_Y + 30, CEILING_Y - 30)
            ln = random.randint(25, 70)
            ag = random.uniform(-90, 90)
            x2 = x1 + ln * math.cos(math.radians(ag))
            y2 = max(
                GROUND_Y + 5, min(CEILING_Y - 5, y1 + ln * math.sin(math.radians(ag)))
            )
            obstacles.append({"type": "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2})


# ═══════════════════════════════════════════════════════════════
#  MEDIUM LEVEL SPAWN
# ═══════════════════════════════════════════════════════════════
def spawn_medium():
    sx = next_x()
    p = random.choice(
        [
            "debris",
            "spike_cluster",
            "zigzag",
            "mini_tunnel",
            "tri_scatter",
            "mixed_field",
        ]
    )

    if p == "debris":
        for _ in range(random.randint(3, 6)):
            w = random.randint(25, 55)
            h = random.randint(20, 65)
            obstacles.append(
                {
                    "type": "block",
                    "x": sx + random.randint(0, 120),
                    "y": random.randint(GROUND_Y + 40, CEILING_Y - 80),
                    "w": w,
                    "h": h,
                }
            )

    elif p == "spike_cluster":
        base_y = random.choice([GROUND_Y + 20, CEILING_Y - 20])
        sk = "spike_up" if base_y < WIN_H / 2 else "spike_down"
        for i in range(random.randint(3, 6)):
            obstacles.append(
                {"type": sk, "x": sx + i * 32, "y": base_y, "w": 28, "h": 28}
            )

    elif p == "zigzag":
        y = random.randint(GROUND_Y + 60, CEILING_Y - 60)
        for i in range(5):
            obstacles.append(
                {
                    "type": "block",
                    "x": sx + i * 65,
                    "y": y + (i % 2) * 90 - 45,
                    "w": 40,
                    "h": 40,
                }
            )

    elif p == "mini_tunnel":
        gy = random.randint(GROUND_Y + 100, CEILING_Y - 100)
        gs = random.randint(85, 125)
        obstacles.append(
            {
                "type": "block",
                "x": sx,
                "y": GROUND_Y,
                "w": 65,
                "h": gy - gs // 2 - GROUND_Y,
            }
        )
        obstacles.append(
            {
                "type": "block",
                "x": sx,
                "y": gy + gs // 2,
                "w": 65,
                "h": CEILING_Y - (gy + gs // 2),
            }
        )

    elif p == "tri_scatter":
        for i in range(random.randint(4, 7)):
            x = sx + i * random.randint(20, 45)
            y = random.randint(GROUND_Y + 20, CEILING_Y - 20)
            sk = random.choice(["spike_up", "spike_down"])
            sz = random.randint(22, 38)
            obstacles.append({"type": sk, "x": x, "y": y, "w": sz, "h": sz})

    elif p == "mixed_field":
        for _ in range(random.randint(2, 4)):
            w = random.randint(22, 45)
            h = random.randint(18, 50)
            obstacles.append(
                {
                    "type": "block",
                    "x": sx + random.randint(0, 100),
                    "y": random.randint(GROUND_Y + 40, CEILING_Y - 70),
                    "w": w,
                    "h": h,
                }
            )
        for _ in range(random.randint(2, 4)):
            x = sx + random.randint(0, 110)
            y = random.randint(GROUND_Y + 20, CEILING_Y - 20)
            sk = random.choice(["spike_up", "spike_down"])
            sz = random.randint(20, 35)
            obstacles.append({"type": sk, "x": x, "y": y, "w": sz, "h": sz})


# ═══════════════════════════════════════════════════════════════
#  HARD LEVEL SPAWN
# ═══════════════════════════════════════════════════════════════
def spawn_hard():
    sx = next_x()
    p = random.choice(
        [
            "line_field",
            "moving_blocks",
            "rotating_tris",
            "chaos_mix",
            "gate",
        ]
    )

    if p == "line_field":
        for _ in range(random.randint(3, 5)):
            x1 = sx + random.randint(0, 100)
            y1 = random.randint(GROUND_Y + 30, CEILING_Y - 30)
            ln = random.randint(40, 120)
            ag = random.uniform(-70, 70)
            x2 = x1 + ln * math.cos(math.radians(ag))
            y2 = max(
                GROUND_Y + 5, min(CEILING_Y - 5, y1 + ln * math.sin(math.radians(ag)))
            )
            obstacles.append({"type": "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2})

    elif p == "moving_blocks":
        for _ in range(random.randint(2, 4)):
            w = random.randint(28, 55)
            h = random.randint(25, 55)
            cx = sx + random.randint(0, 110)
            cy = random.randint(GROUND_Y + 60, CEILING_Y - 80)
            spd = random.uniform(1.2, 2.8) * random.choice([-1, 1])
            obstacles.append(
                {"type": "moving_block", "x": cx, "y": cy, "w": w, "h": h, "vy": spd}
            )

    elif p == "rotating_tris":
        for _ in range(random.randint(2, 4)):
            cx = sx + random.randint(0, 110)
            cy = random.randint(GROUND_Y + 60, CEILING_Y - 60)
            sz = random.randint(24, 42)
            spd = random.uniform(1.5, 3.5) * random.choice([-1, 1])
            obstacles.append(
                {
                    "type": "rotating_tri",
                    "cx": cx,
                    "cy": cy,
                    "size": sz,
                    "angle": 0.0,
                    "rot_speed": spd,
                }
            )

    elif p == "chaos_mix":
        x1 = sx
        y1 = random.randint(GROUND_Y + 40, CEILING_Y - 40)
        x2 = sx + random.randint(50, 110)
        y2 = max(GROUND_Y + 5, min(CEILING_Y - 5, y1 + random.randint(-80, 80)))
        obstacles.append({"type": "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2})
        obstacles.append(
            {
                "type": "moving_block",
                "x": sx + 60,
                "y": random.randint(GROUND_Y + 60, CEILING_Y - 80),
                "w": 35,
                "h": 35,
                "vy": random.uniform(1.5, 2.5) * random.choice([-1, 1]),
            }
        )
        obstacles.append(
            {
                "type": "rotating_tri",
                "cx": sx + 110,
                "cy": random.randint(GROUND_Y + 70, CEILING_Y - 70),
                "size": 32,
                "angle": 0.0,
                "rot_speed": random.uniform(2.0, 3.5) * random.choice([-1, 1]),
            }
        )

    elif p == "gate":
        x1g = sx + 10
        x2g = sx + 70
        mid = random.randint(GROUND_Y + 120, CEILING_Y - 120)
        gap = random.randint(55, 80)
        top_y = mid + gap
        if top_y < CEILING_Y - 20:
            obstacles.append(
                {"type": "line", "x1": x1g, "y1": top_y, "x2": x2g, "y2": top_y}
            )
        bot_y = mid - gap
        if bot_y > GROUND_Y + 20:
            obstacles.append(
                {"type": "line", "x1": x1g, "y1": bot_y, "x2": x2g, "y2": bot_y}
            )
        obstacles.append(
            {
                "type": "moving_block",
                "x": x1g + 5,
                "y": mid - 15,
                "w": 36,
                "h": 30,
                "vy": 2.0 * random.choice([-1, 1]),
            }
        )


# ═══════════════════════════════════════════════════════════════
#  RESET
# ═══════════════════════════════════════════════════════════════
def reset_game():
    global playerY, velY, score, scroll_speed, space_held
    playerY = float(GROUND_Y + PLAY_H // 2)
    velY = 0.0
    score = 0
    scroll_speed = 4.0
    space_held = False
    obstacles.clear()
    spawner = {"easy": spawn_easy, "medium": spawn_medium, "hard": spawn_hard}[
        current_level
    ]
    for _ in range(6):
        spawner()


# ═══════════════════════════════════════════════════════════════
#  UPDATE SPECIAL OBSTACLES
# ═══════════════════════════════════════════════════════════════
def update_obstacles():
    for o in obstacles:
        if o["type"] == "moving_block":
            o["y"] += o["vy"]
            if o["y"] <= GROUND_Y + 5 or o["y"] + o["h"] >= CEILING_Y - 5:
                o["vy"] *= -1
        elif o["type"] == "rotating_tri":
            o["angle"] = (o["angle"] + o["rot_speed"]) % 360


# ═══════════════════════════════════════════════════════════════
#  COLLISION
# ═══════════════════════════════════════════════════════════════
def check_collision():
    global state
    if playerY <= GROUND_Y or playerY + SHIP_H >= CEILING_Y:
        state = "dead"
        return
    rx, ry, rw, rh = PLAYER_X, playerY, SHIP_W, SHIP_H

    for o in obstacles:
        hit = False
        t = o["type"]
        if t == "line":
            hit = segment_intersects_rect(
                o["x1"], o["y1"], o["x2"], o["y2"], rx, ry, rw, rh
            )
        elif t in ("block", "moving_block"):
            hit = rect_overlap(rx, ry, rw, rh, o["x"], o["y"], o["w"], o["h"])
        elif t == "spike_up":
            hit = rect_overlap(rx, ry, rw, rh, o["x"], o["y"], o["w"], o["h"])
        elif t == "spike_down":
            hit = rect_overlap(rx, ry, rw, rh, o["x"], o["y"] - o["h"], o["w"], o["h"])
        elif t == "rotating_tri":
            cx = o["cx"]
            cy = o["cy"]
            r = o["size"]
            ship_cx = rx + rw / 2
            ship_cy = ry + rh / 2
            dist = math.hypot(cx - ship_cx, cy - ship_cy)
            hit = dist < r + max(rw, rh) / 2
        if hit:
            state = "dead"
            return


# ═══════════════════════════════════════════════════════════════
#  DRAW OBSTACLES
# ═══════════════════════════════════════════════════════════════
def draw_obstacles():
    for o in obstacles:
        t = o["type"]

        if t == "line":
            glColor3f(0.0, 1.0, 0.9)
            glLineWidth(2.5)
            glBegin(GL_LINES)
            glVertex2f(o["x1"], o["y1"])
            glVertex2f(o["x2"], o["y2"])
            glEnd()

        elif t in ("block", "moving_block"):
            ox, oy, ow, oh = o["x"], o["y"], o["w"], o["h"]
            if t == "moving_block":
                glColor3f(0.9, 0.5, 0.0)
            else:
                glColor3f(0.5, 0.1, 0.9)
            glBegin(GL_QUADS)
            glVertex2f(ox, oy)
            glVertex2f(ox + ow, oy)
            glVertex2f(ox + ow, oy + oh)
            glVertex2f(ox, oy + oh)
            glEnd()
            (
                glColor3f(1.0, 0.8, 0.2)
                if t == "moving_block"
                else glColor3f(0.9, 0.3, 1.0)
            )
            glLineWidth(2.0)
            glBegin(GL_LINE_LOOP)
            glVertex2f(ox, oy)
            glVertex2f(ox + ow, oy)
            glVertex2f(ox + ow, oy + oh)
            glVertex2f(ox, oy + oh)
            glEnd()

        elif t in ("spike_up", "spike_down"):
            ox, oy, ow, oh = o["x"], o["y"], o["w"], o["h"]
            glColor3f(1.0, 0.2, 0.2)
            glBegin(GL_TRIANGLES)
            if t == "spike_up":
                glVertex2f(ox, oy)
                glVertex2f(ox + ow, oy)
                glVertex2f(ox + ow / 2, oy + oh)
            else:
                glVertex2f(ox, oy)
                glVertex2f(ox + ow, oy)
                glVertex2f(ox + ow / 2, oy - oh)
            glEnd()
            glColor3f(1.0, 0.5, 0.5)
            glLineWidth(1.5)
            glBegin(GL_LINE_LOOP)
            if t == "spike_up":
                glVertex2f(ox, oy)
                glVertex2f(ox + ow, oy)
                glVertex2f(ox + ow / 2, oy + oh)
            else:
                glVertex2f(ox, oy)
                glVertex2f(ox + ow, oy)
                glVertex2f(ox + ow / 2, oy - oh)
            glEnd()

        elif t == "rotating_tri":
            cx = o["cx"]
            cy = o["cy"]
            sz = o["size"]
            ang = o["angle"]
            glPushMatrix()
            glTranslatef(cx, cy, 0)
            glRotatef(ang, 0, 0, 1)
            glColor3f(1.0, 0.1, 0.5)
            glBegin(GL_TRIANGLES)
            glVertex2f(0, sz)
            glVertex2f(-sz * 0.866, -sz * 0.5)
            glVertex2f(sz * 0.866, -sz * 0.5)
            glEnd()
            glColor3f(1.0, 0.5, 0.8)
            glLineWidth(1.5)
            glBegin(GL_LINE_LOOP)
            glVertex2f(0, sz)
            glVertex2f(-sz * 0.866, -sz * 0.5)
            glVertex2f(sz * 0.866, -sz * 0.5)
            glEnd()
            glPopMatrix()

        # Hitbox overlay
        if show_hitbox:
            glColor3f(1.0, 0.0, 0.0)
            glLineWidth(1.0)
            if t == "line":
                glBegin(GL_LINES)
                glVertex2f(o["x1"], o["y1"])
                glVertex2f(o["x2"], o["y2"])
                glEnd()
            elif t == "rotating_tri":
                cx = o["cx"]
                cy = o["cy"]
                r = o["size"]
                glBegin(GL_LINE_LOOP)
                for i in range(16):
                    a = math.radians(i * 22.5)
                    glVertex2f(cx + r * math.cos(a), cy + r * math.sin(a))
                glEnd()
            else:
                hy = o["y"] - o["h"] if t == "spike_down" else o["y"]
                glBegin(GL_LINE_LOOP)
                glVertex2f(o["x"], hy)
                glVertex2f(o["x"] + o["w"], hy)
                glVertex2f(o["x"] + o["w"], hy + o["h"])
                glVertex2f(o["x"], hy + o["h"])
                glEnd()


# ═══════════════════════════════════════════════════════════════
#  DRAW SHIP  (texture if loaded, else fallback to drawn ship)
# ═══════════════════════════════════════════════════════════════
def draw_ship():
    glPushMatrix()
    cx = PLAYER_X + SHIP_W / 2
    cy = playerY + SHIP_H / 2
    glTranslatef(cx, cy, 0)
    glRotatef(max(-35.0, min(velY * 6.0, 35.0)), 0, 0, 1)
    glTranslatef(-cx, -cy, 0)

    # Thruster flame (always drawn regardless of texture)
    if space_held:
        glColor3f(1.0, 0.4, 0.0)
        glBegin(GL_TRIANGLES)
        glVertex2f(PLAYER_X, playerY + 4)
        glVertex2f(PLAYER_X, playerY + SHIP_H - 4)
        glVertex2f(PLAYER_X - random.randint(10, 20), playerY + SHIP_H / 2)
        glEnd()

    if ship_texture_id is not None:
        # ── Textured ship ──
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, ship_texture_id)
        glColor4f(1, 1, 1, 1)
        glBegin(GL_QUADS)
        glTexCoord2f(0, 0)
        glVertex2f(PLAYER_X, playerY)
        glTexCoord2f(1, 0)
        glVertex2f(PLAYER_X + SHIP_W, playerY)
        glTexCoord2f(1, 1)
        glVertex2f(PLAYER_X + SHIP_W, playerY + SHIP_H)
        glTexCoord2f(0, 1)
        glVertex2f(PLAYER_X, playerY + SHIP_H)
        glEnd()
        glDisable(GL_TEXTURE_2D)
    else:
        # ── Fallback: original drawn ship ──
        draw_rect(PLAYER_X, playerY, SHIP_W, SHIP_H, 1.0, 0.8, 0.0)
        draw_rect(PLAYER_X + 18, playerY + 10, 14, 10, 0.0, 0.8, 1.0)

    glPopMatrix()


# ═══════════════════════════════════════════════════════════════
#  DRAW SCENES
# ═══════════════════════════════════════════════════════════════
def draw_menu():
    draw_rect(0, 0, WIN_W, WIN_H, 0.04, 0.04, 0.18)
    draw_text_big(168, 430, "GEOMETRY  DASH  -  SHIP  MODE", 1.0, 0.85, 0.0)

    draw_rect(200, 345, 300, 50, 0.0, 0.5, 0.25)
    draw_text_big(248, 367, "1.  Easy  Level", 1.0, 1.0, 1.0)
    draw_rect(200, 278, 300, 50, 0.65, 0.32, 0.0)
    draw_text_big(248, 300, "2.  Medium  Level", 1.0, 1.0, 1.0)
    draw_rect(200, 211, 300, 50, 0.55, 0.0, 0.0)
    draw_text_big(248, 233, "3.  Hard  Level", 1.0, 0.5, 0.5)

    draw_rect(170, 105, 360, 92, 0.08, 0.08, 0.22)
    draw_text_big(242, 172, "BEST  SCORES", 0.9, 0.8, 0.0)
    draw_text(200, 150, f"Easy   : {int(high_scores['easy'])}", 0.0, 1.0, 0.6)
    draw_text(200, 130, f"Medium : {int(high_scores['medium'])}", 1.0, 0.65, 0.1)
    draw_text(200, 110, f"Hard   : {int(high_scores['hard'])}", 1.0, 0.3, 0.3)

    draw_text(180, 65, "Press 1 or 2 or 3 to play  |  ESC to quit", 0.5, 0.5, 0.5)

    draw_rect(1, 1, 700, 20, 0.08, 0.08, 0.22)
    draw_text(
        80,
        3,
        "Developed By:- Arafat (6489), Abdullah (6115), Badhon (6388)",
        0.5,
        0.3,
        0.5,
    )


def draw_game_world():
    bg = {
        "easy": (0.05, 0.05, 0.18),
        "medium": (0.12, 0.04, 0.04),
        "hard": (0.04, 0.02, 0.08),
    }[current_level]
    draw_rect(0, 0, WIN_W, WIN_H, *bg)
    draw_rect(0, 0, WIN_W, GROUND_Y, 0.15, 0.1, 0.3)
    draw_rect(0, CEILING_Y, WIN_W, WIN_H - CEILING_Y, 0.15, 0.1, 0.3)

    glColor3f(0.9, 0.2, 0.9)
    glLineWidth(4.0)
    glBegin(GL_LINES)
    glVertex2f(0, GROUND_Y)
    glVertex2f(WIN_W, GROUND_Y)
    glVertex2f(0, CEILING_Y)
    glVertex2f(WIN_W, CEILING_Y)
    glEnd()

    draw_obstacles()

    # Ship
    draw_ship()

    # Hitbox outline
    if show_hitbox:
        glColor3f(1.0, 0.0, 0.0)
        glLineWidth(1.5)
        glBegin(GL_LINE_LOOP)
        glVertex2f(PLAYER_X, playerY)
        glVertex2f(PLAYER_X + SHIP_W, playerY)
        glVertex2f(PLAYER_X + SHIP_W, playerY + SHIP_H)
        glVertex2f(PLAYER_X, playerY + SHIP_H)
        glEnd()

    lbl = {"easy": "EASY", "medium": "MEDIUM", "hard": "HARD"}[current_level]
    hs = high_scores[current_level]
    draw_text(10, WIN_H - 28, f"Score: {int(score)}")
    draw_text(10, WIN_H - 50, f"Best : {int(hs)}", 0.9, 0.8, 0.0)
    draw_text(10, WIN_H - 72, f"Level: {lbl}", 0.5, 1.0, 0.6)
    draw_text(10, WIN_H - 94, "SPACE=Up  H=Hitbox  ESC=Menu", 0.6, 0.5, 0.8)


def draw_dead():
    draw_game_world()
    draw_rect(0, 0, WIN_W, WIN_H, 0.0, 0.0, 0.0, 0.6)
    draw_text_big(265, 300, "Game Over !!!", 1.0, 0.2, 0.2)
    draw_text(275, 265, f"Score : {int(score)}")
    draw_text(275, 242, f"Best  : {int(high_scores[current_level])}", 0.9, 0.8, 0.0)
    draw_text(235, 212, "R = Restart  |  ESC = Menu", 0.7, 0.7, 0.7)


# ═══════════════════════════════════════════════════════════════
#  MAIN LOOP
# ═══════════════════════════════════════════════════════════════
def display():
    glClear(GL_COLOR_BUFFER_BIT)
    glLoadIdentity()
    if state == "menu":
        draw_menu()
    elif state == "playing":
        draw_game_world()
    elif state == "dead":
        draw_dead()
    glutSwapBuffers()


def update(value):
    global playerY, velY, score, scroll_speed, state

    if state == "playing":
        velY += GRAVITY
        if space_held:
            velY += LIFT_ACC
        velY = max(-MAX_VEL, min(velY, MAX_VEL))
        playerY += velY

        update_obstacles()
        check_collision()

        for o in obstacles:
            if o["type"] == "line":
                o["x1"] -= scroll_speed
                o["x2"] -= scroll_speed
            elif o["type"] == "rotating_tri":
                o["cx"] -= scroll_speed
            else:
                o["x"] -= scroll_speed

        def off(o):
            if o["type"] == "line":
                return max(o["x1"], o["x2"]) < -20
            if o["type"] == "rotating_tri":
                return o["cx"] < -60
            return o["x"] + o["w"] < -20

        alive = [o for o in obstacles if not off(o)]
        score += (len(obstacles) - len(alive)) * 0.5
        obstacles[:] = alive

        if score > high_scores[current_level]:
            high_scores[current_level] = score

        spawner = {"easy": spawn_easy, "medium": spawn_medium, "hard": spawn_hard}[
            current_level
        ]
        while len(obstacles) < 18:
            spawner()

        base_speed = {"easy": 4.0, "medium": 4.5, "hard": 5.0}[current_level]
        scroll_speed = min(11.0, base_speed + score * 0.04)

    glutTimerFunc(16, update, 0)
    glutPostRedisplay()


def keyboard(key, x, y):
    global state, show_hitbox, space_held, current_level
    if state == "menu":
        if key == b"1":
            current_level = "easy"
            state = "playing"
            reset_game()
        elif key == b"2":
            current_level = "medium"
            state = "playing"
            reset_game()
        elif key == b"3":
            current_level = "hard"
            state = "playing"
            reset_game()
        elif key == b"\x1b":
            glutLeaveMainLoop()
    elif state == "playing":
        if key == b" ":
            space_held = True
        elif key in (b"h", b"H"):
            show_hitbox = not show_hitbox
        elif key == b"\x1b":
            state = "menu"
    elif state == "dead":
        if key in (b"r", b"R"):
            state = "playing"
            reset_game()
        elif key == b"\x1b":
            state = "menu"
    glutPostRedisplay()


def keyboard_up(key, x, y):
    global space_held
    if key == b" ":
        space_held = False


def init():
    glClearColor(0, 0, 0, 1)
    glViewport(0, 0, WIN_W, WIN_H)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0, WIN_W, 0, WIN_H, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    load_ship_texture("ship.png")  # ← ship.png same folder-এ রাখো


glutInit()
glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB)
glutInitWindowSize(WIN_W, WIN_H)
glutInitWindowPosition(100, 100)
glutCreateWindow(b"Geometry Dash - Ship Mode")
init()
glutDisplayFunc(display)
glutKeyboardFunc(keyboard)
glutKeyboardUpFunc(keyboard_up)
glutTimerFunc(16, update, 0)

print("=" * 55)
print("  1 = Easy   (GL Lines)")
print("  2 = Medium (GL Quads + Triangles mixed)")
print("  3 = Hard   (Lines + moving Quads + rotating Triangles)")
print("  H = hitboxes | ESC = menu")
print("=" * 55)

glutMainLoop()
