import time
import math
import random
import os
import sys
import re
import subprocess

# ---------- НАСТРОЙКИ ----------
TREE_WIDTH = 24
TREE_ROWS = 17
TREE_COLUMN_X = 65
FPS = 15
FRAME_TIME = 1.0 / FPS

# ГЛОБАЛЬНЫЙ СДВИГ ТЕКСТА (в секундах).
# Если текст ОТСТАЕТ от музыки — сделай это число МЕНЬШЕ (например, -0.5).
# Если текст СПЕШИТ (появляется раньше музыки) — сделай БОЛЬШЕ (например, 0.5).
OFFSET = 0.0 

RESET = "\033[0m"
def rgb(r, g, b):
    return f"\033[38;2;{int(r)};{int(g)};{int(b)}m"

# ---------- ПАЛИТРЫ ДЛЯ ЁЛКИ ----------
PALETTES = [
    [(30, 200, 90), (90, 255, 150)],
    [(40, 160, 240), (100, 210, 255)],
    [(200, 70, 220), (255, 130, 255)],
    [(240, 160, 40), (255, 210, 90)],
    [(240, 60, 70), (255, 120, 120)],
    [(40, 210, 200), (100, 255, 240)],
    [(255, 120, 180), (255, 180, 220)],
]

TREE_CHARS = list("#*@%&801xo+=")
STAR_CHARS = ["★", "*", "✦", "◆", "✧"]

# ---------- ТЕКСТ ПЕСНИ (ТОЧНЫЙ ТАЙМИНГ ПОД ОРИГИНАЛ) ----------
LYRICS = [
    (0.0,   3.6,  "A face on a lover with a fire in his heart"),
    (4.3,   8.0,  "A man undercover, but you tore me apart"),
    (8.5,   10.0,  "Ooh-hoo"),
    (11.0, 13.9,  "Now I've found a real love, you'll never fool me again"),
    
    (13.9, 17.7,  "Last Christmas, I gave you my heart"),
    (17.7, 21.5,  "But the very next day, you gave it away"),
    (21.5, 25.3,  "This year, to save me from tears"),
    (25.3, 29.1,  "I'll give it to someone special"),
    
    (29.1, 32.9,  "Last Christmas, I gave you my heart"),
    (32.9, 36.7,  "But the very next day, you gave it away"),
    (36.7, 40.5,  "This year, to save me from tears"),
    (40.5, 44.3,  "I'll give it to someone special"),
    
    (44.3, 48.1,  "A face on a lover with a fire in his heart"),
    (48.1, 51.9,  "A man undercover, but you tore him apart"),
    (53.2, 57.0,  "Maybe next year, I'll give it to someone"),
    (57.0, 60.8,  "I'll give it to someone special"),
]
SONG_DURATION = 63.0 

# ---------- АУДИО ----------
AUDIO_FILE = "last_christmas.mp3"
audio_proc = None

