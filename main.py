import array
import json
import math
import random
import sys as _sys
from pathlib import Path

import pygame

if getattr(_sys, "frozen", False):
    __file__ = _sys.executable

pygame.init()
WIDTH, HEIGHT = 900, 560
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SantaSim")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 26)
big_font = pygame.font.Font(None, 96)
mid_font = pygame.font.Font(None, 48)

try:
    pygame.mixer.quit()
    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    sound_ok = True
except pygame.error:
    sound_ok = False

SAMPLE_RATE = 22050

def make_sound(f_start, f_end, duration, volume=0.4, wave="sine"):
    if not sound_ok:
        return None
    count = int(SAMPLE_RATE * duration)
    samples = array.array("h")
    phase = 0.0
    for i in range(count):
        t = i / count
        freq = f_start + (f_end - f_start) * t
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        if wave == "noise":
            v = random.uniform(-1.0, 1.0)
        elif wave == "square":
            v = 1.0 if math.sin(phase) >= 0 else -1.0
        else:
            v = math.sin(phase)
        env = (1.0 -t) ** 1.5
        samples.append(int(max(-1.0, min(1.0, v * env * volume)) * 32767))
    return pygame.mixer.Sound(buffer=samples.tobytes())

def play(sound):
    if sound is not None and not muted:
        sound.play()

snd_start = make_sound(420, 660, 0.16, 0.35)
snd_gift = make_sound(880, 1320, 0.14, 0.35)
snd_pass = make_sound(520, 700, 0.09, 0.25)
snd_crash = make_sound(180, 60, 0.40, 0.45, wave="noise")
snd_chimney = make_sound(560, 1120, 0.22, 0.4)
snd_tree = make_sound(660, 990, 0.18, 0.35)
snd_shield = make_sound(320, 760, 0.30, 0.4)
snd_magic = make_sound(520, 1320, 0.45, 0.4)
snd_throw = make_sound(300, 180, 0.15, 0.3)


GRAVITY = 1400.0
THRUST = 2800.0
MAX_RISE = 420.0
MAX_FALL = 520.0
TOP = 80.0
FLOOR = HEIGHT - 50.0

GROUND_Y = FLOOR + 26
TOWER_WIDTH = 70.0
GAP_HEIGHT = 170.0
TOWER_SPEED = 290.0
SPAWN_INTERVAL = 1.35

SPEED_PER_POINT = 18.0
MAX_SPEED = 520.0

GAP_SHRINK_PER_POINT = 4.0
MIN_GAP_HEIGHT = 130.0

CHIMNEY_W = 56.0
CHIMNEY_H = 70.0
CHIMNEY_SCORE = 3
MAGIC_MAX = 8
MAGIC_LEN = 5.0

COMBO_TIME = 3.5

COIN_PER_POINT = 5
GAP_PER_LEVEL = 7.0
MAX_GAP_LEVEL = 5
MAGIC_PER_LEVEL = 0.8
MAX_MAGIC_LEVEL = 5
START_PER_LEVEL = 2
MAX_START_LEVEL = 3
UPGRADE_COSTS = {
    "gap": (6, 12, 20, 30, 42),
    "magic": (8, 16, 26, 38, 52),
    "start": (10, 22, 40),
}

BOSS_X = 690.0
BOSS_FIRST = 15
BOSS_EVERY = 20
BOSS_HP = 5
BOSS_SCORE = 12

SHIP_W = 70.0
SHIP_H = 26.0

SAVE_FILE = Path(__file__).with_name("best_score.json")
UPGRADE_FILE = Path(__file__).with_name("upgrades.json")


def load_best_score():
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        return max(0, int(data.get("best", 0)))
    except (OSError, ValueError, TypeError, AttributeError):
        return 0

def save_best_score(value):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as file:
            json.dump({"best": int(value)}, file)
    except OSError:
        pass

