import pygame
import random
import sys
import os
import json

# ==========================================================
# 1. 初期設定
# ==========================================================
pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 500, 700 
FPS = 60
LANE_WIDTH = WIDTH // 4
TARGET_Y = HEIGHT - 120
NORMAL_SPEED = 7
CHALLENGE_SPEED = 12
TIME_LIMIT = 30 
CHALLENGE_TIME = 30 

WHITE = (255, 255, 255); BLACK = (0, 0, 0); RED = (255, 0, 0)
BLUE = (100, 149, 237); YELLOW = (255, 255, 0); GREEN = (0, 255, 0)
GRAY = (150, 150, 150); GOLD = (255, 215, 0); PURPLE = (128, 0, 128)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("暇つぶしリズムゲーム")
clock = pygame.time.Clock()

# セーブデータファイル名
RANKING_FILE = "ranking.json"
ACHIEVEMENT_FILE = "achievements.json"

RANK_DATA = [(7000, "eスポーツエース級"), (5000, "プロゲーマー級"), (4000, "上級者級"), (2000, "アマチュア級"), (0, "見習い級")]
DISPLAY_ACHV_LIST = [
    (99999, "覚醒級", "解禁条件: 超挑戦者モードクリア"),
    (7000, "eスポーツエース級", "解禁条件: 7000点以上"),
    (5000, "プロゲーマー級", "解禁条件: 5000点以上"),
    (4000, "上級者級", "解禁条件: 4000点以上"),
    (2000, "アマチュア級", "解禁条件: 2000点以上"),
    (0, "見習い級", "解禁条件: 0点以上")
]

# --- 関数：データの読み書き ---
def load_json(file_path, default_value):
    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception: pass
    return default_value

def save_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

# --- ★関数：完全リセット処理 ---
def hard_reset():
    """ファイルを削除し、メモリ上のデータを初期化する"""
    if os.path.exists(RANKING_FILE): os.remove(RANKING_FILE)
    if os.path.exists(ACHIEVEMENT_FILE): os.remove(ACHIEVEMENT_FILE)
    global top_scores, unlocked_ranks
    top_scores = [0, 0, 0, 0, 0]
    unlocked_ranks = []
    reset_game()

# 初期データの読み込み
top_scores = load_json(RANKING_FILE, [0, 0, 0, 0, 0])
unlocked_ranks = load_json(ACHIEVEMENT_FILE, []) 

# フォント設定
font_path = r"C:\Windows\Fonts\meiryo.ttc"
try:
    if os.path.exists(font_path):
        font = pygame.font.Font(font_path, 30)
        large_font = pygame.font.Font(font_path, 50)
        small_font = pygame.font.Font(font_path, 22)
    else:
        font = pygame.font.Font(None, 40); large_font = pygame.font.Font(None, 60); small_font = pygame.font.Font(None, 28)
except Exception:
    font = pygame.font.Font(None, 40); large_font = pygame.font.Font(None, 60); small_font = pygame.font.Font(None, 28)

