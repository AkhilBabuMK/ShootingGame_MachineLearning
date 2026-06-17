import pygame
from DataCollector import DataCollector
from model_eval import real_time_inference

pygame.init()

# -----------------------
# Player
# -----------------------
class Player:
    def __init__(self, x, y, data_collector):
        self.x = x
        self.y = y
        self.data_collector = data_collector

        self.vx = 0
        self.vy = 0

        self.speed = 5
        self.size = 40
        self.color = (0, 255, 0)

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
class Enemy:
    def __init__(self, x, y):
        self.x = x
        self.y = y

        self.speed = 2
        self.size = 40
        self.color = (255, 0, 0)

        self.state = "CHASE"

    def update(self, player, prediction=None):

        if self.state == "CHASE":
            if prediction is not None:

                target_x = float(player.x + prediction[0])
                target_y = float(player.y + prediction[1])

                dx = target_x - self.x
                dy = target_y - self.y

                dist = (dx**2 + dy**2) ** 0.5

                if dist != 0:
                    self.x += float(self.speed * dx / dist)
                    self.y += float(self.speed * dy / dist)
            # else:
            #     # If no prediction, just chase the current position
            #     pass
                # dx = player.x - self.x
                # dy = player.y - self.y

                # dist = (dx**2 + dy**2) ** 0.5

                # if dist != 0:
                #     self.x += self.speed * dx / dist
                #     self.y += self.speed * dy / dist

            # ----
            # dx = player.x - self.x
            # dy = player.y - self.y

            # dist = (dx**2 + dy**2) ** 0.5

            # if dist != 0:
            #     self.x += self.speed * dx / dist
            #     self.y += self.speed * dy / dist


    def draw(self, screen):
        print(type(self.x))
        print(type(self.y))
        print(self.x, self.y)
        pygame.draw.rect(
            screen,
            self.color,
            (self.x, self.y, self.size, self.size)
        )


# -----------------------
# Game State
# -----------------------
class GameState:
    def __init__(self):
        self.data_collector = DataCollector()
        self.player = Player(400, 300, data_collector=self.data_collector)
        self.enemy = Enemy(100, 100)
        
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

    last_five_frames = game.data_collector.get_last_frames()
    
    prediction = real_time_inference(last_five_frames)

    # Update
    game.player.update()
    game.enemy.update(game.player, prediction)

    # Draw
    screen.fill((0, 0, 0))

    game.player.draw(screen)
    game.enemy.draw(screen)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()