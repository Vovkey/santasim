import random

import pygame

pygame.init()
WIDTH, HEIGHT = 900, 560
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SantaSim")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 26)


GRAVITY = 1400.0
THRUST = 2800.0
MAX_RISE = 420.0
MAX_FALL = 520.0
TOP = 80.0
FLOOR = HEIGHT - 50.0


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

def draw_sleigh(surface, cx, cy):
    pygame.draw.polygon(surface, (200, 30, 48), [
        (cx - 46, cy - 8), (cx + 30, cy - 8), (cx + 50, cy + 2),
        (cx + 36, cy + 14), (cx - 36, cy + 14), (cx - 54, cy + 4),
    ])

    pygame.draw.line(surface, (245, 200, 95), (cx - 42, cy - 8), (cx + 30, cy - 8), 4)

    pygame.draw.circle(surface, (250, 220, 185), (cx - 8, cy - 20), 11)

    pygame.draw.polygon(surface, (215, 35, 52), [
        (cx - 20, cy - 26), (cx + 4, cy - 26), (cx - 24, cy - 44),
    ])
    pygame.draw.circle(surface, (255, 255, 255), (cx - 24, cy - 44), 5)
    pygame.draw.line(surface, (255, 255, 255), (cx - 20, cy - 25), (cx + 4, cy - 25), 5)

running = True
while running:
    dt = min(clock.tick(60) / 1000.0, 0.05)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False

    keys = pygame.key.get_pressed()
    mouse = pygame.mouse.get_pressed()[0]
    holding = keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP] or mouse

    if holding:
        vy -= THRUST * dt
    else:
        vy += GRAVITY * dt


    vy = max(-MAX_RISE, min(MAX_FALL, vy))
    y += vy * dt

    if y < TOP:
        y = TOP
        vy = 0.0
    if y > FLOOR:
        y = FLOOR
        vy = 0.0

    for flake in snow:
        flake[0] -= flake[3] * dt
        flake[1] += (10.0 + flake[3] * 0.08) * dt
        if flake[0] < -4:
            flake[0] = WIDTH + 4
            flake[1] = random.uniform(0, FLOOR + 24)
        if flake[1] > FLOOR + 24:
            flake[1] = random.uniform(0, 20)

    screen.fill((12, 26, 58))

    for flake in snow:
        pygame.draw.circle(screen, (235, 244, 255), (int(flake[0]), int(flake[1])), flake[2])

    pygame.draw.rect(screen, (225, 240, 255), (0, FLOOR + 26, WIDTH, HEIGHT - FLOOR - 26))

    draw_sleigh(screen, x, y)

    title = font.render("SantaSim - hold to lift, release to fall", True, (230, 240, 255))
    screen.blit(title, (24, 18))
    hint = font.render("SPACE / W / UP / mouse = lift     ESC to quit", True, (160, 195, 235))
    screen.blit(hint, (24, 44))

    pygame.display.flip()

pygame.quit()