def load_upgrades():
    try:
        with open(UPGRADE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        gap_lvl = max(0, min(MAX_GAP_LEVEL, int(data.get("gap", 0))))
        magic_lvl = max(0, min(MAX_MAGIC_LEVEL, int(data.get("magic", 0))))
        start_lvl = max(0, min(MAX_START_LEVEL, int(data.get("start", 0))))
        coin_count = max(0, int(data.get("coins", 0)))
        return coin_count, gap_lvl, magic_lvl, start_lvl
    except (OSError, ValueError, TypeError, AttributeError):
        return 0, 0, 0, 0

def save_upgrades(coin_count, gap_lvl, magic_lvl, start_lvl):
    try:
        with open(UPGRADE_FILE, "w", encoding="utf-8") as file:
            json.dump({"coins": int(coin_count), "gap": int(gap_lvl), "magic": int(magic_lvl), "start": int(start_lvl)}, file)
    except OSError:
        pass

def bump_combo(base):
    global combo, combo_timer, score
    combo += 1
    combo_timer = COMBO_TIME
    bonus = 0
    if combo % 5 == 0:
        bonus = combo // 5
        particles.burst(x, y, [(255, 215, 90), (255, 245, 200), (120, 255, 190)], count=18, speed=260.0)
        play(snd_gift)
    score += base + bonus
    return base + bonus

def make_icicles():
    weights = [random.uniform(0.7, 1.4) for _ in range(4)]
    total = sum(weights)
    widths = [int(TOWER_WIDTH * weight / total) for weight in weights]
    widths[-1] = int(TOWER_WIDTH) - sum(widths[:-1])

    longest = random.randrange(4)
    teeth = []
    offset = 0
    for i, tw in enumerate(widths):
        length = 40 if i == longest else random.randint(22, 37)
        teeth.append((offset, tw, length))
        offset += tw
    return tuple(teeth)

def draw_gift(surface, cx, cy):
    ticks = pygame.time.get_ticks() / 1000.0
    s = abs((ticks * 1.1 + cx * 0.03) % 2.0 -1.0)
    cy += (s - 0.5) * 10.0
    angle = (s - 0.5) * 16.0

    box = pygame.Surface((44, 44), pygame.SRCALPHA)
    pygame.draw.rect(box, (220, 50, 60), (9, 14, 26, 22), border_radius=4)
    pygame.draw.rect(box, (245, 80, 90), (6, 9, 32, 8), border_radius=3)
    pygame.draw.rect(box, (255, 215, 90), (19, 9, 6, 27))
    pygame.draw.rect(box, (255, 215, 90), (6, 19, 32, 6))
    pygame.draw.circle(box, (255, 230, 130), (15, 8), 5)
    pygame.draw.circle(box, (255, 230, 130), (29, 8), 5)
    pygame.draw.circle(box, (255, 215, 90), (22, 9), 3)

    rotated = pygame.transform.rotate(box, angle)
    rect = rotated.get_rect(center=(int(cx), int(cy)))
    surface.blit(rotated, rect)


class Particles:
    def __init__(self):
        self.items = []

    def burst(self, cx, cy, colors, count=16, speed=240.0, size=(2.5, 5.5)):
        for _ in range(count):
            vx = random.uniform(-speed, speed)
            vy = random.uniform(-speed, speed)
            life = random.uniform(0.35, 0.8)
            self.items.append([
                cx, cy, vx, vy,
                life, life,
                random.choice(colors),
                random.uniform(size[0], size[1]),
            ])

    def trail(self, cx, cy):
        self.items.append([
            cx + random.uniform(-4.0, 4.0),
            cy + random.uniform(-4.0, 4.0),
            random.uniform(-30.0, 30.0),
            random.uniform(-20.0, 40.0),
            0.45, 0.45,
            random.choice([(255, 215, 90), (255, 240, 180), (245, 80, 90)]),
            random.uniform(2.0, 4.0),
        ])

    def update(self, dt):
        kept = []
        for p in self.items:
            p[4] -= dt
            if p[4] <= 0:
                continue
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 520.0 * dt
            kept.append(p)
        self.items = kept

    def draw(self, surface):
        for p in self.items:
            fade = p[4] / p[5]
            radius = max(1, int(p[7] * fade))
            pygame.draw.circle(surface, p[6], (int(p[0]), int(p[1])), radius)

    def clear(self):
        self.items = []



x = 220.0
y = (TOP + FLOOR) / 2.0
vy = 0.0

snow = []
for _ in range(110):
    snow.append([
        random.uniform(0, WIDTH),
        random.uniform(0, FLOOR + 24),
        random.choice((1, 1, 2, 2, 3)),
        random.uniform(120.0, 310.0),
    ])

stars = []
for _ in range(70):
    stars.append([
        random.uniform(0, WIDTH),
        random.uniform(0, FLOOR),
        random.choice((1, 1, 2, 2)),
        random.uniform(0.0, 6.28),
        random.uniform(1.5, 3.5),
    ])
sky_time = 0.0

towers = []
gifts = []
chimneys = []
baubles = []
snowmen = []
snowballs = []
trees = []
best_score = load_best_score()
coins, up_gap, up_magic, up_start = load_upgrades()
magic_len = MAGIC_LEN + up_magic * MAGIC_PER_LEVEL
shield = False
invuln = 0.0
magic_charge = 0
magic_time = 0.0
magic_keep_shield = False
magic_charge = min(MAGIC_MAX, up_start * START_PER_LEVEL)
combo = 0
combo_timer = 0.0
drops = []
drop_cooldown = 0.0
particles = Particles()
started = False
paused = False
muted = False
spawn_timer = 0.7
alive = True
score = 0
coins_earned = 0
new_best = False
over_time = -1.0
fall_vy = 0.0
fall_tilt = 0.0
weather = "clear"
weather_timer = 10.0
wind = 0.0
wind_target = 0.0
banner_text = ""
banner_color = (255, 255, 255)
banner_timer = 0.0
boss = None
boss_flash = 0.0
next_boss = BOSS_FIRST


def draw_sleigh(surface, cx, cy, tilt):
    sprite = pygame.Surface((150, 150), pygame.SRCALPHA)
    ox, oy = 75, 75

    pygame.draw.polygon(sprite, (200, 30, 48), [
        (ox - 46, oy - 8), (ox + 30, oy - 8), (ox + 50, oy + 2), (ox + 36, oy + 14), (ox - 36, oy + 14), (ox - 54, oy + 4),
    ])

    pygame.draw.line(sprite, (245, 200, 95), (ox - 42, oy - 8), (ox + 30, oy - 8), 4)

    pygame.draw.circle(sprite, (250, 220, 185), (ox - 8, oy - 20), 11)

    pygame.draw.polygon(sprite, (215, 35, 52), [
        (ox - 20, oy - 26), (ox + 4, oy - 26), (ox - 24, oy - 44),
    ])
    pygame.draw.circle(sprite, (255, 255, 255), (ox - 24, oy - 44), 5)
    pygame.draw.line(sprite, (255, 255, 255), (ox - 20, oy - 25), (ox + 4, oy - 25), 5)

    rotated = pygame.transform.rotate(sprite, tilt)
    surface.blit(rotated, rotated.get_rect(center=(int(cx), int(cy))))

def draw_chimney(surface, cx, mouth_y):
    w = int(CHIMNEY_W)
    left = int(cx - w / 2)
    top = int(mouth_y)
    base = int(GROUND_Y) + 4
    pygame.draw.rect(surface, (150, 62, 54), (left, top, w, base - top))
    pygame.draw.rect(surface, (120, 46, 40), (left + w - 10, top, 10, base - top))
    pygame.draw.rect(surface, (196, 96, 82), (left + 5, top, 8, base - top))
    for yy in range(top + 14, base, 14):
        pygame.draw.line(surface, (116, 44, 38), (left, yy), (left + w, yy), 2)
    pygame.draw.rect(surface, (60, 26, 24), (left - 4, top - 8, w + 8, 12), border_radius=3)
    pygame.draw.rect(surface, (20, 10, 12), (left + 4, top - 5, w - 6, 6))
    pygame.draw.rect(surface, (245, 250, 255), (left - 5, top - 11, w + 10, 5), border_radius=2)

def draw_tree(surface, cx, cy):
    ticks = pygame.time.get_ticks() / 1000.0
    cy += math.sin(ticks * 2.2 + cx * 0.02) * 4.0
    cx = int(cx)
    cy = int(cy)
    pygame.draw.rect(surface, (130, 84, 50), (cx - 3, cy + 9, 6, 8))
    pygame.draw.polygon(surface, (36, 150, 84), [(cx, cy - 20), (cx - 14, cy + 1), (cx + 14, cy + 1)])
    pygame.draw.polygon(surface, (46, 180, 100), [(cx, cy - 9), (cx - 16, cy + 11), (cx + 16, cy + 11)])
    pygame.draw.circle(surface, (255, 215, 90), (cx, cy - 21), 3)
    pygame.draw.circle(surface, (245, 80, 90), (cx - 7, cy + 2), 2)
    pygame.draw.circle(surface, (190, 235, 255), (cx + 7, cy + 3), 2)

def draw_bauble(surface, anchor_x, ball_y, phase):
    swing = math.sin(pygame.time.get_ticks() / 1000.0 * 2.4 + phase) * 22.0
    bx = int(anchor_x + swing)
    by = int(ball_y)
    ax = int(anchor_x)
    ay = int(ball_y - 45)
    pygame.draw.line(surface, (220, 230, 245), (ax, ay), (bx, by), 2)
    pygame.draw.circle(surface, (200, 40, 56), (bx, by), 12)
    pygame.draw.circle(surface, (245, 90, 100), (bx - 4, by - 4), 5)
    pygame.draw.circle(surface, (255, 230, 160), (bx - 5, by - 5), 2)
    pygame.draw.rect(surface, (255, 215, 90), (bx - 4, by - 16, 8, 5), border_radius=2)

def draw_snowman(surface, cx, base_y, cooldown):
    cx = int(cx)
    by = int(base_y)
    pygame.draw.ellipse(surface, (190, 214, 236), (cx - 26, by - 6, 52, 12))
    pygame.draw.circle(surface, (245, 250, 255), (cx, by - 22), 20)
    pygame.draw.circle(surface, (214, 228, 244), (cx, by - 22), 20, 2)
    pygame.draw.circle(surface, (245, 250, 255), (cx, by - 52), 14)
    pygame.draw.circle(surface, (214, 228, 244), (cx, by - 52), 14, 2)
    pygame.draw.rect(surface, (32, 36, 54), (cx - 12, by - 74, 24, 12))
    pygame.draw.rect(surface, (32, 36, 54), (cx - 18, by - 64, 36, 5))
    pygame.draw.rect(surface, (220, 50, 60), (cx - 12, by - 67, 24, 4))
    pygame.draw.circle(surface, (25, 28, 40), (cx - 5, by - 55), 2)
    pygame.draw.circle(surface, (25, 28, 40), (cx + 5, by - 55), 2)
    pygame.draw.polygon(surface, (255, 150, 50), [(cx, by - 52), (cx + 14, by - 48), (cx, by - 46)])
    for i in range(3):
        pygame.draw.circle(surface, (25, 28, 40), (cx, by - 34 + i * 8), 2)
    pygame.draw.line(surface, (120, 82, 50), (cx - 18, by - 28), (cx - 34, by - 40), 3)
    if cooldown < 0.35:
        pygame.draw.line(surface, (120, 82, 50), (cx + 18, by - 30), (cx + 30, by - 56), 3)
        pygame.draw.circle(surface, (250, 252, 255), (cx + 32, by - 60), 7)
        pygame.draw.circle(surface, (190, 220, 245), (cx + 32, by - 60), 7, 2)
    else:
        pygame.draw.line(surface, (120, 82, 50), (cx + 18, by - 28), (cx + 34, by - 40), 3)

def draw_boss(surface, cx, cy, hp, max_hp, cooldown, flash):
    cx = int(cx)
    cy = int(cy)
    if flash > 0.0:
        glow = pygame.Surface((180, 220), pygame.SRCALPHA)
        pygame.draw.circle(glow, (255, 255, 255, 150), (90, 110), 70)
        surface.blit(glow, (cx - 90, cy - 110))
    for r, oy in ((44, 46), (33, 2), (24, -36)):
        pygame.draw.circle(surface, (245, 250, 255), (cx, cy + oy), r)
        pygame.draw.circle(surface, (170, 200, 230), (cx, cy + oy), r, 3)
    pygame.draw.line(surface, (110, 72, 44), (cx - 30, cy + 4), (cx - 66, cy - 24), 5)
    pygame.draw.line(surface, (110, 72, 44), (cx - 66, cy - 24), (cx - 76, cy - 42), 4)
    pygame.draw.line(surface, (110, 72, 44), (cx - 66, cy - 24), (cx - 80, cy - 18), 4)
    pygame.draw.line(surface, (110, 72, 44), (cx + 30, cy + 4), (cx + 66, cy - 24), 5)
    pygame.draw.line(surface, (110, 72, 44), (cx + 66, cy - 24), (cx + 76, cy - 42), 4)
    pygame.draw.line(surface, (110, 72, 44), (cx + 66, cy - 24), (cx + 80, cy - 18), 4)
    pygame.draw.rect(surface, (28, 32, 50), (cx - 30, cy - 64, 60, 9), border_radius=3)
    pygame.draw.rect(surface, (28, 32, 50), (cx - 20, cy - 86, 40, 24), border_radius=4)
    pygame.draw.rect(surface, (220, 50, 60), (cx - 20, cy - 70, 40, 6))
    pygame.draw.circle(surface, (20, 24, 38), (cx - 9, cy - 42), 4)
    pygame.draw.circle(surface, (20, 24, 38), (cx + 9, cy - 42), 4)
    pygame.draw.line(surface, (20, 24, 38), (cx - 16, cy - 50), (cx - 5, cy - 46), 3)
    pygame.draw.line(surface, (20, 24, 38), (cx + 16, cy - 50), (cx + 5, cy - 46), 3)
    pygame.draw.polygon(surface, (255, 150, 50), [(cx, cy - 38), (cx + 24, cy - 32), (cx, cy - 28)])
    for i in range(5):
        pygame.draw.circle(surface, (20, 24, 38), (cx - 10 + i * 5, cy - 22 + abs(i - 2) * 2), 2)
    for oy in (-8, 5, 18):
        pygame.draw.circle(surface, (20, 24, 28), (cx, cy + oy), 4)
    if cooldown < 0.45:
        pygame.draw.circle(surface, (250, 252, 255), (cx - 58, cy - 44), 12)
        pygame.draw.circle(surface, (180, 212, 240), (cx - 58, cy - 44), 12, 2)
    bar_w = 130
    bx = cx - bar_w // 2
    by = cy - 118
    pygame.draw.rect(surface, (16, 26, 52), (bx, by, bar_w, 14), border_radius=7)
    fill = int((bar_w - 4) * max(0.0, hp) / max_hp)
    if fill > 0:
        pygame.draw.rect(surface, (245, 80, 90), (bx + 2, by + 2, fill, 10), border_radius=5)
    pygame.draw.rect(surface, (255, 215, 90), (bx, by, bar_w, 14), 2, border_radius=7)
    label = font.render("BOSS", True, (255, 190, 190))
    surface.blit(label, label.get_rect(midbottom=(cx, by - 2)))



running = True
while running:
    dt = min(clock.tick(60) / 1000.0, 0.05)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False
        restart = False
        to_title = False
        if not alive:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                restart = True
            if event.type == pygame.KEYDOWN and event.key == pygame.K_t:
                to_title = True
            if over_time >= 0.8 and event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                restart = True
            if over_time >= 0.8 and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                restart = True
        if restart or to_title:
            y = (TOP + FLOOR) / 2.0
            vy = 0.0
            towers.clear()
            spawn_timer = 0.7
            score = 0
            gifts = []
            chimneys = []
            baubles = []
            snowmen = []
            snowballs = []
            trees = []
            shield = False
            invuln = 0.0
            magic_charge = min(MAGIC_MAX, up_start * START_PER_LEVEL)
            magic_time = 0.0
            magic_keep_shield = False
            combo = 0
            combo_timer = 0.0
            coins_earned = 0
            drops = []
            drop_cooldown = 0.0
            particles.clear()
            alive = True
            new_best = False
            paused = False
            over_time = -1.0
            fall_vy = 0.0
            fall_tilt = 0.0
            weather = "clear"
            weather_timer = 10.0
            wind = 0.0
            wind_target = 0.0
            banner_timer = 0.0
            boss = None
            boss_flash = 0.0
            next_boss = BOSS_FIRST
            started = not to_title

        if not started and event.type == pygame.KEYDOWN and event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
            bought = False
            if event.key == pygame.K_1 and up_gap < MAX_GAP_LEVEL and coins >= UPGRADE_COSTS["gap"][up_gap]:
                coins -= UPGRADE_COSTS["gap"][up_gap]
                up_gap += 1
                bought = True
            elif event.key == pygame.K_2 and up_magic < MAX_MAGIC_LEVEL and coins >= UPGRADE_COSTS["magic"][up_magic]:
                coins -= UPGRADE_COSTS["magic"][up_magic]
                up_magic += 1
                magic_len = MAGIC_LEN + up_magic * MAGIC_PER_LEVEL
                bought = True
            elif event.key == pygame.K_3 and up_start < MAX_START_LEVEL and coins >= UPGRADE_COSTS["start"][up_start]:
                coins -= UPGRADE_COSTS["start"][up_start]
                up_start += 1
                magic_charge = min(MAGIC_MAX, up_start * START_PER_LEVEL)
                bought = True
            if bought:
                save_upgrades(coins, up_gap, up_magic, up_start)
                play(snd_gift)

        if not started and event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
            started = True
            play(snd_start)
        if not started and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            started = True
            play(snd_start)
        if started and alive and event.type == pygame.KEYDOWN and event.key == pygame.K_p:
            paused = not paused
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            muted = not muted
        if started and alive and not paused and event.type == pygame.KEYDOWN and event.key in (pygame.K_DOWN, pygame.K_s):
            if drop_cooldown <= 0.0:
                drops.append([x, y + 10.0, 40.0])
                drop_cooldown = 0.35
            else:
                continue
        if started and alive and not paused and magic_time <= 0.0 and magic_charge >= MAGIC_MAX and event.type == pygame.KEYDOWN and event.key in (pygame.K_f, pygame.K_e):
            magic_charge = 0
            magic_time = magic_len
            magic_keep_shield = shield
            shield = False
            invuln = max(invuln, magic_len)
            play(snd_magic)
            particles.burst(x, y, [(255, 215, 90), (255, 245, 200), (120, 255, 190)], count=30, speed=300.0)

    if alive and started and not paused:
        sky_time += dt
        if score >= 3:
            weather_timer -= dt
            if weather_timer <= 0.0:
                if weather == "clear":
                    weather = "storm" if random.random() < 0.5 else "aurora"
                else:
                    weather = "clear"
                if weather == "storm":
                    weather_timer = 9.0
                    banner_text = "SNOWSTORM! Hold on tight"
                    banner_color = (190, 225, 225)
                elif weather == "aurora":
                    weather_timer = 8.0
                    banner_text = "AURORA! Gifts give +1 extra"
                    banner_color = (120, 255, 190)
                else:
                    weather_timer = 12.0
                    banner_text = "Clear skies"
                    banner_color = (255, 215, 90)
                banner_timer = 2.5
        if weather == "storm":
            wind_target = math.sin(sky_time * 2.1) * 300.0 + math.sin(sky_time * 3.7) * 130.0
        else:
            wind_target = 0.0
        wind += (wind_target - wind) * min(1.0, dt * 1.8)
        banner_timer = max(0.0, banner_timer - dt)

        if combo_timer > 0.0:
            combo_timer = max(0.0, combo_timer - dt)
            if combo_timer == 0.0:
                combo = 0

        if boss is None and score >= next_boss:
            boss = [WIDTH + 70.0, 300.0, BOSS_HP, BOSS_HP, 2.6, random.uniform(0.0, 6.28), False]
            banner_text = "BOSS SNOWMAN! Throw gifts at him!"
            banner_color = (255, 150, 150)
            banner_timer = 2.4
            play(snd_magic)
        if boss is not None:
            boss_flash = max(0.0, boss_flash - dt)
            if boss[6]:
                boss[0] += 60.0 * dt
                boss[1] -= 260.0 * dt
                if boss[1] < -130.0:
                    boss = None
                    spawn_timer = 1.0
            else:
                if boss[0] > BOSS_X:
                    boss[0] = max(BOSS_X, boss[0] - 300.0 * dt)
                else:
                    boss[1] = 300.0 + math.sin(sky_time * 1.6 + boss[5]) * 70.0
                    boss[4] -= dt
                    if boss[4] <= 0.0:
                        boss[4] = 1.6
                        sx = boss[0] - 44.0
                        sy = boss[1] - 18.0
                        dx = x - sx
                        dy = y - sy
                        dist = math.hypot(dx, dy)
                        if dist > 1.0:
                            travel = dist / 300.0
                            snowballs.append([sx, sy, dx / travel, (dy - 0.5 * 300.0 * travel * travel) / travel])
                            play(snd_throw)


        keys = pygame.key.get_pressed()
        mouse = pygame.mouse.get_pressed()[0]
        holding = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP] or mouse

        particles.trail(x - 34.0, y + 6.0 + random.uniform(-2.0, 2.0))
        if holding:
            particles.trail(x - 36.0, y + 2.0 + random.uniform(-2.0, 2.0))
        if magic_time > 0.0:
            particles.trail(x - 30.0, y + random.uniform(-8.0, 8.0))
            particles.trail(x - 18.0, y + random.uniform(-10.0, 10.0))

        if holding:
            vy -= THRUST * dt
        else:
            vy += GRAVITY * dt
        vy += wind * dt


        vy = max(-MAX_RISE, min(MAX_FALL, vy))
        y += vy * dt

        if y < TOP:
            y = TOP
            vy = 0.0
        if y > FLOOR:
            y = FLOOR
            vy = 0.0

        speed = min(MAX_SPEED, TOWER_SPEED + (0.5 * score) * SPEED_PER_POINT)
        if boss is None:
            spawn_timer -= dt
        if boss is None and spawn_timer <= 0:
            gap = max(MIN_GAP_HEIGHT, GAP_HEIGHT - score * GAP_SHRINK_PER_POINT + up_gap * GAP_PER_LEVEL)
            gap_y = random.uniform(
                TOP + gap/ 2 + 20,
                FLOOR - gap / 2 - 20,
            )
            top_teeth = make_icicles()
            bottom_teeth = make_icicles()
            drift = 0.0
            drift_speed = 0.0
            if score >= 12 and random.random() < 0.45:
                drift = random.uniform(22.0, 42.0)
                drift_speed = random.uniform(1.0, 1.6)
            towers.append([WIDTH + 60.0, gap_y, top_teeth, bottom_teeth, False, gap, gap_y, drift, drift_speed, random.uniform(0.0, 6.28)])
            has_gift = random.random() < 0.75
            if has_gift:
                gift_y = gap_y + random.uniform(-gap * 0.3, gap * 0.3)
                gifts.append([WIDTH + 60.0 + TOWER_WIDTH / 2, gift_y])
            if score >= 2 and random.random() < 0.45:
                chimneys.append([WIDTH + 60.0 + TOWER_WIDTH / 2 + 195, GROUND_Y - CHIMNEY_H, False])
            if score >= 8 and random.random() < 0.35:
                snowmen.append([WIDTH + 60.0 + TOWER_WIDTH / 2 + 280, random.uniform(1.0, 2.2), True])
            has_bauble = drift == 0.0 and score >= 6 and random.random() < 0.3
            if has_bauble:
                baubles.append([WIDTH + 60.0 + TOWER_WIDTH / 2, gap_y - gap / 2 + 45, random.uniform(0.0, 6.28)])
            if drift == 0.0 and not has_gift and not has_bauble and score >= 4 and random.random() < 0.65:
                trees.append([WIDTH + 60.0 + TOWER_WIDTH / 2, gap_y])
            spawn_timer = SPAWN_INTERVAL * TOWER_SPEED / speed

        for tower in towers:
            tower[0] -= speed * dt
            if tower[7] > 0.0:
                lo = TOP + tower[5] / 2 + 20
                hi = FLOOR - tower[5] / 2 - 20
                wave = math.sin(pygame.time.get_ticks() / 1000.0 * tower[8] + tower[9])
                tower[1] = max(lo, min(hi, tower[6] + wave * tower[7]))
        towers = [tower for tower in towers if tower[0] + TOWER_WIDTH > -20]

        hit_w = SHIP_W * 0.8
        hit_h = SHIP_H * 0.7

        ship_rect = pygame.Rect(int(x - SHIP_W / 2), int(y - SHIP_H / 2), int(hit_w), int(hit_h))

        for tower in towers:
            tx = tower[0]
            gap_top = tower[1] - tower[5] / 2
            gap_bottom = tower[1] + tower[5] / 2
            overlaps_x = ship_rect.right > tx and ship_rect.left < tx + TOWER_WIDTH
            above_gap = ship_rect.top < gap_top
            below_gap = ship_rect.bottom > gap_bottom
            if overlaps_x and (above_gap or below_gap):
                if shield or invuln > 0.0:
                    if shield:
                        shield = False
                        invuln = 1.5
                        particles.burst(x, y, [(120, 230, 140), (190, 235, 255), (255, 255, 255)], count=26, speed=280.0)
                        play(snd_shield)
                    continue
                alive = False
                play(snd_crash)
                particles.burst(x, y, [(255, 255, 255), (190, 235, 255), (96, 166, 218)], count= 30, speed=300.0)
                particles.burst(x, y, [(220, 50, 60), (245, 80, 90), (255, 215, 90), (255, 230, 130)], count=26, speed=360.0, size=(5.0, 11.0))
                if score > best_score:
                    best_score = score
                    new_best = True
                    save_best_score(best_score)
                break


        if alive:
            for b in baubles:
                bx = b[0] + math.sin(pygame.time.get_ticks() / 1000.0 * 2.4 + b[2]) * 22.0
                b_rect = pygame.Rect(int(bx - 10), int(b[1] - 10), 20, 20)
                if b_rect.colliderect(ship_rect):
                    if shield or invuln > 0.0:
                        if shield:
                            shield = False
                            invuln = 1.5
                            particles.burst(x, y, [(120, 230, 140), (190, 235, 255), (255, 255, 255)], count=26, speed=280.0)
                    else:
                        alive = False
                        play(snd_crash)
                        particles.burst(bx, b[1], [(255, 240, 200), (245, 200, 120), (220, 50, 60)], count=24, speed=280.0)
                        particles.burst(x, y, [(220, 50, 60), (245, 80, 90), (255, 215, 90), (255, 230, 130)], count=26, speed=360.0, size=(5.0, 11.0))
                        if score > best_score:
                            best_score = score
                            new_best = True
                            save_best_score(best_score)
                    break

        for gift in gifts:
            gift[0] -= speed * dt
            if magic_time > 0.0:
                gift[0] += (x - gift[0]) * min(1.0, dt * 2.5)
                gift[1] += (y - gift[1]) * min(1.0, dt * 3.0)

        kept = []
        for gift in gifts:
            gx, gy = gift[0], gift[1]
            gift_rect = pygame.Rect(int(gx - 14), int(gy - 14), 28, 28)
            if alive and gift_rect.colliderect(ship_rect):
                bump_combo((2 if weather == "aurora" else 1) + (1 if magic_time > 0.0 else 0))
                if magic_time <= 0.0:
                    magic_charge = min(MAGIC_MAX, magic_charge + 1)
                play(snd_gift)
                particles.burst(gx, gy, [(255, 215, 90), (245, 80, 90), (255, 255, 255)], count=14, speed=200.0)
            elif gx > -40:
                kept.append(gift)
        gifts = kept

        drop_cooldown = max(0.0, drop_cooldown - dt)

        for c in chimneys:
            c[0] -= speed * dt
        chimneys = [c for c in chimneys if c[0] > -60]

        kept_drops = []
        for d in drops:
            if boss is not None and not boss[6]:
                d[0] += (boss[0] - 40.0 - d[0]) * min(1.0, dt * 5.0)
                d[1] += (boss[1] - 20.0 - d[1]) * min(1.0, dt * 5.0)
                d[2] = 0.0
            else:
                d[0] -= speed * dt
                d[1] += d[2] * dt
                d[2] += 900.0 * dt
            hit = False
            if boss is not None and not boss[6] and abs(d[0] - boss[0]) < 62 and abs(d[1] - boss[1]) < 92:
                boss[2] -= 1
                boss_flash = 0.25
                hit = True
                particles.burst(d[0], d[1], [(245, 250, 255), (255, 215, 90), (255, 255, 255)], count=18, speed=220.0)
                play(snd_chimney)
                if boss[2] <= 0:
                    boss[6] = True
                    next_boss = score + BOSS_EVERY
                    bump_combo(BOSS_SCORE)
                    particles.burst(boss[0], boss[1], [(245, 250, 255), (255, 215, 90), (245, 80, 90), (255, 255, 255)], count=50, speed=360, size=(4.0, 9.0))
                    play(snd_magic)

            for s in snowmen:
                if s[2] and abs(d[0] - s[0]) < 28 and d[1] > GROUND_Y - 78:
                    s[2] = False
                    bump_combo(2)
                    particles.burst(s[0], GROUND_Y - 40.0, [(245, 250, 255), (255, 215, 90), (255, 255, 255)], count=22, speed=240.0)
                    play(snd_chimney)
                    hit = True
                    break
            if not hit:
                for c in chimneys:
                    if not c[2] and abs(d[0] - c[0]) < CHIMNEY_W * 0.35 and c[1] - 10 <= d[1] <= c[1] + 24:
                        c[2] = True
                        bump_combo(CHIMNEY_SCORE)
                        particles.burst(c[0], c[1], [(255, 215, 90), (245, 80, 90), (255, 255, 255)], count=22, speed=240.0)
                        play(snd_chimney)
                        hit = True
                        break
                if not hit and d[1] < GROUND_Y:
                    kept_drops.append(d)
            drops = kept_drops

        invuln = max(0.0, invuln - dt)
        if magic_time > 0.0:
            magic_time = max(0.0, magic_time - dt)
            invuln = max(invuln, magic_time)
            if magic_time == 0.0 and magic_keep_shield:
                shield = True
                magic_keep_shield = False

        for tree in trees:
            tree[0] -= speed * dt

        kept_trees = []
        for tree in trees:
            tx2, ty2 = tree[0], tree[1]
            tree_rect = pygame.Rect(int(tx2 - 12), int(ty2 - 12), 24, 24)
            if alive and tree_rect.colliderect(ship_rect) and not shield and invuln <= 0.0:
                shield = True
                particles.burst(tx2, ty2, [(120, 230, 140), (255, 215, 90), (255, 255, 255)], count=18, speed=220.0)
                play(snd_tree)
            elif tx2 > -40:
                kept_trees.append(tree)
        trees = kept_trees

        for b in baubles:
            b[0] -= speed * dt
        baubles = [b for b in baubles if b[0] > -40]

        for s in snowmen:
            if not s[2]:
                continue
            s[0] -= speed * dt
            s[1] -= dt
            if s[1] <= 0.0:
                s[1] = random.uniform(2.2, 3.4)
                if 0.0 < s[0] < WIDTH - 60 and x < s[0]:
                    sx = s[0] + 32.0
                    sy = GROUND_Y - 60.0
                    vx = -(200.0 + speed * 0.3)
                    t_hit = (x - sx) / vx
                    if t_hit > 0.15:
                        bvy = (y - sy - 0.5 * 300.0 * t_hit * t_hit) / t_hit
                        snowballs.append([sx, sy, vx, max(-360.0, min(240.0, bvy))])
                        play(snd_throw)
        snowmen = [s for s in snowmen if s[2] and s[0] > -60]

        kept_balls = []
        for ball in snowballs:
            ball[0] += ball[2] * dt
            ball[1] += ball[3] * dt
            ball[3] += 300.0 * dt
            if ball[1] > GROUND_Y + 2:
                particles.burst(ball[0], GROUND_Y + 2.0, [(245, 250, 255), (200, 225, 245)], count=8, speed=140.0)
                continue
            if ball[0] < -30:
                continue
            b_rect = pygame.Rect(int(ball[0] - 10), int(ball[1] - 10), 20, 20)
            if alive and b_rect.colliderect(ship_rect):
                if shield or invuln > 0.0:
                    if shield:
                        shield = False
                        invuln = 1.5
                        particles.burst(ball[0], ball[1], [(120, 230, 140), (190, 235, 255), (255, 255, 255)], count=26, speed=280.0)
                        play(snd_shield)
                    else:
                        particles.burst(ball[0], ball[1], [(245, 250, 255), (200, 225, 245)], count=12, speed=180.0)
                    continue
                alive = False
                play(snd_crash)
                particles.burst(ball[0], ball[1], [(245, 250, 255), (200, 225, 245), (190, 235, 255)], count=20, speed=260.0)
                particles.burst(x, y, [(220, 50, 60), (245, 80, 90), (255, 215, 90), (255, 230, 130)], count=26, speed=360.0, size=(5.0, 11.0))
                if score > best_score:
                    best_score = score
                    new_best = True
                    save_best_score(best_score)
                continue
            kept_balls.append(ball)
        snowballs = kept_balls


        ship_left = x - SHIP_W / 2
        for tower in towers:
            if not tower[4] and tower[0] + TOWER_WIDTH < ship_left:
                tower[4] = True
                gap_top = tower[1] - tower[5] / 2
                gap_bottom = tower[1] + tower[5] / 2
                edge = min(ship_rect.top - gap_top, gap_bottom - ship_rect.bottom)
                if 0.0 <= edge < 10.0:
                    bump_combo(2)
                    particles.burst(x + 20.0, y, [(120, 255, 190), (255, 255, 255)], count=14, speed=220.0)
                else:
                    bump_combo(1)
                play(snd_pass)
    if started and not alive:
        if over_time < 0.0:
            over_time = 0.0
            fall_vy = min(vy, -220.0)
            fall_tilt = 0.0
            coins_earned = score // COIN_PER_POINT
            if coins_earned > 0:
                coins += coins_earned
                save_upgrades(coins, up_gap, up_magic, up_start)
        over_time += dt
        fall_vy += 1700.0 * dt
        y += fall_vy * dt
        fall_tilt = min(78, fall_tilt + 150.0 * dt)
        if y >= FLOOR:
            y = FLOOR
            if fall_vy > 280.0:
                fall_vy = -fall_vy * 0.35
                particles.burst(x, FLOOR + 10.0, [(235, 244, 255), (190, 225, 255), (255, 255, 255)], count=14, speed=220.0)
            else:
                fall_vy = 0.0


    particles.update(dt)

    snow_mul = 1.9 if (started and weather == "storm") else 1.0
    for flake in snow:
        flake[0] -= flake[3] * dt
        flake[1] += (10.0 + flake[3] * 0.08) * dt * snow_mul
        if flake[0] < -4:
            flake[0] = WIDTH + 4
            flake[1] = random.uniform(0, FLOOR + 24)
        if flake[1] > FLOOR + 24:
            flake[1] = random.uniform(0, 20)


    dark = (1.0 - math.cos(sky_time / 40.0 * math.tau)) / 2.0
    sky = (int(30 + (6 - 30) * dark), int(70 + (12 - 70) * dark), int(132 + (32 - 132) * dark))

    if weather == "storm":
        sky = (max(0, sky[0] - 8), max(0, sky[1] - 12), max(0, sky[2] - 18))
    elif weather == "aurora":
        sky = (max(0, sky[0] - 12), min(255, sky[1] + 22), min(255, sky[2] + 8))
    screen.fill(sky)

    if dark > 0.05:
        ticks = pygame.time.get_ticks() / 1000.0
        for star in stars:
            tw = 0.55 + 0.45 * math.sin(ticks * star[4] + star[3])
            glow = dark * tw
            c = int(60 + 195 * glow)
            pygame.draw.circle(screen, (c, min(255, c+ 10), 255), (int(star[0]), int(star[1])), star[2])

    if started and weather == "aurora":
        now = pygame.time.get_ticks() / 1000.0
        glow = pygame.Surface((WIDTH, 240), pygame.SRCALPHA)
        ribbon_colors = [(80, 255, 180), (110, 160, 255), (255, 130, 220)]
        for j, col in enumerate(ribbon_colors):
            pts = []
            for px in range(-20, WIDTH + 40, 20):
                py = 70 + j * 34 + math.sin(px * 0.012 + now * (0.7 + j * 0.25) + j * 1.7) * 26.0
                pts.append((px, int(py)))
            pygame.draw.lines(glow, col + (120,), False, pts, 12)
            pygame.draw.lines(glow, col + (180,), False, pts, 4)
        screen.blit(glow, (0, 0))

    for flake in snow:
        if snow_mul > 1.0:
            pygame.draw.line(screen, (235, 244, 255), (int(flake[0]), int(flake[1])), (int(flake[0] + 14), int(flake[1] - 7)), flake[2])
        else:
            pygame.draw.circle(screen, (235, 244, 255), (int(flake[0]), int(flake[1])), flake[2])

    for tower in towers:
        tx = int(tower[0])
        gap_top = int(tower[1] - tower[5] / 2)
        gap_bottom = int(tower[1] + tower[5] / 2)
        w = int(TOWER_WIDTH)
        top_teeth = tower[2]
        bottom_teeth = tower[3]

        block_bottom = gap_top - 40
        block_top = gap_bottom + 40

        pygame.draw.rect(screen, (96, 166, 218), (tx, 0, w, block_bottom))
        pygame.draw.rect(screen, (96, 166, 218), (tx, block_top, w, GROUND_Y - block_top))

        pygame.draw.rect(screen, (140, 205, 240), (tx + 7, 0, 9, block_bottom))
        pygame.draw.rect(screen, (140, 205, 240), (tx + 7, block_top, 9, GROUND_Y - block_top))
        pygame.draw.rect(screen, (64, 132, 190), (tx + w - 8, 0, 8, block_bottom))
        pygame.draw.rect(screen, (64, 132, 190), (tx + w - 8, block_top, 8, GROUND_Y - block_top))

        if tower[7] > 0.0:
            pygame.draw.rect(screen, (255, 215, 90), (tx + w // 2 - 4, gap_top - 3, 8, 4))
            pygame.draw.rect(screen, (255, 215, 90), (tx + w // 2 - 4, gap_bottom - 1, 8, 4))

        for off, tw, length in top_teeth:
            tip_x = tx + off + tw // 2
            tip_y = block_bottom + length
            pygame.draw.polygon(screen, (190, 235, 255), [
                (tx + off, block_bottom),
                (tx + off + tw, block_bottom),
                (tip_x, tip_y),
            ])
            pygame.draw.line(screen, (240, 250, 255), (tx + off + 3, block_bottom + 3), (tip_x, tip_y - 3), 2)

        for off, tw, length in bottom_teeth:
            tip_x = tx + off + tw // 2
            tip_y = block_top - length
            pygame.draw.polygon(screen, (190, 235, 255), [
                (tx + off, block_top),
                (tx + off + tw, block_top),
                (tip_x, tip_y),
            ])
            pygame.draw.line(screen, (240, 250, 255), (tx + off + 3, block_top - 3), (tip_x, tip_y + 3), 2)

    for b in baubles:
        draw_bauble(screen, b[0], b[1], b[2])

    for gift in gifts:
        draw_gift(screen, gift[0], gift[1])

    for tree in trees:
        draw_tree(screen, tree[0], tree[1])

    pygame.draw.rect(screen, (225, 240, 255), (0, FLOOR + 26, WIDTH, HEIGHT - FLOOR - 26))

    for s in snowmen:
        if s[2]:
            draw_snowman(screen, s[0], GROUND_Y + 4, s[1])

    for c in chimneys:
        draw_chimney(screen, c[0], c[1])

    for d in drops:
        box = pygame.Rect(0, 0, 24, 24)
        box.center = (int(d[0]), int(d[1]))
        pygame.draw.rect(screen, (220, 50, 60), box, border_radius=4)
        pygame.draw.rect(screen, (255, 215, 90), (box.centerx - 3, box.top, 6, 24))

    for ball in snowballs:
        bx = int(ball[0])
        by = int(ball[1])
        pygame.draw.circle(screen, (190, 220, 245), (bx, by), 10)
        pygame.draw.circle(screen, (250, 252, 255), (bx - 2, by - 2), 7)

    if boss is not None:
        draw_boss(screen, boss[0], boss[1], boss[2], boss[3], boss[4], boss_flash)

    if alive:
        if started:
            tilt = max(-26.0, min(26.0, -vy * 0.05))
            draw_sleigh(screen, x, y, tilt)
        else:
            sway = math.sin(pygame.time.get_ticks() / 1000.0 * 1.8)
            draw_sleigh(screen, x, y + sway * 6.0, sway * 8.0)
        if started and (shield or invuln > 0.0):
            ring_color = (120, 230, 140) if shield else (255, 215, 90)
            pygame.draw.circle(screen, ring_color, (int(x), int(y)), 46, 3)
            pygame.draw.circle(screen, (255, 255, 255), (int(x), int(y)), 50, 1)
        if started and magic_time > 0.0:
            pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 80.0)
            glow = pygame.Surface((160, 160), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 215, 90, int(90 + 100 * pulse)), (80, 80), int(54 + 6 * pulse), 4)
            screen.blit(glow, (int(x) - 80, int(y) - 80))
    elif started:
        draw_sleigh(screen, x, y, fall_tilt)

    particles.draw(screen)

    if started:
        title = font.render("SantaSim - hold to lift, release to fall", True, (230, 240, 255))
        screen.blit(title, (24, 18))
        hint = font.render("SPACE / W / UP / Click = lift   S / DOWN = Drop gift  ESC = quit", True, (160, 195, 235))
        screen.blit(hint, (24, 44))
        hint2 = font.render("E / F = Magic   P = pause   M = mute", True, (160, 195, 235))
        screen.blit(hint2, (24, 66))
        score_text = font.render(f"Score: {score}", True, (250, 220, 140))
        screen.blit(score_text, score_text.get_rect(topright=(WIDTH - 24, 18)))
        best_text = font.render(f"Best: {best_score}", True, (190, 225, 255))
        screen.blit(best_text, best_text.get_rect(topright=(WIDTH - 24, 44)))

        if combo >= 2:
            heat = min(1.0, combo / 20.0)
            combo_col = (255, int(215 - 120 * heat), int(90 - 60 * heat))
            combo_txt = font.render(f"Combo x{combo}", True, combo_col)
            screen.blit(combo_txt, (24, 92))
            bar_w2 = 120
            fill_w2 = int(bar_w2 * (combo_timer / COMBO_TIME))
            pygame.draw.rect(screen, (16, 26, 52), (24, 118, bar_w2, 8), border_radius=4)
            if fill_w2 > 0:
                pygame.draw.rect(screen, combo_col, (24, 118, fill_w2, 8), border_radius=4)

        if banner_timer > 0.0 and started and alive:
            fade = min(1.0, banner_timer / 0.4)
            txt = mid_font.render(banner_text, True, banner_color)
            rect = txt.get_rect(center=(WIDTH // 2, 118))
            box = rect.inflate(44, 18)
            box_bg = pygame.Surface(box.size, pygame.SRCALPHA)
            box_bg.fill((10, 18, 40, int(170 * fade)))
            screen.blit(box_bg, box.topleft)
            pygame.draw.rect(screen, banner_color, box, 2, border_radius=10)
            txt.set_alpha(int(255 * fade))
            screen.blit(txt, rect)
        if started:
            bar_w = 190
            bar_h = 14
            bar_x = WIDTH - 24 - bar_w
            bar_y = 70
            pygame.draw.rect(screen, (16, 26, 52), (bar_x, bar_y, bar_w, bar_h), border_radius=7)
            if magic_time > 0.0:
                fill = magic_time / magic_len
                pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 70.0)
                bar_col = (255, int(190 + 60 * pulse), int(90 + 80 * pulse))
            else:
                fill = magic_charge / MAGIC_MAX
                bar_col = (255, 215, 90) if magic_charge >= MAGIC_MAX else (120, 255, 190)
            fill_w = int((bar_w - 4) * fill)
            if fill_w > 0:
                pygame.draw.rect(screen, bar_col, (bar_x + 2, bar_y + 2, fill_w, bar_h - 4), border_radius=5)
            pygame.draw.rect(screen, (190, 225, 255), (bar_x, bar_y, bar_w, bar_h), 2, border_radius=7)
            if magic_time > 0.0:
                label = mid_font.render("MAGIC!", True, (255, 235, 150))
                screen.blit(label, label.get_rect(midright=(bar_x - 12, bar_y + 7)))
            elif magic_charge >= MAGIC_MAX:
                if (pygame.time.get_ticks() // 400) % 2 == 0:
                    label = font.render("Press F / E for Magic", True, (255, 235, 150))
                    screen.blit(label, label.get_rect(midright=(bar_x - 12, bar_y + 7)))
            else:
                label = font.render(f"Magic: {magic_charge}/{MAGIC_MAX}", True, (160, 195, 235))
                screen.blit(label, label.get_rect(midright=(bar_x - 12, bar_y + 7)))

    if not started:
        name = big_font.render("SantaSim", True, (255, 255, 255))
        screen.blit(name, name.get_rect(center=(WIDTH // 2, 92)))
        tagline = font.render("Fly the sleigh through the ice", True, (230, 240, 255))
        screen.blit(tagline, tagline.get_rect(center=(WIDTH // 2, 142)))
        coin_line = font.render(f"Coins: {coins}  (earn 1 coin per {COIN_PER_POINT} points)", True, (255, 215, 90))
        screen.blit(coin_line, coin_line.get_rect(center=(WIDTH // 2, 178)))

        shop = [
            ("1", "Wider Gaps", up_gap, MAX_GAP_LEVEL, "gap"),
            ("2", "Longer Magic", up_magic, MAX_MAGIC_LEVEL, "magic"),
            ("3", "Head Start", up_start, MAX_START_LEVEL, "start")
        ]
        row_y = 226
        for key_txt, label_txt, lvl, max_lvl, ckey in shop:
            if lvl >= max_lvl:
                cost_txt = "MAX"
                row_col = (160, 195, 235)
            else:
                cost = UPGRADE_COSTS[ckey][lvl]
                cost_txt = f"{cost} coins"
                row_col = (255, 215, 90) if coins >= cost else (150, 160, 180)
            row = font.render(f"{key_txt}) {label_txt} Lv {lvl}/{max_lvl}   {cost_txt}", True, row_col)
            screen.blit(row, row.get_rect(center=(WIDTH // 2, row_y)))
            row_y += 36

        blink = (pygame.time.get_ticks() // 500) % 2 == 0
        color = (255, 215, 90) if blink else (255, 245, 200)
        prompt = font.render("Press SPACE / W / UP or click to start", True, color)
        screen.blit(prompt, prompt.get_rect(center=(WIDTH // 2, 352)))

        best = font.render(f"Best: {best_score}", True, (160, 195, 235))
        screen.blit(best, best.get_rect(center=(WIDTH // 2, 392)))

    if paused:
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((8, 16, 34, 140))
        screen.blit(dim, (0, 0))
        p_text = big_font.render("PAUSED", True, (255, 255, 255))
        screen.blit(p_text, p_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)))
        p_hint = font.render("Press P to resume", True, (255, 215, 90))
        screen.blit(p_hint, p_hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 30)))

    if not alive and over_time >= 0.8:
        t = min(1.0, (over_time - 0.8) / 0.35)
        ease = t * t * (3.0 - 2.0 * t)
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((8, 12, 30, int(170 * ease)))
        screen.blit(dim, (0, 0))

        cy = HEIGHT // 2 + 10 - int(50 * (1.0 - ease))
        panel = pygame.Rect(0, 0, 480, 250)
        panel.center = (WIDTH // 2, cy)
        pygame.draw.rect(screen, (18, 28, 58), panel, border_radius=20)
        pygame.draw.rect(screen, (255, 215, 90), panel, 3, border_radius=20)

        label = "NEW BEST!" if new_best else "GAME OVER"
        label_color = (255, 215, 90) if new_best else (255, 230, 230)
        heading = big_font.render(label, True, label_color)
        screen.blit(heading, heading.get_rect(center=(panel.centerx, panel.top + 62)))

        s_line = font.render(f"Score: {score}   +{coins_earned} coins", True, (255, 255, 255))
        screen.blit(s_line, s_line.get_rect(center=(panel.centerx, panel.top + 112)))
        b_line = font.render(f"Best: {best_score}", True, (160, 195, 235))
        screen.blit(b_line, b_line.get_rect(center=(panel.centerx, panel.top + 156)))

        if t >= 1.0:
            blink = (pygame.time.get_ticks() // 450) % 2 == 0
            color = (255, 215, 90) if blink else (255, 248, 220)
            prompt = font.render("SPACE / R = retry   T = title screen", True, color)
            screen.blit(prompt, prompt.get_rect(center=(panel.centerx, panel.top + 208)))

    pygame.display.flip()

pygame.quit()
