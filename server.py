import socket
import json
import threading
import time
import random

WIDTH, HEIGHT = 800, 600
INITIAL_BALL_SPEED = 5
PADDLE_SPEED = 12  # Трохи збільшено для динаміки
PADDLE_HEIGHT = 100
COUNTDOWN_START = 3

class GameServer:
    def __init__(self, host='0.0.0.0', port=8080):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind((host, port))
        self.server.listen(2)
        print("🎮 Сервер запущено. Очікування підключень...")

        self.clients = {0: None, 1: None}
        self.connected = {0: False, 1: False}
        self.lock = threading.Lock()
        self.reset_game_state()
        self.sound_event = None

    def reset_game_state(self):
        self.paddles = {0: 250, 1: 250}
        self.scores = [0, 0]
        self.ball_speed = INITIAL_BALL_SPEED
        self.reset_ball()
        self.countdown = COUNTDOWN_START
        self.game_over = False
        self.winner = None

    def reset_ball(self):
        # М'яч летить випадково, але не суто вертикально
        angle_x = random.choice([-1, 1])
        angle_y = random.uniform(-0.7, 0.7)
        self.ball = {
            "x": WIDTH // 2,
            "y": HEIGHT // 2,
            "vx": INITIAL_BALL_SPEED * angle_x,
            "vy": INITIAL_BALL_SPEED * angle_y
        }
        self.ball_speed = INITIAL_BALL_SPEED

    def handle_client(self, pid):
        conn = self.clients[pid]
        try:
            while True:
                data = conn.recv(64).decode()
                if not data:
                    break
                with self.lock:
                    if data == "UP":
                        self.paddles[pid] = max(10, self.paddles[pid] - PADDLE_SPEED)
                    elif data == "DOWN":
                        self.paddles[pid] = min(HEIGHT - PADDLE_HEIGHT - 10, self.paddles[pid] + PADDLE_SPEED)
        except:
            pass
        finally:
            with self.lock:
                self.connected[pid] = False
                self.game_over = True
                self.winner = 1 - pid
                print(f"Гравець {pid} відключився.")

    def broadcast_state(self):
        state = json.dumps({
            "paddles": self.paddles,
            "ball": self.ball,
            "scores": self.scores,
            "countdown": max(self.countdown, 0),
            "winner": self.winner if self.game_over else None,
            "sound_event": self.sound_event
        }) + "\n"
        for pid, conn in list(self.clients.items()):
            if conn and self.connected[pid]:
                try:
                    conn.sendall(state.encode())
                except:
                    self.connected[pid] = False

    def ball_logic(self):
        while self.countdown > 0:
            time.sleep(1)
            with self.lock:
                self.countdown -= 1
                self.broadcast_state()

        while not self.game_over and all(self.connected.values()):
            with self.lock:
                self.ball['x'] += self.ball['vx']
                self.ball['y'] += self.ball['vy']

                # Відбиття від верхньої/нижньої стіни
                if self.ball['y'] <= 15 or self.ball['y'] >= HEIGHT - 15:
                    self.ball['vy'] *= -1
                    self.sound_event = "wall_hit"

                # Логіка відбиття від платформ з фізикою кута та прискоренням
                # Ліва платформа (Гравець 0)
                if self.ball['vx'] < 0 and 30 <= self.ball['x'] <= 45:
                    if self.paddles[0] <= self.ball['y'] <= self.paddles[0] + PADDLE_HEIGHT:
                        self.reflect_ball(self.paddles[0])

                # Права платформа (Гравець 1)
                elif self.ball['vx'] > 0 and WIDTH - 45 <= self.ball['x'] <= WIDTH - 30:
                    if self.paddles[1] <= self.ball['y'] <= self.paddles[1] + PADDLE_HEIGHT:
                        self.reflect_ball(self.paddles[1])

                # Виліт за межі (Голи)
                if self.ball['x'] < 0:
                    self.scores[1] += 1
                    self.reset_ball()
                    self.sound_event = "goal"
                elif self.ball['x'] > WIDTH:
                    self.scores[0] += 1
                    self.reset_ball()
                    self.sound_event = "goal"

                if self.scores[0] >= 10:
                    self.game_over = True
                    self.winner = 0
                elif self.scores[1] >= 10:
                    self.game_over = True
                    self.winner = 1

                self.broadcast_state()
                self.sound_event = None
            time.sleep(0.016)

    def reflect_ball(self, paddle_y):
        """Розрахунок нового кута відскоку та прискорення м'яча"""
        relative_intersect_y = (paddle_y + (PADDLE_HEIGHT / 2)) - self.ball['y']
        normalized_intersect_y = relative_intersect_y / (PADDLE_HEIGHT / 2)
        
        # Поступове збільшення швидкості (макс 15)
        self.ball_speed = min(self.ball_speed + 0.6, 15)
        
        # Розраховуємо вектор швидкості
        self.ball['vx'] = (-1 if self.ball['vx'] > 0 else 1) * self.ball_speed
        self.ball['vy'] = -normalized_intersect_y * self.ball_speed
        self.sound_event = 'platform_hit'

    def accept_players(self):
        for pid in [0, 1]:
            conn, addr = self.server.accept()
            self.clients[pid] = conn
            conn.sendall((str(pid) + "\n").encode())
            self.connected[pid] = True
            print(f"Гравець {pid} приєднався з {addr}")
            threading.Thread(target=self.handle_client, args=(pid,), daemon=True).start()

    def run(self):
        while True:
            self.accept_players()
            self.reset_game_state()
            
            # Очікуємо старт гри
            game_thread = threading.Thread(target=self.ball_logic, daemon=True)
            game_thread.start()

            while not self.game_over and all(self.connected.values()):
                time.sleep(0.1)

            print(f"Раунд завершено. Переміг: Гравець {self.winner}")
            time.sleep(3)

            for pid in [0, 1]:
                if self.clients[pid]:
                    try: self.clients[pid].close()
                    except: pass
                self.clients[pid] = None
                self.connected[pid] = False

if __name__ == "__main__":
    GameServer().run()