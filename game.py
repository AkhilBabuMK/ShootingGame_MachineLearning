import pygame
import random
import math
import pickle
from DataCollector import DataCollector
from model_eval import real_time_inference

pygame.init()

# -----------------------
# Constants
# -----------------------
SCREEN_W, SCREEN_H = 800, 600
TILE = 40
COLS = SCREEN_W // TILE
ROWS = SCREEN_H // TILE

PSIZE = 40          # player hitbox (matches original game.size)
SPRITE = 34          # visual sprite footprint inside the hitbox

PIT_TELEGRAPH_MS = 150
PIT_OPEN_MS = 1000
PIT_CLOSING_MS = 300

FALL_DURATION_MS = 700


# -----------------------
# Deterministic terrain noise (no randomness needed at runtime)
# -----------------------
def tile_hash(i, j):
    h = (i * 374761393 + j * 668265263)
    h = (h ^ (h >> 13)) * 1274126177
    h = h ^ (h >> 16)
    return ((h % 1000) + 1000) % 1000 / 1000


def build_background():
    """Pre-render the grass field, fence border and scenery once."""
    surf = pygame.Surface((SCREEN_W, SCREEN_H))

    for i in range(COLS):
        for j in range(ROWS):
            r = tile_hash(i * 7, j * 7)
            if r > 0.92:
                color = (122, 90, 54)     # dirt patch
            elif r > 0.8:
                color = (82, 131, 58)     # lighter grass
            elif r < 0.08:
                color = (67, 110, 44)     # darker grass
            else:
                color = (74, 122, 50)     # base grass

            pygame.draw.rect(surf, color, (i * TILE, j * TILE, TILE, TILE))

            r2 = tile_hash(i * 13 + 3, j * 13 + 7)
            if r2 > 0.7:
                speck = pygame.Surface((4, 4), pygame.SRCALPHA)
                speck.fill((0, 0, 0, 20))
                surf.blit(speck, (i * TILE + 7, j * TILE + 7))
                surf.blit(speck, (i * TILE + 23, j * TILE + 21))

    # faint chunk lines
    for i in range(0, COLS + 1, 2):
        pygame.draw.line(surf, (0, 0, 0, 15), (i * TILE, 0), (i * TILE, SCREEN_H))
    for j in range(0, ROWS + 1, 2):
        pygame.draw.line(surf, (0, 0, 0, 15), (0, j * TILE), (SCREEN_W, j * TILE))

    # scenery (trees / bushes), skip the playable border ring
    for i in range(2, COLS - 2, 3):
        for j in range(2, ROWS - 2, 3):
            r = tile_hash(i, j)
            if r < 0.06:
                cx, cy = i * TILE + TILE // 2, j * TILE + TILE // 2
                pygame.draw.rect(surf, (107, 74, 42), (cx - 3, cy - 2, 6, 14))
                pygame.draw.rect(surf, (47, 107, 42), (cx - 12, cy - 22, 24, 22))
                pygame.draw.rect(surf, (58, 128, 48), (cx - 8, cy - 26, 16, 10))
            elif r < 0.12:
                cx, cy = i * TILE + TILE // 2, j * TILE + TILE // 2
                pygame.draw.rect(surf, (58, 128, 48), (cx - 9, cy - 9, 18, 14))
                pygame.draw.rect(surf, (47, 107, 42), (cx - 9, cy + 2, 18, 4))

    # fence border
    fence_color = (138, 90, 50)
    for i in range(COLS):
        pygame.draw.rect(surf, fence_color, (i * TILE + 12, 6, 8, 22))
        pygame.draw.rect(surf, fence_color, (i * TILE + 12, SCREEN_H - 28, 8, 22))
    for j in range(ROWS):
        pygame.draw.rect(surf, fence_color, (6, j * TILE + 12, 22, 8))
        pygame.draw.rect(surf, fence_color, (SCREEN_W - 28, j * TILE + 12, 22, 8))

    return surf