def start_audio():
    global audio_proc
    if os.path.exists(AUDIO_FILE):
        try:
            # Запускаем музыку с самого начала файла
            audio_proc = subprocess.Popen(
                ["afplay", AUDIO_FILE],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        except Exception:
            audio_proc = None

def stop_audio():
    global audio_proc
    if audio_proc and audio_proc.poll() is None:
        try:
            audio_proc.terminate()
        except Exception:
            pass

os.system("cls" if os.name == "nt" else "clear")

# ---------- ГЕНЕРАЦИЯ ЁЛКИ ----------
def generate_tree():
    lines = []
    for i in range(TREE_ROWS):
        width = max(1, int(TREE_WIDTH * (i + 1) / TREE_ROWS))
        chars = [random.choice(TREE_CHARS) for _ in range(width)]
        left_pad = (TREE_WIDTH - width) // 2
        right_pad = TREE_WIDTH - width - left_pad
        lines.append([left_pad, "".join(chars), right_pad])
    trunk_pad = (TREE_WIDTH - 2) // 2
    lines.append([trunk_pad, "||", TREE_WIDTH - 2 - trunk_pad])
    return lines

tree_lines = generate_tree()

ANSI_RE = re.compile(r"\033\[[0-9;]*m")
def vlen(s): return len(ANSI_RE.sub("", s))
def pad_to(s, width): return s + " " * max(0, width - vlen(s))
def clear(): sys.stdout.write("\033[H"); sys.stdout.flush()
def hide_cursor(): sys.stdout.write("\033[?25l"); sys.stdout.flush()
def show_cursor(): sys.stdout.write("\033[?25h"); sys.stdout.flush()

def render_tree(t, tick):
    global tree_lines
    if tick % 20 == 0 and random.random() < 0.5:
        row = random.randint(0, len(tree_lines) - 2)
        pad_l, chars, pad_r = tree_lines[row]
        cl = list(chars)
        for j in range(len(cl)):
            if random.random() < 0.10:
                cl[j] = random.choice(TREE_CHARS)
        tree_lines[row] = [pad_l, "".join(cl), pad_r]

    pal_phase = t * 0.6
    n = len(PALETTES)
    idx1 = int(pal_phase) % n
    idx2 = (idx1 + 1) % n
    pal_a, pal_b = PALETTES[idx1], PALETTES[idx2]

    out = []
    star_char = STAR_CHARS[int(t * 2) % len(STAR_CHARS)]
    star_col = (255, 220, 100)
    star_pad = (TREE_WIDTH - 1) // 2
    out.append(" " * star_pad + rgb(*star_col) + star_char + RESET)

    num = len(tree_lines)
    for i, (pad_l, chars, pad_r) in enumerate(tree_lines):
        row_wave = 0.5 + 0.5 * math.sin(t * 2.8 - i * 0.5)
        c1 = pal_a[1]
        c2 = pal_b[0]
        col = (
            int(c1[0] + (c2[0] - c1[0]) * row_wave),
            int(c1[1] + (c2[1] - c1[1]) * row_wave),
            int(c1[2] + (c2[2] - c1[2]) * row_wave)
        )
        line_str = rgb(*col) + chars + RESET
        out.append(" " * pad_l + line_str + " " * pad_r)
    return out

# ---------- ОТРИСОВКА ТЕКСТА ----------
def render_lyrics(now):
    lines_out = []
    active_idx = -1
    
    # Ищем активную строку
    for idx, (start_t, end_t, _) in enumerate(LYRICS):
        if now >= start_t:
            active_idx = idx
        else:
            break

    for idx, (start_t, end_t, full_text) in enumerate(LYRICS):
        if now < start_t:
            break

        # Плавное появление букв
        if now <= end_t:
            progress = (now - start_t) / (end_t - start_t)
            visible_chars = int(len(full_text) * progress)
            visible_text = full_text[:visible_chars]
        else:
            visible_text = full_text

        col = (255, 230, 150) if idx == active_idx else (100, 105, 115)

        max_len = 42
        words = visible_text.split(" ")
        sublines = []
        cur = ""
        for w in words:
            if len(cur) + len(w) + 1 <= max_len:
                cur = (cur + " " + w).strip()
            else:
                if cur:
                    sublines.append(cur)
                cur = w
        if cur:
            sublines.append(cur)
        if not sublines:
            sublines = [""]

        for sub in sublines:
            lines_out.append(rgb(*col) + sub + RESET)
            
    return lines_out

# ---------- ГЛАВНЫЙ ЦИКЛ ----------
def main():
    start_audio()
    hide_cursor()
    start = time.time()
    tick = 0
    
    try:
        while True:
            # Применяем OFFSET к текущему времени
            now = (time.time() - start) + OFFSET
            tick += 1

            left_lines = render_lyrics(now)
            right_lines = render_tree(now, tick)

            total = max(len(left_lines), len(right_lines)) + 2
            frame = []
            frame.append(rgb(255, 200, 100) + "  ♪ Last Christmas ♪" + RESET)
            frame.append("")
            
            for r in range(total):
                l = left_lines[r] if r < len(left_lines) else ""
                rr = right_lines[r] if r < len(right_lines) else ""
                frame.append(pad_to(l, TREE_COLUMN_X) + rr)

            clear()
            sys.stdout.write("\n".join(frame) + "\033[J") 
            sys.stdout.flush()

            if now > SONG_DURATION:
                break
            time.sleep(FRAME_TIME)
            
    except KeyboardInterrupt:
        pass
    finally:
        stop_audio()
        show_cursor()
        clear()
        print("Спасибо за просмотр! С Рождеством!")

if __name__ == "__main__":
    main()