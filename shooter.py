import pygame
from DataCollector import DataCollector
from model_eval import real_time_inference
import random

pygame.init()

# -----------------------
# Player
# -----------------------

class Pit:
    def __init__(self):
        self.x = 0
        self.y = 0

        self.size = 40
        self.visible = False

        self.timer = 0

    def activate(self, x, y):
        self.x = x
        self.y = y
        self.visible = True
        self.timer = pygame.time.get_ticks()
               

    def deactivate(self):
        self.visible = False

    def update(self):
        if self.visible:
            now = pygame.time.get_ticks()
            # self.draw(screen)
            if now - self.timer > 1000: # Pit is visible for 2 seconds
                self.deactivate()

    def draw(self, screen):
        if self.visible:
            pygame.draw.rect(
                screen,
                (0, 0, 255),
                (self.x, self.y, self.size, self.size)
            )

class Player:
    def __init__(self, x, y, data_collector):
        self.x = x
        self.y = y
        self.data_collector = data_collector

        self.vx = 0
        self.vy = 0

        self.speed = 10
        self.size = 40
        self.color = (0, 255, 0)

        self.active_pit_time = 3000

    def update(self):
        self.data_collector.collect(self)
        self.x += self.vx
        self.y += self.vy
       

    def draw(self, screen):
        pygame.draw.rect(
            screen,
            self.color,
            (self.x, self.y, self.size, self.size)
        )


# -----------------------
# Enemy
# -----------------------
# class Enemy:
#     def __init__(self, x, y):
#         self.x = x
#         self.y = y

#         self.speed = 10
#         self.size = 40
#         self.color = (255, 0, 0)

#         self.state = "CHASE"

#     def update(self, player, prediction=None):

#         if self.state == "CHASE":
#             if prediction is not None:

#                 target_x = float(player.x + prediction[0])
#                 target_y = float(player.y + prediction[1])

#                 dx = target_x - self.x
#                 dy = target_y - self.y

#                 dist = (dx**2 + dy**2) ** 0.5

#                 if dist != 0:
#                     self.x += float(self.speed * dx / dist)
#                     # self.y += float(self.speed * dy / dist)
#             # else:
#             #     # If no prediction, just chase the current position
#             #     pass
#                 # dx = player.x - self.x
#                 # dy = player.y - self.y

#                 # dist = (dx**2 + dy**2) ** 0.5

#                 # if dist != 0:
#                 #     self.x += self.speed * dx / dist
#                 #     self.y += self.speed * dy / dist

#             # ----
#             # dx = player.x - self.x
#             # dy = player.y - self.y

#             # dist = (dx**2 + dy**2) ** 0.5

#             # if dist != 0:
#             #     self.x += self.speed * dx / dist
#             #     self.y += self.speed * dy / dist


#     def draw(self, screen):
#         print(type(self.x))
#         print(type(self.y))
#         print(self.x, self.y)
#         pygame.draw.rect(
#             screen,
#             self.color,
#             (self.x, self.y, self.size, self.size)
#         )


# -----------------------
# Game State
# -----------------------
class GameState:
    def __init__(self):
        self.data_collector = DataCollector()
        self.player = Player(400, 300, data_collector=self.data_collector)
        # self.enemy = Enemy(100, 100)
        self.pit = Pit()

        self.last_attack = 0
        self.next_attack_time = random.randint(2000, 5000)
        
# -----------------------
# Setup
# -----------------------
screen = pygame.display.set_mode((800, 600))
clock = pygame.time.Clock()

game = GameState()

running = True


# -----------------------
# Game Loop
# -----------------------
while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            # print("Saving data to data.csv...")
            # game.data_collector.save_csv("data.csv")
            print("creating dataset...")
            xs, ys = game.data_collector.create_dataset()

            #storing the dataset as pickle

            import pickle
            with open("dataset.pkl", "wb") as f:
                pickle.dump((xs, ys), f )

    keys = pygame.key.get_pressed()

    # Reset velocity
    game.player.vx = 0
    game.player.vy = 0

    # Movement input
    if keys[pygame.K_LEFT]:
        game.player.vx = -game.player.speed
    if keys[pygame.K_RIGHT]:
        game.player.vx = game.player.speed
    if keys[pygame.K_UP]:
        game.player.vy = -game.player.speed
    if keys[pygame.K_DOWN]:
        game.player.vy = game.player.speed

    current_time = pygame.time.get_ticks()


    if not game.pit.visible:
        if current_time - game.last_attack > game.next_attack_time:

            game.next_attack_time = random.randint(2000, 5000)
            last_five_frames = game.data_collector.get_last_frames()
            
            prediction = real_time_inference(last_five_frames)

            if prediction is not None:
                game.pit.x = float(game.player.x + prediction[0])
                game.pit.y = float(game.player.y + prediction[1])

                game.pit.activate(game.pit.x, game.pit.y)
                game.last_attack = current_time


    # Update
    game.player.update()
    game.pit.update()
    # game.enemy.update(game.player, prediction)

    # Draw
    screen.fill((0, 0, 0))

    game.player.draw(screen)
    game.pit.draw(screen)
    # game.enemy.draw(screen)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()