def build_player_sprite(facing, walk_phase, moving):
    """Draw a small blocky pixel-art character onto a transparent surface."""
    surf = pygame.Surface((SPRITE, SPRITE), pygame.SRCALPHA)

    step = math.sin(walk_phase) * 3 if moving else 0

    # legs
    leg_l_h = 8 - max(0, step)
    leg_r_h = 8 - max(0, -step)
    pygame.draw.rect(surf, (44, 68, 128), (6, 25 + max(0, step), 8, leg_l_h))
    pygame.draw.rect(surf, (44, 68, 128), (16, 25 + max(0, -step), 8, leg_r_h))

    # torso
    pygame.draw.rect(surf, (61, 190, 108), (4, 13, 22, 14))
    pygame.draw.rect(surf, (31, 122, 67), (4, 13, 22, 14), 1)

    # arms
    pygame.draw.rect(surf, (47, 160, 90), (0, 14, 4, 12))
    pygame.draw.rect(surf, (47, 160, 90), (26, 14, 4, 12))

    # head + hair
    pygame.draw.rect(surf, (232, 185, 140), (6, 3, 18, 12))
    pygame.draw.rect(surf, (107, 74, 42), (6, 1, 18, 5))

    # eyes, shifted to face movement direction
    ex, ey = 9, 8
    if facing == "up":
        ey = 5
    elif facing == "down":
        ey = 10
    elif facing == "left":
        ex = 7
    elif facing == "right":
        ex = 11

    pygame.draw.rect(surf, (26, 26, 26), (ex, ey, 2, 2))
    pygame.draw.rect(surf, (26, 26, 26), (ex + 6, ey, 2, 2))

    return surf


# -----------------------
# Pit
# -----------------------
class Pit:
    """
    States: hidden -> telegraph (cracking warning) -> open (can hurt the
    player) -> closing -> hidden.
    """

    def __init__(self):
        self.x = 0
        self.y = 0
        self.size = PSIZE
        self.state = "hidden"
        self.timer = 0

    @property
    def visible(self):
        return self.state != "hidden"

    def activate(self, x, y):
        self.x = x
        self.y = y
        self.state = "telegraph"
        self.timer = pygame.time.get_ticks()

    def deactivate(self):
        self.state = "hidden"

    def rect(self):
        return pygame.Rect(self.x, self.y, self.size, self.size)

    def update(self):
        if self.state == "hidden":
            return
        now = pygame.time.get_ticks()
        elapsed = now - self.timer

        if self.state == "telegraph" and elapsed > PIT_TELEGRAPH_MS:
            self.state = "open"
            self.timer = now
        elif self.state == "open" and elapsed > PIT_OPEN_MS:
            self.state = "closing"
            self.timer = now
        elif self.state == "closing" and elapsed > PIT_CLOSING_MS:
            self.deactivate()

    def draw(self, screen):
        if self.state == "hidden":
            return

        cx, cy = self.x + self.size // 2, self.y + self.size // 2
        now = pygame.time.get_ticks()

        if self.state == "telegraph":
            elapsed = now - self.timer
            pulse = 0.5 + 0.5 * math.sin(elapsed / 80)
            alpha = int(120 + 100 * pulse)
            warn = pygame.Surface((self.size + 4, self.size + 4), pygame.SRCALPHA)
            pygame.draw.rect(warn, (220, 60, 60, alpha), warn.get_rect(), 2)
            pygame.draw.rect(warn, (40, 30, 20, 140), (4, 4, self.size - 4, self.size - 4))
            pygame.draw.line(warn, (20, 15, 10, 180), (6, 8), (18, 20), 1)
            pygame.draw.line(warn, (20, 15, 10, 180), (22, 6), (10, 24), 1)
            screen.blit(warn, (self.x - 2, self.y - 2))

        else:
            radius = self.size // 2
            if self.state == "closing":
                elapsed = now - self.timer
                radius = int(radius * max(0, 1 - elapsed / PIT_CLOSING_MS))
            if radius > 0:
                pygame.draw.circle(screen, (26, 20, 16), (cx, cy), radius)
                pygame.draw.circle(screen, (0, 0, 0), (cx, cy), int(radius * 0.6))
                pygame.draw.circle(screen, (0, 0, 0), (cx, cy), radius, 3)


