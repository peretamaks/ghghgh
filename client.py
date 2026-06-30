import socket
import json
from threading import Thread
from pygame import *

WIDTH, HEIGHT = 800, 600
init()
screen = display.set_mode((WIDTH, HEIGHT))
clock = time.Clock()
display.set_caption("⚡ Кібер-Понг ⚡")

def connect_to_server():
    while True:
        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.connect(('localhost', 8080))
            my_id = int(client.recv(24).decode().strip())
            return my_id, client
        except:
            time.wait(500)

def receive():
    global buffer, game_state
    while True:
        try:
            data = client.recv(2048).decode()
            if not data: break
            buffer += data
            while "\n" in buffer:
                packet, buffer = buffer.split("\n", 1)
                if packet.strip():
                    game_state = json.loads(packet)
        except:
            break

# Шрифти та ініціалізація даних
font_win = font.Font(None, 64)
font_main = font.Font(None, 48)
font_countdown = font.Font(None, 120)

buffer = ""
game_state = {}
my_id, client = connect_to_server()

Thread(target=receive, daemon=True).start()

running = True
while running:
    for e in event.get():
        if e.type == QUIT:
            running = False

    # Перевірка на наявність даних від сервера
    if not game_state:
        screen.fill((20, 20, 20))
        waiting_text = font_main.render("Очікування суперника...", True, (150, 150, 150))
        screen.blit(waiting_text, waiting_text.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
        display.update()
        clock.tick(60)
        continue

    # 1. Екран завершення гри
    if game_state.get("winner") is not None:
        screen.fill((15, 15, 15))
        if game_state["winner"] == my_id:
            text = "АБСОЛЮТНА ПЕРЕМОГА! 🏆"
            color = (0, 255, 100)
        else:
            text = "ПОРАЗКА. Спробуй ще! 💥"
            color = (255, 50, 50)

        win_text = font_win.render(text, True, color)
        screen.blit(win_text, win_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30)))
        
        info_text = font_main.render("Очікуйте перезапуску лобі...", True, (150, 150, 150))
        screen.blit(info_text, info_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50)))
        
        display.update()
        clock.tick(30)
        continue

    # 2. Екран зворотного відліку
    if game_state.get("countdown", 0) > 0:
        screen.fill((25, 25, 25))
        # Малюємо рахунок на фоні навіть під час відліку
        score_text = font_main.render(f"{game_state['scores'][0]}   {game_state['scores'][1]}", True, (70, 70, 70))
        screen.blit(score_text, score_text.get_rect(center=(WIDTH // 2, 40)))
        
        count_text = font_countdown.render(str(game_state["countdown"]), True, (255, 215, 0))
        screen.blit(count_text, count_text.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
        display.update()
        continue

    # 3. Основний ігровий процес
    screen.fill((20, 20, 25))

    # Малюємо роздільну лінію посередині поля (сітку)
    for y in range(0, HEIGHT, 30):
        draw.rect(screen, (40, 40, 50), (WIDTH // 2 - 2, y, 4, 15))

    # Малюємо платформи (Гравець 0 - зелений, Гравець 1 - неоновий рожевий)
    draw.rect(screen, (0, 255, 150), (20, int(game_state['paddles']['0']), 15, 100), border_radius=5)
    draw.rect(screen, (255, 0, 150), (WIDTH - 35, int(game_state['paddles']['1']), 15, 100), border_radius=5)

    # Малюємо м'яч
    draw.circle(screen, (255, 255, 255), (int(game_state['ball']['x']), int(game_state['ball']['y'])), 10)

    # Рахунок
    score_text = font_main.render(f"{game_state['scores'][0]} : {game_state['scores'][1]}", True, (240, 240, 240))
    screen.blit(score_text, score_text.get_rect(center=(WIDTH // 2, 40)))

    # Обробка звукових подій (сюди можна підставити mixer.Sound)
    if game_state.get('sound_event'):
        if game_state['sound_event'] == 'wall_hit':
            pass 
        elif game_state['sound_event'] == 'platform_hit':
            pass
        elif game_state['sound_event'] == 'goal':
            pass

    display.update()
    clock.tick(60)

    # Керування
    keys = key.get_pressed()
    if keys[K_w]:
        client.send(b"UP")
    elif keys[K_s]:
        client.send(b"DOWN")

client.close()
exit()