# ボタンRect設定
restart_rect = pygame.Rect(WIDTH//2 - 190, HEIGHT - 90, 150, 60) # 続ける
exit_rect = pygame.Rect(WIDTH//2 + 40, HEIGHT - 90, 150, 60)     # やめる
achv_btn_rect = pygame.Rect(WIDTH//2 - 125, HEIGHT - 170, 250, 60) # アチーブメント
back_rect = pygame.Rect(WIDTH//2 - 75, HEIGHT - 90, 150, 60)      # 戻る
# 【追加】「最初から」ボタン（アチーブメントボタンのさらに上）
hard_reset_rect = pygame.Rect(WIDTH//2 - 125, HEIGHT - 240, 250, 60)

class Note:
    def __init__(self, lane, is_gold=False, speed=NORMAL_SPEED):
        self.lane = lane; self.x = lane * LANE_WIDTH + LANE_WIDTH // 2 - 30
        self.y = -50; self.speed = speed; self.rect = pygame.Rect(self.x, self.y, 60, 25)
        self.active = True; self.is_gold = is_gold

    def update(self):
        self.y += self.speed; self.rect.y = self.y
        return self.y > HEIGHT

    def draw(self, surface):
        color = GOLD if self.is_gold else (PURPLE if game_state == "CHALLENGE" else BLUE)
        pygame.draw.rect(surface, color, self.rect)

def reset_game():
    global notes, score, start_ticks, game_state, spawn_timer, result_timer, current_display_rank, lives, ready_timer, time_left
    notes = []; score = 0; game_state = "READY"; spawn_timer = 0; result_timer = 0
    ready_timer = 0; lives = 5; current_display_rank = "判定中..."; time_left = TIME_LIMIT
    try: pygame.mixer.music.stop() 
    except Exception: pass 

reset_game()

# ==========================================================
# 5. メインループ
# ==========================================================
running = True
while running:
    screen.fill(BLACK); mouse_pos = pygame.mouse.get_pos()

    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False
        if event.type == pygame.KEYDOWN:
            if game_state in ["PLAYING", "CHALLENGE"]:
                keys_mapped = [pygame.K_d, pygame.K_f, pygame.K_j, pygame.K_k]
                for i, key in enumerate(keys_mapped):
                    if event.key == key:
                        for note in notes:
                            if note.lane == i and note.active:
                                if TARGET_Y - 50 < note.y < TARGET_Y + 50:
                                    score += 500 if note.is_gold else 100
                                    if note.is_gold and game_state == "CHALLENGE": lives = min(5, lives + 1)
                                    note.active = False; break
        if event.type == pygame.MOUSEBUTTONDOWN:
            if game_state == "RESULT" and result_timer >= 100:
                if restart_rect.collidepoint(mouse_pos): reset_game()
                elif exit_rect.collidepoint(mouse_pos): running = False
                elif achv_btn_rect.collidepoint(mouse_pos): game_state = "ACHIEVEMENT"
                # 【追加】最初からボタンが押された時の処理
                elif hard_reset_rect.collidepoint(mouse_pos): hard_reset()
            elif game_state == "ACHIEVEMENT":
                if back_rect.collidepoint(mouse_pos): game_state = "RESULT"

    if game_state == "READY":
        ready_timer += 1
        time_left = TIME_LIMIT
        if ready_timer == 120:
            game_state = "PLAYING"; start_ticks = pygame.time.get_ticks() 
            try: pygame.mixer.music.load("bgm.mp3"); pygame.mixer.music.play(0)
            except Exception: pass

    elif game_state == "PLAYING":
        seconds_passed = (pygame.time.get_ticks() - start_ticks) / 1000
        time_left = max(0, TIME_LIMIT - seconds_passed)
        if time_left <= 0:
            for threshold, title in RANK_DATA:
                if score >= threshold:
                    if title not in unlocked_ranks: unlocked_ranks.append(title); save_json(ACHIEVEMENT_FILE, unlocked_ranks)
                    break
            if score >= 8000: game_state = "CHALLENGE_PRE"; result_timer = 0; notes = []; pygame.mixer.music.stop()
            else: game_state = "RESULT"; pygame.mixer.music.stop(); top_scores.append(score); top_scores.sort(reverse=True); top_scores = top_scores[:5]; save_json(RANKING_FILE, top_scores)
        spawn_timer += 1
        if spawn_timer > 25: notes.append(Note(random.randint(0, 3), random.randint(1, 10) == 1)); spawn_timer = 0

    elif game_state == "CHALLENGE_PRE":
        result_timer += 1; screen.fill((random.randint(0, 80), 0, 0)) 
        m1 = large_font.render("WARNING!!", True, RED); m2 = font.render("超挑戦者モード突入", True, WHITE)
        screen.blit(m1, (WIDTH//2 - m1.get_width()//2, HEIGHT//2 - 60)); screen.blit(m2, (WIDTH//2 - m2.get_width()//2, HEIGHT//2 + 10))
        if result_timer > 150: game_state = "CHALLENGE"; start_ticks = pygame.time.get_ticks(); spawn_timer = 0

    elif game_state == "CHALLENGE":
        seconds_passed = (pygame.time.get_ticks() - start_ticks) / 1000
        time_left = max(0, CHALLENGE_TIME - seconds_passed)
        screen.fill((30, 0, 30)); pygame.draw.rect(screen, RED, (0, 0, WIDTH, HEIGHT), 8) 
        if time_left <= 0: 
            game_state = "RESULT"; 
            if "覚醒級" not in unlocked_ranks: unlocked_ranks.append("覚醒級"); save_json(ACHIEVEMENT_FILE, unlocked_ranks)
            top_scores.append(score); top_scores.sort(reverse=True); top_scores = top_scores[:5]; save_json(RANKING_FILE, top_scores)
        if lives <= 0: game_state = "RESULT"; top_scores.append(score); top_scores.sort(reverse=True); top_scores = top_scores[:5]; save_json(RANKING_FILE, top_scores)
        spawn_timer += 1
        if spawn_timer > 12: notes.append(Note(random.randint(0, 3), random.randint(1, 10) == 1, CHALLENGE_SPEED)); spawn_timer = 0
        life_txt = font.render(f"LIFE: {'♥' * lives}", True, RED); screen.blit(life_txt, (15, 60))

    if game_state in ["READY", "PLAYING", "CHALLENGE"]:
        for note in notes:
            if note.active:
                if note.update():
                    note.active = False
                    if game_state == "CHALLENGE": lives -= 1 
                note.draw(screen)
        notes = [n for n in notes if n.active]
        for i in range(1, 4): pygame.draw.line(screen, WHITE, (i * LANE_WIDTH, 0), (i * LANE_WIDTH, HEIGHT), 1)
        pygame.draw.line(screen, RED, (0, TARGET_Y), (WIDTH, TARGET_Y), 4)
        screen.blit(font.render(f"スコア: {score}", True, WHITE), (15, 15))
        time_txt = font.render(f"TIME: {int(time_left)}", True, GREEN if time_left > 5 else RED)
        screen.blit(time_txt, (WIDTH - time_txt.get_width() - 15, 15))
        key_labels = ['D', 'F', 'J', 'K']; pressed = pygame.key.get_pressed()
        for i, label in enumerate(key_labels):
            is_p = pressed[getattr(pygame, f"K_{label.lower()}")]
            rect = pygame.Rect(i * LANE_WIDTH + LANE_WIDTH // 2 - 35, TARGET_Y + 20, 70, 50)
            pygame.draw.rect(screen, WHITE if is_p else GRAY, rect, 0 if is_p else 3)
            lbl = font.render(label, True, BLACK if is_p else YELLOW); screen.blit(lbl, (rect.x + (rect.width - lbl.get_width()) // 2, rect.y + 5))
        if game_state == "READY":
            msg = large_font.render("READY..." if ready_timer < 90 else "GO!", True, YELLOW if ready_timer < 90 else GREEN)
            screen.blit(msg, (WIDTH//2 - msg.get_width()//2, HEIGHT//2 - 30))

    elif game_state == "RESULT":
        result_timer += 1 
        screen.blit(font.render("TIME UP!" if lives > 0 else "挑戦失敗...", True, YELLOW if lives > 0 else RED), (WIDTH//2 - 80, 50))
        screen.blit(font.render(f"最終スコア: {score}", True, WHITE), (WIDTH//2 - 100, 100))
        actual_rank = "見習い級"
        for threshold, title in RANK_DATA:
            if score >= threshold: actual_rank = title; break
        if result_timer < 100:
            if result_timer % 4 == 0: current_display_rank = random.choice([t for _, t, _ in DISPLAY_ACHV_LIST])
            r_text = large_font.render(current_display_rank, True, GRAY)
            screen.blit(r_text, (WIDTH//2 - r_text.get_width()//2 + random.randint(-4,4), 180 + random.randint(-4,4)))
        else:
            r_text = large_font.render(actual_rank, True, GOLD); screen.blit(r_text, (WIDTH//2 - r_text.get_width()//2, 180))
            if lives > 0 and score >= 8000: screen.blit(small_font.render("【超挑戦者モード クリア！】", True, GREEN), (WIDTH//2 - 130, 250))
            for i, s in enumerate(top_scores):
                t = small_font.render(f"{i+1}位: {s} 点", True, RED if s == score and score > 0 else WHITE)
                screen.blit(t, (WIDTH//2 - t.get_width()//2, 300 + i * 30))
            
            # --- リザルト画面のボタン群 ---
            btn_list = [
                (hard_reset_rect, "最初から", RED),
                (achv_btn_rect, "アチーブメント", YELLOW), 
                (restart_rect, "続ける", GREEN), 
                (exit_rect, "やめる", GRAY)
            ]
            for r, t, c in btn_list:
                is_h = r.collidepoint(mouse_pos); pygame.draw.rect(screen, WHITE if is_h else c, r, 0 if is_h else 3)
                txt = font.render(t, True, BLACK if is_h else WHITE); screen.blit(txt, (r.x + (r.width - txt.get_width()) // 2, r.y + 10))

    elif game_state == "ACHIEVEMENT":
        screen.blit(large_font.render("ー 称号一覧 ー", True, GOLD), (WIDTH//2 - 150, 20))
        for i, (th, title, hint) in enumerate(DISPLAY_ACHV_LIST):
            is_u = title in unlocked_ranks
            screen.blit(font.render(f"[{title if is_u else '？？？'}]", True, WHITE if is_u else GRAY), (40, 90 + i * 75))
            screen.blit(small_font.render(hint, True, GRAY), (50, 130 + i * 75))
        is_h = back_rect.collidepoint(mouse_pos); pygame.draw.rect(screen, WHITE if is_h else GREEN, back_rect, 0 if is_h else 3)
        txt = font.render("戻る", True, BLACK if is_h else WHITE); screen.blit(txt, (back_rect.x + (back_rect.width - txt.get_width()) // 2, back_rect.y + 10))

    pygame.display.flip(); clock.tick(FPS)
pygame.quit(); sys.exit()