# -----------------------
# Player
# -----------------------
class Player:
    def __init__(self, x, y, data_collector):
        self.x = x
        self.y = y
        self.spawn_x = x
        self.spawn_y = y
        self.data_collector = data_collector

        self.vx = 0
        self.vy = 0

        self.speed = 4
        self.size = PSIZE

        self.facing = "down"
        self.moving = False
        self.walk_phase = 0.0

        self.falling = False
        self.fall_timer = 0
        self.fall_target = (0, 0)

    def rect(self):
        return pygame.Rect(self.x, self.y, self.size, self.size)

    def start_fall(self, pit):
        self.falling = True
        self.fall_timer = pygame.time.get_ticks()
        self.fall_target = (pit.x + pit.size // 2, pit.y + pit.size // 2)
        self.vx = 0
        self.vy = 0

    def update(self):
        self.data_collector.collect(self)

        if self.falling:
            elapsed = pygame.time.get_ticks() - self.fall_timer
            if elapsed > FALL_DURATION_MS:
                self.falling = False
                self.x = self.spawn_x
                self.y = self.spawn_y
            return

        self.moving = self.vx != 0 or self.vy != 0
        if self.vy < 0:
            self.facing = "up"
        elif self.vy > 0:
            self.facing = "down"
        elif self.vx < 0:
            self.facing = "left"
        elif self.vx > 0:
            self.facing = "right"

        if self.moving:
            self.walk_phase += 0.3

        self.x += self.vx
        self.y += self.vy

        self.x = max(TILE, min(SCREEN_W - TILE - self.size, self.x))
        self.y = max(TILE, min(SCREEN_H - TILE - self.size, self.y))

    def draw(self, screen):
        scale = 1.0
        alpha = 255
        cx = self.x + self.size / 2
        cy = self.y + self.size / 2

        if self.falling:
            elapsed = pygame.time.get_ticks() - self.fall_timer
            f = min(1.0, elapsed / FALL_DURATION_MS)
            scale = max(0.05, 1 - f * 0.85)
            alpha = int(255 * (1 - f * 0.9))
            tx, ty = self.fall_target
            cx = cx + (tx - cx) * f * 0.3
            cy = cy + (ty - cy) * f * 0.3

        sprite = build_player_sprite(self.facing, self.walk_phase, self.moving)
        scaled_size = max(1, int(SPRITE * scale))
        if scaled_size != SPRITE:
            sprite = pygame.transform.smoothscale(sprite, (scaled_size, scaled_size))
        sprite.set_alpha(alpha)

        screen.blit(sprite, (cx - scaled_size / 2, cy - scaled_size / 2))


# -----------------------
# Game State
# -----------------------
class GameState:
    def __init__(self):
        self.data_collector = DataCollector()
        self.player = Player(400, 300, data_collector=self.data_collector)
        self.pit = Pit()
        self.background = build_background()

        self.last_attack = 0
        self.next_attack_time = random.randint(2000, 5000)
        self.falls = 0


# -----------------------
# Setup
# -----------------------
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas", 20)

game = GameState()

running = True

# -----------------------
# Game Loop
# -----------------------
while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            print("creating dataset...")
            xs, ys = game.data_collector.create_dataset()

            with open("dataset.pkl", "wb") as f:
                pickle.dump((xs, ys), f)

    keys = pygame.key.get_pressed()

    # Reset velocity
    game.player.vx = 0
    game.player.vy = 0

    # Movement input (all four directions, including diagonals)
    if keys[pygame.K_LEFT]:
        game.player.vx = -game.player.speed
    if keys[pygame.K_RIGHT]:
        game.player.vx = game.player.speed
    if keys[pygame.K_UP]:
        game.player.vy = -game.player.speed
    if keys[pygame.K_DOWN]:
        game.player.vy = game.player.speed

    current_time = pygame.time.get_ticks()

    if game.pit.state == "hidden":
        if current_time - game.last_attack > game.next_attack_time:

            game.next_attack_time = random.randint(2000, 5000)
            last_five_frames = game.data_collector.get_last_frames()

            prediction = real_time_inference(last_five_frames)

            if prediction is not None:
                px = float(game.player.x + prediction[0])
                py = float(game.player.y + prediction[1])

                px = max(TILE, min(SCREEN_W - TILE - game.pit.size, px))
                py = max(TILE, min(SCREEN_H - TILE - game.pit.size, py))

                game.pit.activate(px, py)
                game.last_attack = current_time

    # Update
    game.player.update()
    game.pit.update()

    if game.pit.state == "open" and not game.player.falling:
        if game.player.rect().colliderect(game.pit.rect()):
            game.player.start_fall(game.pit)
            game.falls += 1

    # Draw
    screen.blit(game.background, (0, 0))

    game.pit.draw(screen)
    game.player.draw(screen)

    hud = font.render(f"falls: {game.falls}", True, (255, 255, 255))
    screen.blit(hud, (12, 10))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()