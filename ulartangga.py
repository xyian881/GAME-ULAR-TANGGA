"""
=====================================================================
 ULAR TANGGA MATEMATIKA, PJOK & SEJARAH INDONESIA  -  Python + Pygame
=====================================================================
Cara menjalankan:
    1. Pasang Python 3.8+ lalu pasang pygame (versi 2.x):
           pip install pygame
    2. Jalankan:
           python ulartangga.py
=====================================================================
"""

import math
import random
import sys
from fractions import Fraction

import pygame

# =====================================================================
# 1. KONFIGURASI & KONSTANTA
# =====================================================================
WIN_W, WIN_H = 1100, 720
FPS = 60
FORCE_SCALE = None

GRID = 10
CELL = 64
BOARD_PX = GRID * CELL
BOARD_X, BOARD_Y = 30, 40

PANEL_X, PANEL_Y, PANEL_W, PANEL_H = 700, 30, 370, 660

WHITE = (255, 255, 255)
DARK = (40, 44, 68)
GRAY = (130, 136, 160)

LADDERS = {3: 22, 8: 30, 21: 42, 28: 76, 50: 67, 71: 92, 80: 99}
SNAKES = {17: 7, 54: 34, 62: 19, 64: 60, 87: 24, 93: 73, 95: 75, 98: 78}

SNAKE_COLORS = [(39, 174, 96), (142, 68, 173), (230, 126, 34), (22, 160, 133),
                (233, 30, 99), (52, 152, 219), (192, 57, 43), (155, 89, 182)]

DIFFICULTY = {
    "Easy": dict(color=(46, 204, 113), time=20, penalty=0,
                 desc="Soal tingkat dasar / pemula  |  salah: tertahan"),
    "Hard": dict(color=(243, 156, 18), time=30, penalty=0,
                 desc="Soal tingkat menengah  |  salah: tertahan"),
    "Extreme": dict(color=(231, 76, 60), time=45, penalty=0,
                    desc="Soal tingkat mahir / sulit  |  salah: tertahan"),
}

PLAYER_COLORS = [(231, 76, 60), (52, 152, 219), (46, 204, 113), (155, 89, 182)]
TOKEN_OFFSETS = [(-14, -2), (14, -2), (-14, 12), (14, 12)]

CELL_PALETTE = [(255, 224, 130), (129, 212, 250), (244, 143, 177),
                (165, 214, 167), (206, 147, 216), (255, 171, 145)]

VIEW = {"scale": 1.0, "ox": 0, "oy": 0}

GLOBAL_LEADERBOARD = [
    {"name": "Budi Juara", "score": 100, "diff": "Hard", "subject": "Matematika"},
    {"name": "Sari Sportif", "score": 100, "diff": "Easy", "subject": "PJOK"},
    {"name": "Andi Sejarawan", "score": 100, "diff": "Extreme", "subject": "Sejarah"},
]


def to_canvas(pos):
    s = VIEW["scale"] or 1.0
    return int((pos[0] - VIEW["ox"]) / s), int((pos[1] - VIEW["oy"]) / s)


def mouse_pos():
    return to_canvas(pygame.mouse.get_pos())


# =====================================================================
# 2. FUNGSI BANTU
# =====================================================================
def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    return t * t * (3 - 2 * t)


def shade(color, f):
    if f >= 0:
        return tuple(int(v + (255 - v) * f) for v in color)
    return tuple(int(v * (1 + f)) for v in color)


_font_cache = {}


def get_font(size, bold=True):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = pygame.font.SysFont(
            "segoeui,helveticaneue,arial,dejavusans", size, bold=bold)
    return _font_cache[key]


def draw_text(surf, text, size, color, pos, anchor="center", bold=True, shadow=None):
    font = get_font(size, bold)
    if shadow:
        img = font.render(text, True, shadow)
        surf.blit(img, img.get_rect(**{anchor: (pos[0] + 2, pos[1] + 2)}))
    img = font.render(text, True, color)
    rect = img.get_rect(**{anchor: pos})
    surf.blit(img, rect)
    return rect


def wrap_text(text, size, max_w, bold=True):
    font = get_font(size, bold)
    lines, cur = [], ""
    for word in text.split(" "):
        test = (cur + " " + word).strip()
        if font.size(test)[0] <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_text(text, size, max_w, bold=True):
    font = get_font(size, bold)
    if font.size(text)[0] <= max_w:
        return text
    while text and font.size(text + "...")[0] > max_w:
        text = text[:-1]
    return text + "..."


def draw_shadow_rect(surf, rect, radius, offset=(0, 6), alpha=70):
    s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(s, (0, 0, 0, alpha), s.get_rect(), border_radius=radius)
    surf.blit(s, (rect.x + offset[0], rect.y + offset[1]))


def draw_card(surf, rect, accent, title, dy=0):
    r = rect.move(0, dy)
    draw_shadow_rect(surf, r, 24, (0, 8), 90)
    pygame.draw.rect(surf, (252, 252, 255), r, border_radius=24)
    band = pygame.Rect(r.x, r.y, r.w, 64)
    pygame.draw.rect(surf, accent, band, border_top_left_radius=24,
                     border_top_right_radius=24)
    draw_text(surf, title, 30, WHITE, band.center, shadow=shade(accent, -0.4))
    return r


def local_center(n):
    idx = n - 1
    row, col = idx // GRID, idx % GRID
    if row % 2 == 1:
        col = GRID - 1 - col
    return col * CELL + CELL // 2, (GRID - 1 - row) * CELL + CELL // 2


def square_center(n):
    x, y = local_center(n)
    return x + BOARD_X, y + BOARD_Y


def star_points(cx, cy, ro, ri, n=5):
    pts = []
    for i in range(n * 2):
        ang = -math.pi / 2 + i * math.pi / n
        r = ro if i % 2 == 0 else ri
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


# =====================================================================
# 3. GAMBAR ULAR, TANGGA, DADU
# =====================================================================
def draw_ladder(surf, p1, p2, scale=1.0):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = math.hypot(dx, dy) or 1
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    off = 9 * scale
    for sgn in (-1, 1):
        a = (p1[0] + nx * off * sgn, p1[1] + ny * off * sgn)
        b = (p2[0] + nx * off * sgn, p2[1] + ny * off * sgn)
        pygame.draw.line(surf, (121, 85, 48), a, b, int(6 * scale) + 1)
    steps = max(2, int(length // (20 * scale)))
    for i in range(1, steps):
        t = i / steps
        cx, cy = lerp(p1[0], p2[0], t), lerp(p1[1], p2[1], t)
        a = (cx + nx * off, cy + ny * off)
        b = (cx - nx * off, cy - ny * off)
        pygame.draw.line(surf, (222, 184, 135), a, b, int(4 * scale) + 1)


def draw_snake(surf, tail, head, color, scale=1.0, seed=0.0):
    dx, dy = head[0] - tail[0], head[1] - tail[1]
    length = math.hypot(dx, dy) or 1
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    n = max(12, int(length / 3))
    waves = max(2, round(length / 80))
    amp = 13 * scale
    pts = []
    for i in range(n + 1):
        t = i / n
        w = math.sin(t * waves * math.pi * 2 + seed) * amp * math.sin(math.pi * t)
        pts.append((tail[0] + dx * t + nx * w, tail[1] + dy * t + ny * w))
    outline = shade(color, -0.45)
    for i, (x, y) in enumerate(pts):
        r = (3 + 8 * i / n) * scale
        pygame.draw.circle(surf, outline, (int(x), int(y)), int(r + 2))
    for i, (x, y) in enumerate(pts):
        r = (3 + 8 * i / n) * scale
        pygame.draw.circle(surf, color, (int(x), int(y)), int(r))
    for i, (x, y) in enumerate(pts):
        if i % 6 < 3 and i > 2:
            r = (3 + 8 * i / n) * scale * 0.5
            pygame.draw.circle(surf, shade(color, 0.4), (int(x), int(y)), int(r))
    hx, hy = pts[-1]
    px, py = pts[-2]
    fx, fy = hx - px, hy - py
    fl = math.hypot(fx, fy) or 1
    fx, fy = fx / fl, fy / fl
    gx, gy = -fy, fx
    t1 = (hx + fx * 11 * scale, hy + fy * 11 * scale)
    t2 = (hx + fx * 19 * scale, hy + fy * 19 * scale)
    pygame.draw.line(surf, (220, 30, 60), (hx, hy), t1, 2)
    pygame.draw.line(surf, (220, 30, 60), t1, (t2[0] + gx * 4, t2[1] + gy * 4), 2)
    pygame.draw.line(surf, (220, 30, 60), t1, (t2[0] - gx * 4, t2[1] - gy * 4), 2)
    pygame.draw.circle(surf, outline, (int(hx), int(hy)), int(12 * scale + 2))
    pygame.draw.circle(surf, color, (int(hx), int(hy)), int(12 * scale))
    for s in (-1, 1):
        ex = hx + fx * 3 * scale + gx * 5 * s * scale
        ey = hy + fy * 3 * scale + gy * 5 * s * scale
        pygame.draw.circle(surf, WHITE, (int(ex), int(ey)), int(3.6 * scale) + 1)
        pygame.draw.circle(surf, (20, 20, 30), (int(ex + fx), int(ey + fy)), int(1.8 * scale) + 1)


PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)],
        4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
        5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
        6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}


def draw_dice(surf, center, size, value, jitter=(0, 0)):
    r = pygame.Rect(0, 0, size, size)
    r.center = (center[0] + jitter[0], center[1] + jitter[1])
    draw_shadow_rect(surf, r, 18, (0, 6), 80)
    pygame.draw.rect(surf, WHITE, r, border_radius=18)
    pygame.draw.rect(surf, (210, 214, 230), r, 3, border_radius=18)
    gap = size * 0.27
    for gx, gy in PIPS[value]:
        pygame.draw.circle(surf, DARK,
                           (int(r.centerx + gx * gap), int(r.centery + gy * gap)),
                           int(size * 0.075) + 1)


def draw_cone(surf, cx, base_y, color, h=36, w=24, shadow=True, ground_y=None):
    cx, base_y = int(cx), int(base_y)
    r = w // 2
    apex_y = base_y - h
    light, dark, edge = shade(color, 0.45), shade(color, -0.28), shade(color, -0.6)
    if shadow:
        gy = int(base_y if ground_y is None else ground_y)
        sh = pygame.Surface((w + 14, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 70), sh.get_rect())
        surf.blit(sh, (cx - (w + 14) // 2, gy - 4))
    body = [(cx, apex_y), (cx - r, base_y), (cx + r, base_y)]
    pygame.draw.polygon(surf, color, body)
    pygame.draw.ellipse(surf, color, (cx - r, base_y - 6, w, 12))
    pygame.draw.polygon(surf, dark, [(cx, apex_y), (cx + 1, base_y + 6), (cx + r, base_y)])
    pygame.draw.line(surf, light, (cx, apex_y + 4), (cx - int(r * 0.55), base_y - 3), 3)
    f1, f2 = 0.42, 0.62
    band = [(cx - r * f1, apex_y + h * f1), (cx + r * f1, apex_y + h * f1),
            (cx + r * f2, apex_y + h * f2), (cx - r * f2, apex_y + h * f2)]
    pygame.draw.polygon(surf, WHITE, band)
    pygame.draw.polygon(surf, edge, body, 2)
    pygame.draw.arc(surf, edge, (cx - r, base_y - 6, w, 12), math.pi, 2 * math.pi, 2)
    pygame.draw.circle(surf, light, (cx, apex_y), 4)
    pygame.draw.circle(surf, edge, (cx, apex_y), 4, 1)


# =====================================================================
# 4. GENERATOR SOAL (MATEMATIKA, PJOK, SEJARAH & CAMPURAN)
# =====================================================================
class Question:
    def __init__(self, text, options, correct, category):
        self.text, self.options = text, options
        self.correct, self.category = correct, category


NAMES = ["Budi", "Sari", "Andi", "Dewi", "Rina", "Joko"]


def _int_options(answer, fmt=str, step=1):
    opts = {answer}
    spread = max(4, abs(answer) // 6)
    guard = 0
    while len(opts) < 4 and guard < 300:
        guard += 1
        cand = answer + random.choice((-1, 1)) * random.randint(1, spread) * step
        if answer >= 0 and cand < 0:
            continue
        opts.add(cand)
    ordered = list(opts)
    random.shuffle(ordered)
    return [fmt(o) for o in ordered], ordered.index(answer)


def _make_int_q(text, answer, category, fmt=str, step=1):
    options, idx = _int_options(answer, fmt, step)
    return Question(text, options, idx, category)


def _shuffle_mcq(text, options, correct_idx, category):
    correct_ans = options[correct_idx]
    shuffled = list(options)
    random.shuffle(shuffled)
    return Question(text, shuffled, shuffled.index(correct_ans), category)


# Bank Soal PJOK Lengkap
PJOK_QUESTIONS = {
    "Easy": [
        ("Apa tujuan utama melakukan pemanasan sebelum olahraga inti?", ["Mencegah cedera dan melemaskan otot", "Membuat tubuh cepat lelah", "Menambah berat badan", "Menurunkan detak jantung"], 0, "PJOK: Dasar Olahraga"),
        ("Sebelum berolahraga inti, kita wajib melakukan apa?", ["Pemanasan (Warming up)", "Langsung tidur", "Makan berat", "Pendinginan"], 0, "PJOK: Kesehatan"),
        ("Alat yang digunakan dalam permainan bola basket adalah...", ["Bola dan keranjang/ring", "Raket dan kok", "Tongkat dan bola kasti", "Net dan bola voli"], 0, "PJOK: Dasar Olahraga"),
        ("Lari jarak pendek disebut juga dengan istilah...", ["Lari sprint / cepat", "Maraton", "Jogging santai", "Lari estafet"], 0, "PJOK: Dasar Olahraga"),
    ],
    "Hard": [
        ("Bagaimana teknik dasar mengoper bola dalam permainan bola basket?", ["Passing", "Dribbling", "Shooting", "Pivot"], 0, "PJOK: Teknik Permainan"),
        ("Berapa ukuran tinggi net bola voli untuk putra standar internasional?", ["2,43 meter", "2,24 meter", "2,00 meter", "2,50 meter"], 0, "PJOK: Peraturan Olahraga"),
        ("Induk organisasi sepak bola resmi di Indonesia adalah...", ["PSSI", "PBSI", "PERBASI", "PBVSI"], 0, "PJOK: Peraturan Olahraga"),
        ("Sikap awal badan saat melakukan guling depan (roll depan) adalah...", ["Jongkok menghadap matras", "Berbaring telentang", "Berdiri membelakangi", "Duduk bersila"], 0, "PJOK: Teknik Permainan"),
    ],
    "Extreme": [
        ("Apa komponen kebugaran jasmani yang berkaitan dengan kemampuan jantung dan paru-paru?", ["Daya tahan (Endurance)", "Kelenturan (Flexibility)", "Kecepatan (Speed)", "Kekuatan (Strength)"], 0, "PJOK: Fisiologi Olahraga"),
        ("Berapa lama waktu durasi normal pertandingan sepak bola resmi (tanpa extra time)?", ["2 x 45 menit", "2 x 30 menit", "4 x 12 menit", "2 x 20 menit"], 0, "PJOK: Fisiologi & Peraturan"),
        ("Gaya renang yang posisi tubuhnya menghadap ke permukaan air disebut gaya...", ["Gaya bebas", "Gaya batu", "Gaya tenggelam", "Gaya tidur"], 0, "PJOK: Anatomi & Fisiologi"),
        ("Berapa jumlah pemain inti dalam satu tim bola voli di lapangan per regu?", ["6 pemain", "5 pemain", "7 pemain", "11 pemain"], 0, "PJOK: Peraturan Olahraga"),
    ]
}

# Bank Soal Kolonialisme Indonesia (1511 - 1945)
SEJARAH_QUESTIONS = {
    "Easy": [
        ("Pada tahun 1511, Portugis merebut kota pelabuhan penting di Nusantara. Kota tersebut adalah...", ["Malaka", "Sunda Kelapa", "Banten", "Aceh"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Kongsi dagang Belanda yang didirikan pada tahun 1602 disebut...", ["VOC (Verenigde Oostindische Compagnie)", "EIC (East India Company)", "Compagnie des Indes", "Estado da India"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Sistem Tanam Paksa (Cultuurstelsel) mulai diberlakukan di Jawa pada tahun...", ["1830", "1811", "1901", "1942"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Kebijakan Politik Etis di Hindia Belanda diumumkan oleh Ratu Belanda Wilhelmina pada tahun...", ["1901", "1830", "1811", "1945"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Pada Maret 1942, Hindia Belanda diduduki oleh...", ["Jepang", "Inggris", "Portugis", "Prancis"], 0, "Sejarah: Kolonialisme 1511-1945"),
    ],
    "Hard": [
        ("Perjanjian Giyanti tahun 1755 membagi wilayah Kesultanan Mataram menjadi dua kerajaan, yaitu...", ["Surakarta dan Yogyakarta", "Demak dan Cirebon", "Banten dan Banjar", "Pajang dan Gresik"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Gubernur Jenderal Herman Willem Daendels membangun jalan sepanjang Pulau Jawa yang dikenal sebagai...", ["Jalan Raya Pos (Groote Postweg)", "Jalan Tol Cipali", "Jalur Kereta Priangan", "Jalan Tanam Paksa"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Sistem pajak tanah yang diperkenalkan Thomas Stamford Raffles pada masa pemerintahan Inggris disebut...", ["Sistem sewa tanah (Landrent)", "Sistem Tanam Paksa", "Sistem Ekonomi Liberal", "Sistem Monopoli VOC"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Tiga program utama Politik Etis (Trias van Deventer) adalah edukasi, emigrasi, dan...", ["Irigasi", "Industrialisasi", "Urbanisasi", "Militerisasi"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Perang Aceh melawan Belanda dimulai pada tahun...", ["1873", "1830", "1901", "1859"], 0, "Sejarah: Kolonialisme 1511-1945"),
    ],
    "Extreme": [
        ("Perjanjian Tuntang pada tahun 1811 menandai penyerahan Hindia Belanda kepada...", ["Inggris", "Jepang", "Prancis", "Portugis"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Undang-Undang Agraria tahun 1870 membuka jalan bagi...", ["Modal swasta untuk menyewa tanah jangka panjang", "Pembagian tanah gratis kepada petani pribumi", "Monopoli perdagangan oleh pemerintah kolonial", "Penghapusan kerja rodi di Jawa"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Pada Maret 1942 di Kalijati, penyerahan tanpa syarat Hindia Belanda kepada Jepang ditandatangani oleh...", ["Letjen Hein ter Poorten", "Gubernur Jenderal Van Heutsz", "Jenderal Van Swieten", "Gubernur Jenderal Daendels"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Istilah untuk pekerja paksa yang dikerahkan pemerintah pendudukan Jepang di Indonesia adalah...", ["Romusha", "Kuli Kontrak", "Heiho", "Peta"], 0, "Sejarah: Kolonialisme 1511-1945"),
        ("Perang Puputan Badung di Bali melawan Belanda terjadi pada tahun...", ["1906", "1859", "1873", "1830"], 0, "Sejarah: Kolonialisme 1511-1945"),
    ],
}


def gen_math_easy():
    a, b = random.randint(2, 35), random.randint(2, 35)
    return _make_int_q(f"{a} + {b} = ?", a + b, "Matematika: Pertambahan")


def gen_math_hard():
    a, b = random.randint(3, 15), random.randint(3, 12)
    return _make_int_q(f"{a} × {b} = ?", a * b, "Matematika: Perkalian")


def gen_math_extreme():
    kind = random.choice(("div_mul", "mul_div"))
    if kind == "div_mul":
        b = random.randint(2, 10)
        quotient = random.randint(2, 12)
        a = b * quotient
        c = random.randint(2, 10)
        return _make_int_q(f"{a} ÷ {b} × {c} = ?", quotient * c, "Matematika: Kali & Bagi")
    else:
        c = random.randint(2, 10)
        ans = random.randint(2, 15)
        product = c * ans
        factors = [i for i in range(2, product) if product % i == 0]
        if factors:
            a = random.choice(factors)
            b = product // a
        else:
            a, b = product, 1
        return _make_int_q(f"{a} × {b} ÷ {c} = ?", ans, "Matematika: Kali & Bagi")


def generate_question(level, subject):
    if subject == "Campuran":
        subject = random.choice(["Matematika", "PJOK", "Sejarah"])
    if subject == "PJOK":
        q_text, opts, corr, cat = random.choice(PJOK_QUESTIONS[level])
        return _shuffle_mcq(q_text, opts, corr, cat)
    elif subject == "Sejarah":
        q_text, opts, corr, cat = random.choice(SEJARAH_QUESTIONS[level])
        return _shuffle_mcq(q_text, opts, corr, cat)
    else:
        if level == "Easy":
            return gen_math_easy()
        elif level == "Hard":
            return gen_math_hard()
        else:
            return gen_math_extreme()


# =====================================================================
# 5. KOMPONEN UI: Tombol, Latar belakang
# =====================================================================
class Button:
    def __init__(self, rect, text, color, text_color=WHITE, size=26, radius=16, multiline=False):
        self.rect = pygame.Rect(rect)
        self.text, self.color, self.text_color = text, color, text_color
        self.size, self.radius = size, radius
        self.multiline = multiline
        self.hover = 0.0
        self.enabled = True
        self.selected = False

    def update(self, mouse, dt):
        target = 1.0 if (self.enabled and self.rect.collidepoint(mouse)) else 0.0
        self.hover += (target - self.hover) * min(1.0, dt * 14)

    def clicked(self, e):
        return (self.enabled and e.type == pygame.MOUSEBUTTONDOWN
                and e.button == 1 and self.rect.collidepoint(e.pos))

    def draw(self, surf, dy=0):
        base = self.color if self.enabled else (150, 155, 170)
        lift = int(self.hover * 3)
        r = self.rect.move(0, dy - lift)
        pygame.draw.rect(surf, shade(base, -0.35), r.move(0, 5), border_radius=self.radius)
        pygame.draw.rect(surf, shade(base, self.hover * 0.18), r, border_radius=self.radius)
        if self.selected:
            pygame.draw.rect(surf, WHITE, r, 4, border_radius=self.radius)

        if self.multiline:
            max_w = r.w - 24
            max_h = r.h - 12
            cur_size = self.size
            lines = wrap_text(self.text, cur_size, max_w)
            while cur_size > 13:
                line_h = cur_size + 3
                too_wide = any(get_font(cur_size).size(l)[0] > max_w for l in lines)
                too_tall = len(lines) * line_h > max_h
                if not too_wide and not too_tall:
                    break
                cur_size -= 2
                lines = wrap_text(self.text, cur_size, max_w)

            line_h = cur_size + 3
            total_h = len(lines) * line_h
            y0 = r.centery - total_h // 2 + line_h // 2
            for i, line in enumerate(lines):
                draw_text(surf, line, cur_size, self.text_color,
                          (r.centerx, y0 + i * line_h), shadow=shade(base, -0.45))
        else:
            draw_text(surf, self.text, self.size, self.text_color, r.center,
                      shadow=shade(base, -0.45))


class Background:
    def __init__(self):
        self.grad = pygame.Surface((WIN_W, WIN_H))
        top, bottom = (100, 200, 255), (186, 150, 255)
        for y in range(WIN_H):
            pygame.draw.line(self.grad, lerp_color(top, bottom, y / WIN_H),
                             (0, y), (WIN_W, y))
        self.bubbles = []
        for _ in range(28):
            r = random.randint(10, 46)
            s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (255, 255, 255, random.randint(30, 70)), (r, r), r)
            pygame.draw.circle(s, (255, 255, 255, 100), (r, r), r, 2)
            self.bubbles.append(dict(s=s, r=r, x=random.uniform(0, WIN_W),
                                     y=random.uniform(0, WIN_H),
                                     v=random.uniform(12, 38),
                                     ph=random.uniform(0, 6.28)))
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        for b in self.bubbles:
            b["y"] -= b["v"] * dt
            if b["y"] < -b["r"] * 2:
                b["y"] = WIN_H + b["r"] * 2
                b["x"] = random.uniform(0, WIN_W)

    def draw(self, surf):
        surf.blit(self.grad, (0, 0))
        for b in self.bubbles:
            x = b["x"] + math.sin(self.t * 0.8 + b["ph"]) * 20
            surf.blit(b["s"], (x - b["r"], b["y"] - b["r"]))


# =====================================================================
# 6. POP-UP / DIALOG MODAL
# =====================================================================
class Popup:
    APPEAR = 0.35

    def __init__(self):
        self.t = 0.0
        self.closed = False

    @property
    def appear(self):
        return ease_out_cubic(min(1.0, self.t / self.APPEAR))

    @property
    def ready(self):
        return self.t >= self.APPEAR

    def draw_overlay(self, surf):
        ov = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        ov.fill((15, 18, 45, int(160 * self.appear)))
        surf.blit(ov, (0, 0))

    @property
    def dy(self):
        return int((1 - self.appear) * 70)


class InfoPopup(Popup):
    def __init__(self, title, message, accent, on_close, auto=None, icon=None):
        super().__init__()
        self.title, self.message, self.accent = title, message, accent
        self.on_close, self.auto, self.icon = on_close, auto, icon
        self.card = pygame.Rect(0, 0, 580, 360)
        self.card.center = (WIN_W // 2, WIN_H // 2)
        self.btn = Button((self.card.centerx - 90, self.card.bottom - 74, 180, 50),
                          "OK", accent)

    def close(self):
        if not self.closed:
            self.closed = True
            self.on_close()

    def update(self, dt, mouse):
        self.t += dt
        self.btn.update(mouse, dt)
        if self.auto is not None and self.t > self.auto:
            self.close()

    def handle_event(self, e):
        if not self.ready:
            return
        if self.btn.clicked(e) or (e.type == pygame.KEYDOWN and
                                   e.key in (pygame.K_RETURN, pygame.K_SPACE)):
            self.close()

    def draw(self, surf):
        self.draw_overlay(surf)
        dy = self.dy
        r = draw_card(surf, self.card, self.accent, self.title, dy)
        if self.icon:
            cx, cy = r.x + 78, r.y + 170
            up = self.icon == "up"
            col = (46, 204, 113) if up else (231, 76, 60)
            d = -1 if up else 1
            pts = [(cx, cy + 40 * d), (cx - 32, cy - 6 * d), (cx - 12, cy - 6 * d),
                   (cx - 12, cy - 40 * d), (cx + 12, cy - 40 * d),
                   (cx + 12, cy - 6 * d), (cx + 32, cy - 6 * d)]
            pygame.draw.polygon(surf, col, pts)
            text_x, max_w = r.x + 130, r.w - 160
        else:
            text_x, max_w = r.x + 32, r.w - 64

        y_cur = r.y + 92
        for para in self.message.split("\n"):
            for line in wrap_text(para, 22, max_w, bold=False):
                draw_text(surf, line, 22, DARK, (text_x, y_cur),
                          anchor="topleft", bold=False)
                y_cur += 30
        self.btn.draw(surf, dy)


class QuestionPopup(Popup):
    OPT_COLOR = (88, 101, 242)

    def __init__(self, question, player, dice, time_limit, ok_text, bad_text,
                 on_answer):
        super().__init__()
        self.q, self.player, self.dice = question, player, dice
        self.limit = self.remaining = time_limit
        self.ok_text, self.bad_text, self.on_answer = ok_text, bad_text, on_answer
        self.chosen = None
        self.result_t = 0.0
        self.card = pygame.Rect(0, 0, 700, 520)
        self.card.center = (WIN_W // 2, WIN_H // 2)
        self.buttons = []
        for i in range(4):
            col, row = i % 2, i // 2
            b = Button((self.card.x + 30 + col * 328, self.card.y + 280 + row * 86,
                        312, 74), f"{'ABCD'[i]}.  {question.options[i]}",
                       self.OPT_COLOR, size=22, multiline=True)
            self.buttons.append(b)

    def choose(self, i):
        if self.chosen is None:
            self.chosen = i
            self.result_t = 0.0

    @property
    def correct(self):
        return self.chosen == self.q.correct

    def update(self, dt, mouse):
        self.t += dt
        for b in self.buttons:
            b.update(mouse, dt)
        if self.chosen is None:
            if not self.ready:
                return
            self.remaining -= dt
            if self.remaining <= 0:
                self.choose(-1)
        else:
            self.result_t += dt
            if self.result_t >= 1.9 and not self.closed:
                self.closed = True
                self.on_answer(self.correct, self.chosen == -1)

    def handle_event(self, e):
        if not self.ready or self.chosen is not None:
            return
        for i, b in enumerate(self.buttons):
            if b.clicked(e):
                self.choose(i)
        if e.type == pygame.KEYDOWN and pygame.K_1 <= e.key <= pygame.K_4:
            self.choose(e.key - pygame.K_1)

    def draw(self, surf):
        self.draw_overlay(surf)
        dy = self.dy
        r = draw_card(surf, self.card, self.player.color, "", dy)
        pygame.draw.circle(surf, WHITE, (r.x + 40, r.y + 32), 15)
        pygame.draw.circle(surf, self.player.color, (r.x + 40, r.y + 32), 11)
        draw_text(surf, f"Giliran {self.player.name}", 30, WHITE, (r.x + 66, r.y + 32),
                  anchor="midleft", shadow=shade(self.player.color, -0.4))
        chip = pygame.Rect(r.x + 30, r.y + 80, 310, 34)
        pygame.draw.rect(surf, (230, 232, 250), chip, border_radius=17)
        draw_text(surf, fit_text(self.q.category, 17, chip.w - 20), 17, (88, 101, 242), chip.center)
        draw_text(surf, f"Dadu: {self.dice}", 24, DARK, (r.right - 30, r.y + 97),
                  anchor="midright")
        size = 28 if len(self.q.text) < 55 else 21
        lines = wrap_text(self.q.text, size, r.w - 70)
        total_h = len(lines) * (size + 8)
        y0 = r.y + 126 + (140 - total_h) // 2
        for i, line in enumerate(lines):
            draw_text(surf, line, size, DARK, (r.centerx, y0 + i * (size + 8)),
                      anchor="midtop")
        for i, b in enumerate(self.buttons):
            if self.chosen is None:
                b.color = self.OPT_COLOR
            elif i == self.q.correct:
                b.color = (39, 174, 96)
            elif i == self.chosen:
                b.color = (192, 57, 43)
            else:
                b.color = (170, 175, 195)
            b.draw(surf, dy)
        if self.chosen is None:
            bar = pygame.Rect(r.x + 30, r.bottom - 42, 640, 14)
            pygame.draw.rect(surf, (225, 228, 240), bar, border_radius=7)
            frac = clamp(self.remaining / self.limit, 0, 1)
            fill = bar.copy()
            fill.w = int(bar.w * frac)
            pygame.draw.rect(surf, lerp_color((231, 76, 60), (46, 204, 113), frac),
                             fill, border_radius=7)
            draw_text(surf, f"{max(0, math.ceil(self.remaining))} detik", 18, GRAY,
                      (r.right - 30, r.bottom - 58), anchor="midright")
        else:
            if self.correct:
                msg, col = f"Benar! {self.ok_text}", (39, 174, 96)
            else:
                prefix = "Waktu habis! " if self.chosen == -1 else "Salah! "
                msg, col = prefix + self.bad_text, (192, 57, 43)
            draw_text(surf, msg, 28, col, (r.centerx, r.bottom - 36))


class WinPopup(Popup):
    def __init__(self, player, on_menu, on_quit):
        super().__init__()
        self.player = player
        self.card = pygame.Rect(0, 0, 600, 400)
        self.card.center = (WIN_W // 2, WIN_H // 2)
        self.b_menu = Button((self.card.x + 40, self.card.bottom - 84, 240, 56),
                             "Menu Utama", (88, 101, 242))
        self.b_quit = Button((self.card.right - 280, self.card.bottom - 84, 240, 56),
                             "Keluar", (231, 76, 60))
        self.on_menu, self.on_quit = on_menu, on_quit
        self.confetti = [dict(x=random.uniform(0, WIN_W), y=random.uniform(-600, 0),
                              vy=random.uniform(120, 300), ph=random.uniform(0, 6.28),
                              c=random.choice(CELL_PALETTE + PLAYER_COLORS),
                              w=random.randint(6, 12), h=random.randint(8, 16))
                         for _ in range(170)]

    def update(self, dt, mouse):
        self.t += dt
        self.b_menu.update(mouse, dt)
        self.b_quit.update(mouse, dt)
        for c in self.confetti:
            c["y"] += c["vy"] * dt
            if c["y"] > WIN_H + 20:
                c["y"] = -20
                c["x"] = random.uniform(0, WIN_W)

    def handle_event(self, e):
        if not self.ready:
            return
        if self.b_menu.clicked(e):
            self.on_menu()
        elif self.b_quit.clicked(e):
            self.on_quit()

    def draw(self, surf):
        self.draw_overlay(surf)
        dy = self.dy
        r = draw_card(surf, self.card, (243, 156, 18), "SELAMAT!", dy)
        pulse = 1 + 0.08 * math.sin(self.t * 5)
        pygame.draw.polygon(surf, (255, 193, 7),
                            star_points(r.centerx, r.y + 140, 52 * pulse, 22 * pulse))
        pygame.draw.polygon(surf, (255, 143, 0),
                            star_points(r.centerx, r.y + 140, 52 * pulse, 22 * pulse), 4)
        draw_text(surf, self.player.name, 40, self.player.color, (r.centerx, r.y + 225))
        draw_text(surf, "memenangkan permainan!", 26, DARK, (r.centerx, r.y + 270))
        self.b_menu.draw(surf, dy)
        self.b_quit.draw(surf, dy)
        for c in self.confetti:
            x = c["x"] + math.sin(self.t * 2 + c["ph"]) * 18
            pygame.draw.rect(surf, c["c"], (x, c["y"], c["w"], c["h"]))


# =====================================================================
# 7. PEMAIN
# =====================================================================
class Player:
    def __init__(self, name, color):
        self.name, self.color = name, color
        self.pos = 1
        self.px, self.py = 0.0, 0.0
        self.hop = 0.0


# =====================================================================
# 8. PAPAN
# =====================================================================
class Board:
    def __init__(self):
        self.surf = pygame.Surface((BOARD_PX, BOARD_PX))
        self._render()

    def _render(self):
        s = self.surf
        for n in range(1, GRID * GRID + 1):
            cx, cy = local_center(n)
            rect = pygame.Rect(cx - CELL // 2, cy - CELL // 2, CELL, CELL)
            col_i, row_i = rect.x // CELL, rect.y // CELL
            color = CELL_PALETTE[(col_i + row_i * 2) % len(CELL_PALETTE)]
            if n == 1:
                color = (105, 240, 174)
            elif n == 100:
                color = (255, 213, 79)
            pygame.draw.rect(s, color, rect)
            pygame.draw.rect(s, WHITE, rect, 2)
            draw_text(s, str(n), 15, shade(color, -0.6), (rect.x + 5, rect.y + 3),
                      anchor="topleft")
            if n == 1:
                draw_text(s, "START", 14, (20, 110, 60), (cx, cy + 16))
            if n == 100:
                draw_text(s, "FINISH", 14, (150, 90, 0), (cx, cy + 16))
        for src, dst in LADDERS.items():
            draw_ladder(s, local_center(src), local_center(dst))
        for i, (head, tail) in enumerate(SNAKES.items()):
            draw_snake(s, local_center(tail), local_center(head),
                       SNAKE_COLORS[i % len(SNAKE_COLORS)], seed=i * 1.7)


# =====================================================================
# 9. LAYAR: MENU UTAMA
# =====================================================================
class MenuScreen:
    def __init__(self, app):
        self.app = app
        self.t = 0.0
        self.sub_view = None
        self.chosen_subject = "Matematika"

        self.setting_sound = True
        self.setting_music = True
        self.setting_speed = "Normal"
        self.setting_theme = "Klasik"

        cx = WIN_W // 2
        w_main, h = 440, 48
        w_sub, gap = 212, 16

        self.btn_mulai = Button((cx - w_main // 2, 180, w_main, h), "MULAI BERMAIN", (46, 204, 113), size=24)

        left_x = cx - w_sub - gap // 2
        right_x = cx + gap // 2

        self.btn_cara = Button((left_x, 240, w_sub, h), "CARA BERMAIN", (155, 89, 182), size=19)
        self.btn_statistik = Button((right_x, 240, w_sub, h), "STATISTIK", (52, 152, 219), size=19)
        self.btn_riwayat = Button((left_x, 300, w_sub, h), "RIWAYAT", (22, 160, 133), size=19)
        self.btn_pencapaian = Button((right_x, 300, w_sub, h), "PENCAPAIAN", (155, 89, 182), size=19)
        self.btn_leaderboard = Button((cx - w_main // 2, 360, w_main, h), "LEADERBOARD (SKOR)", (243, 156, 18), size=22)
        self.btn_pengaturan = Button((cx - w_main // 2, 420, w_main, h), "PENGATURAN", (52, 152, 219), size=22)
        self.btn_keluar = Button((cx - 110, 488, 220, h), "KELUAR", (231, 76, 60), size=22)

        self.btn_back = Button((cx - 100, 610, 200, 46), "KEMBALI", (120, 130, 160), size=20)

        self.btn_set_sound = Button((cx + 40, 220, 160, 42), "ON", (46, 204, 113), size=18)
        self.btn_set_music = Button((cx + 40, 280, 160, 42), "ON", (46, 204, 113), size=18)
        self.btn_set_speed = Button((cx + 40, 340, 160, 42), "Normal", (52, 152, 219), size=18)
        self.btn_set_theme = Button((cx + 40, 400, 160, 42), "Klasik", (155, 89, 182), size=18)

        # Tombol Pilih Materi Pelajaran
        self.btn_matematika = Button((cx - 210, 230, 420, 56), "MATEMATIKA", (52, 152, 219), size=24)
        self.btn_pjok = Button((cx - 210, 296, 420, 56), "PJOK (OLAHRAGA)", (46, 204, 113), size=24)
        self.btn_sejarah = Button((cx - 210, 362, 420, 56), "SEJARAH INDONESIA", (230, 126, 34), size=24)
        self.btn_campuran = Button((cx - 210, 428, 420, 56), "CAMPURAN (SEMUA MATERI)", (155, 89, 182), size=22)
        self.btn_back_subject = Button((cx - 100, 500, 200, 46), "KEMBALI", (120, 130, 160), size=20)

        self.diff_buttons = {}
        y_diff = 240
        for name, cfg in DIFFICULTY.items():
            self.diff_buttons[name] = Button((cx - 210, y_diff, 420, 56), name.upper(),
                                             cfg["color"], size=26)
            y_diff += 70
        self.btn_back_diff = Button((cx - 100, y_diff + 10, 200, 46), "KEMBALI", (120, 130, 160), size=20)

        self.deco = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        draw_snake(self.deco, (150, 330), (110, 680), (39, 174, 96), scale=1.7, seed=0.5)
        draw_snake(self.deco, (WIN_W - 130, 360), (WIN_W - 190, 690), (233, 30, 99),
                   scale=1.5, seed=2.0)

    def handle_event(self, e):
        if self.sub_view == "subject_select":
            if self.btn_matematika.clicked(e):
                self.chosen_subject = "Matematika"
                self.sub_view = "diff"
            elif self.btn_pjok.clicked(e):
                self.chosen_subject = "PJOK"
                self.sub_view = "diff"
            elif self.btn_sejarah.clicked(e):
                self.chosen_subject = "Sejarah"
                self.sub_view = "diff"
            elif self.btn_campuran.clicked(e):
                self.chosen_subject = "Campuran"
                self.sub_view = "diff"
            elif self.btn_back_subject.clicked(e):
                self.sub_view = None
            return

        if self.sub_view == "diff":
            for name, b in self.diff_buttons.items():
                if b.clicked(e):
                    self.app.show_setup(name, self.chosen_subject)
            if self.btn_back_diff.clicked(e):
                self.sub_view = "subject_select"
            return

        if self.sub_view == "pengaturan":
            if self.btn_set_sound.clicked(e):
                self.setting_sound = not self.setting_sound
                self.btn_set_sound.text = "ON" if self.setting_sound else "OFF"
                self.btn_set_sound.color = (46, 204, 113) if self.setting_sound else (231, 76, 60)
            elif self.btn_set_music.clicked(e):
                self.setting_music = not self.setting_music
                self.btn_set_music.text = "ON" if self.setting_music else "OFF"
                self.btn_set_music.color = (46, 204, 113) if self.setting_music else (231, 76, 60)
            elif self.btn_set_speed.clicked(e):
                speeds = ["Lambat", "Normal", "Cepat"]
                idx = (speeds.index(self.setting_speed) + 1) % len(speeds)
                self.setting_speed = speeds[idx]
                self.btn_set_speed.text = self.setting_speed
            elif self.btn_set_theme.clicked(e):
                themes = ["Klasik", "Neon", "Pastel"]
                idx = (themes.index(self.setting_theme) + 1) % len(themes)
                self.setting_theme = themes[idx]
                self.btn_set_theme.text = self.setting_theme

            if self.btn_back.clicked(e):
                self.sub_view = None
            return

        if self.sub_view is not None:
            if self.btn_back.clicked(e):
                self.sub_view = None
            return

        if self.btn_mulai.clicked(e):
            self.sub_view = "subject_select"
        elif self.btn_cara.clicked(e):
            self.sub_view = "cara"
        elif self.btn_statistik.clicked(e):
            self.sub_view = "statistik"
        elif self.btn_riwayat.clicked(e):
            self.sub_view = "riwayat"
        elif self.btn_pencapaian.clicked(e):
            self.sub_view = "pencapaian"
        elif self.btn_leaderboard.clicked(e):
            self.sub_view = "leaderboard"
        elif self.btn_pengaturan.clicked(e):
            self.sub_view = "pengaturan"
        elif self.btn_keluar.clicked(e):
            self.app.quit()

    def update(self, dt):
        self.t += dt
        mouse = mouse_pos()
        if self.sub_view == "subject_select":
            self.btn_matematika.update(mouse, dt)
            self.btn_pjok.update(mouse, dt)
            self.btn_sejarah.update(mouse, dt)
            self.btn_campuran.update(mouse, dt)
            self.btn_back_subject.update(mouse, dt)
        elif self.sub_view == "diff":
            for b in self.diff_buttons.values():
                b.update(mouse, dt)
            self.btn_back_diff.update(mouse, dt)
        elif self.sub_view == "pengaturan":
            self.btn_set_sound.update(mouse, dt)
            self.btn_set_music.update(mouse, dt)
            self.btn_set_speed.update(mouse, dt)
            self.btn_set_theme.update(mouse, dt)
            self.btn_back.update(mouse, dt)
        elif self.sub_view is not None:
            self.btn_back.update(mouse, dt)
        else:
            for b in [self.btn_mulai, self.btn_cara, self.btn_statistik,
                      self.btn_riwayat, self.btn_pencapaian, self.btn_leaderboard,
                      self.btn_pengaturan, self.btn_keluar]:
                b.update(mouse, dt)

    def draw(self, surf):
        surf.blit(self.deco, (0, 0))

        draw_text(surf, "SMART LADDER", 48, WHITE, (WIN_W // 2, 75), shadow=(40, 30, 90))

        if self.sub_view == "subject_select":
            draw_text(surf, "PILIH MATERI PELAJARAN", 38, WHITE, (WIN_W // 2, 160), shadow=(60, 40, 120))
            self.btn_matematika.draw(surf)
            self.btn_pjok.draw(surf)
            self.btn_sejarah.draw(surf)
            self.btn_campuran.draw(surf)
            self.btn_back_subject.draw(surf)

        elif self.sub_view == "diff":
            subj_label = "SEJARAH INDONESIA" if self.chosen_subject == "Sejarah" else self.chosen_subject.upper()
            draw_text(surf, f"PILIH KESULITAN ({subj_label})", 34, WHITE, (WIN_W // 2, 160), shadow=(60, 40, 120))
            for name, b in self.diff_buttons.items():
                b.draw(surf)
                draw_text(surf, DIFFICULTY[name]["desc"], 16, WHITE,
                          (WIN_W // 2, b.rect.bottom + 8), bold=False, shadow=(60, 40, 120))
            self.btn_back_diff.draw(surf)

        elif self.sub_view == "cara":
            card = pygame.Rect(WIN_W // 2 - 350, 110, 700, 480)
            draw_card(surf, card, (155, 89, 182), "CARA BERMAIN")
            text_lines = [
                "1. Pilih Materi: Pilih Matematika, PJOK, Sejarah, atau Campuran.",
                "2. Giliran Pemain: Lempar dadu untuk menentukan langkah bidak.",
                "3. Kuis Interaktif: Jawab soal sesuai materi yang dipilih.",
                "4. Tangga & Ular: Injak tangga untuk naik, hindari kepala ular agar aman.",
                "5. Menang: Capai tepat kotak 100 untuk menjadi juara!"
            ]
            for i, line in enumerate(text_lines):
                draw_text(surf, line, 19, DARK, (card.x + 30, card.y + 100 + i * 46), anchor="topleft", bold=False)
            self.btn_back.draw(surf)

        elif self.sub_view == "statistik":
            card = pygame.Rect(WIN_W // 2 - 350, 110, 700, 480)
            draw_card(surf, card, (52, 152, 219), "STATISTIK PERMAINAN")
            st = self.app.stats
            tot = st["correct"] + st["wrong"]
            acc = int((st["correct"] / tot * 100) if tot > 0 else 0)
            stats = [
                f"Total Permainan Selesai : {st['games']}",
                f"Total Jawaban Benar     : {st['correct']}",
                f"Total Jawaban Salah     : {st['wrong']}",
                f"Akurasi Ketepatan Soal  : {acc}%"
            ]
            for i, line in enumerate(stats):
                draw_text(surf, line, 22, DARK, (card.x + 50, card.y + 130 + i * 60), anchor="topleft")
            self.btn_back.draw(surf)

        elif self.sub_view == "riwayat":
            card = pygame.Rect(WIN_W // 2 - 350, 110, 700, 480)
            draw_card(surf, card, (22, 160, 133), "RIWAYAT PERTANDINGAN")
            hist = self.app.history[-5:]
            if hist:
                for i, h in enumerate(hist):
                    draw_text(surf, h, 20, DARK, (card.x + 40, card.y + 110 + i * 45), anchor="topleft", bold=False)
            else:
                draw_text(surf, "Belum ada riwayat permainan tersimpan.", 22, GRAY, (card.centerx, card.y + 220))
            self.btn_back.draw(surf)

        elif self.sub_view == "pencapaian":
            card = pygame.Rect(WIN_W // 2 - 350, 110, 700, 480)
            draw_card(surf, card, (155, 89, 182), "PENCAPAIAN (ACHIEVEMENTS)")
            st = self.app.stats
            p1 = "🏆 [TERCAPAI]" if st["games"] >= 1 else "🔒 [BELUM]"
            p2 = "🏆 [TERCAPAI]" if st["correct"] >= 5 else "🔒 [BELUM]"
            achievements = [
                f"{p1}  Juara Perdana - Selesaikan 1x permainan ular tangga.",
                f"{p2}  Master Kuis - Jawab minimal 5 soal dengan benar.",
                "🔒  Sejarawan Muda - Selesaikan permainan materi Sejarah Indonesia."
            ]
            for i, line in enumerate(achievements):
                draw_text(surf, line, 18, DARK, (card.x + 40, card.y + 130 + i * 65), anchor="topleft", bold=False)
            self.btn_back.draw(surf)

        elif self.sub_view == "leaderboard":
            card = pygame.Rect(WIN_W // 2 - 380, 100, 760, 500)
            draw_card(surf, card, (243, 156, 18), "LEADERBOARD - PEMAIN TERBAIK")

            hx, hy = card.x + 40, card.y + 90
            draw_text(surf, "Peringkat", 18, GRAY, (hx + 40, hy), anchor="midleft")
            draw_text(surf, "Nama Pemain", 18, GRAY, (hx + 200, hy), anchor="midleft")
            draw_text(surf, "Materi", 18, GRAY, (hx + 400, hy), anchor="midleft")
            draw_text(surf, "Kesulitan", 18, GRAY, (hx + 540, hy), anchor="midleft")
            pygame.draw.line(surf, (210, 215, 230), (hx, hy + 20), (card.right - 40, hy + 20), 2)

            sorted_lb = sorted(GLOBAL_LEADERBOARD, key=lambda x: x["score"], reverse=True)
            for idx, entry in enumerate(sorted_lb[:5]):
                row_y = hy + 45 + idx * 55
                row_rect = pygame.Rect(hx, row_y - 20, card.w - 80, 46)
                bg_col = (255, 248, 220) if idx == 0 else ((240, 244, 250) if idx % 2 == 0 else WHITE)
                pygame.draw.rect(surf, bg_col, row_rect, border_radius=10)

                medal = ["🥇", "🥈", "🥉", "4.", "5."][idx]
                draw_text(surf, f"{medal} #{idx+1}", 20, DARK, (hx + 40, row_y), anchor="midleft")
                draw_text(surf, entry["name"], 20, DARK, (hx + 200, row_y), anchor="midleft")
                draw_text(surf, entry.get("subject", "Matematika"), 16, (52, 152, 219), (hx + 400, row_y), anchor="midleft")
                draw_text(surf, entry["diff"], 18, (88, 101, 242), (hx + 540, row_y), anchor="midleft")

            self.btn_back.draw(surf)

        elif self.sub_view == "pengaturan":
            card = pygame.Rect(WIN_W // 2 - 350, 110, 700, 480)
            draw_card(surf, card, (52, 152, 219), "PENGATURAN PERMAINAN")

            labels = [
                "Efek Suara",
                "Musik Latar",
                "Kecepatan Animasi",
                "Tema Papan"
            ]
            for i, lbl in enumerate(labels):
                draw_text(surf, lbl, 22, DARK, (card.x + 60, card.y + 115 + i * 60), anchor="midleft")

            self.btn_set_sound.draw(surf)
            self.btn_set_music.draw(surf)
            self.btn_set_speed.draw(surf)
            self.btn_set_theme.draw(surf)

            draw_text(surf, "Tekan F11 kapan saja untuk mengaktifkan Mode Layar Penuh", 16, GRAY, (card.centerx, card.y + 375))
            self.btn_back.draw(surf)

        else:
            self.btn_mulai.draw(surf)
            self.btn_cara.draw(surf)
            self.btn_statistik.draw(surf)
            self.btn_riwayat.draw(surf)
            self.btn_pencapaian.draw(surf)
            self.btn_leaderboard.draw(surf)
            self.btn_pengaturan.draw(surf)
            self.btn_keluar.draw(surf)

            draw_text(surf, f"Permainan selesai: {self.app.stats['games']}    Versi 1.1", 18, WHITE,
                      (WIN_W // 2, 555), bold=False, shadow=(60, 40, 120))


# =====================================================================
# 10. LAYAR: INPUT PEMAIN
# =====================================================================
class SetupScreen:
    def __init__(self, app, difficulty, subject):
        self.app, self.diff, self.subject = app, difficulty, subject
        self.mode = 2
        self.names = [f"Pemain {i + 1}" for i in range(4)]
        self.color_indices = [i % len(PLAYER_COLORS) for i in range(4)]
        self.focus = -1
        self.t = 0.0

        self.panel = pygame.Rect(50, 135, 990, 575)
        self.minus_rect = pygame.Rect(335, 163, 46, 44)
        self.count_rect = pygame.Rect(392, 163, 88, 42)
        self.plus_rect = pygame.Rect(490, 163, 46, 44)
        self.back_btn = Button((86, 641, 160, 50), "KEMBALI", (63, 91, 132), size=22)
        self.start_btn = Button((736, 641, 270, 50), "MULAI PERMAINAN", (39, 196, 112), size=21)

    @property
    def human_count(self):
        return self.mode

    def card_rect(self, i):
        if self.mode == 4:
            w, h, gap_x, gap_y = 300, 185, 22, 16
            total_w = w * 2 + gap_x
            x0 = (WIN_W - total_w) // 2
            return pygame.Rect(x0 + (i % 2) * (w + gap_x), 228 + (i // 2) * (h + gap_y), w, h)
        w, h, gap = 214, 345, 24
        total_w = self.mode * w + (self.mode - 1) * gap
        x0 = (WIN_W - total_w) // 2
        return pygame.Rect(x0 + i * (w + gap), 241, w, h)

    def name_rect(self, i):
        r = self.card_rect(i)
        if self.mode == 4:
            return pygame.Rect(r.x + 18, r.y + 88, r.w - 36, 38)
        return pygame.Rect(r.x + 19, r.y + 165, r.w - 38, 40)

    def start(self):
        players = []
        for i in range(self.human_count):
            name = self.names[i].strip() or f"Pemain {i + 1}"
            color = PLAYER_COLORS[self.color_indices[i]]
            players.append(Player(name, color))
        self.app.start_game(self.diff, self.subject, players)

    def handle_event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.minus_rect.collidepoint(e.pos):
                self.mode = max(1, self.mode - 1)
                self.focus = min(self.focus, self.mode - 1) if self.focus >= 0 else -1
                return
            if self.plus_rect.collidepoint(e.pos):
                self.mode = min(4, self.mode + 1)
                return
            if self.back_btn.clicked(e):
                self.app.show_menu()
                return
            if self.start_btn.clicked(e):
                self.start()
                return
            self.focus = -1
            for i in range(self.human_count):
                r = self.card_rect(i)
                if self.name_rect(i).collidepoint(e.pos):
                    self.focus = i
                    return
                if self.mode == 4:
                    left = pygame.Rect(r.x + 85, r.y + 137, 48, 38)
                    right = pygame.Rect(r.x + 167, r.y + 137, 48, 38)
                else:
                    left = pygame.Rect(r.centerx - 62, r.y + 245, 54, 42)
                    right = pygame.Rect(r.centerx + 8, r.y + 245, 54, 42)
                if left.collidepoint(e.pos):
                    self.color_indices[i] = (self.color_indices[i] - 1) % len(PLAYER_COLORS)
                    return
                if right.collidepoint(e.pos):
                    self.color_indices[i] = (self.color_indices[i] + 1) % len(PLAYER_COLORS)
                    return

        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.app.show_menu()
            elif self.focus >= 0:
                if e.key == pygame.K_TAB:
                    self.focus = (self.focus + 1) % self.human_count
                elif e.key == pygame.K_RETURN:
                    self.focus = -1
                elif e.key == pygame.K_BACKSPACE:
                    self.names[self.focus] = self.names[self.focus][:-1]
                elif e.unicode and e.unicode.isprintable() and len(self.names[self.focus]) < 16:
                    self.names[self.focus] += e.unicode

    def update(self, dt):
        self.t += dt
        mouse = mouse_pos()
        self.back_btn.update(mouse, dt)
        self.start_btn.update(mouse, dt)

    def draw_player_card(self, surf, i):
        r = self.card_rect(i)
        color = PLAYER_COLORS[self.color_indices[i]]
        compact = self.mode == 4
        draw_shadow_rect(surf, r, 20, (0, 6), 45)
        pygame.draw.rect(surf, (247, 249, 253), r, border_radius=20)
        pygame.draw.rect(surf, color, r, 2 if self.focus != i else 3, border_radius=20)

        if compact:
            avatar_center = (r.x + 48, r.y + 48)
            pygame.draw.circle(surf, color, avatar_center, 29)
            draw_cone(surf, avatar_center[0], avatar_center[1] + 13, color, h=29, w=20, shadow=False)
            draw_text(surf, f"PEMAIN {i + 1}", 19, DARK, (r.x + 95, r.y + 34), anchor="midleft")
            nr = self.name_rect(i)
            pygame.draw.rect(surf, (232, 235, 243), nr, border_radius=11)
            pygame.draw.rect(surf, color if self.focus == i else (220, 224, 235), nr,
                             2 if self.focus == i else 1, border_radius=11)
            name = fit_text(self.names[i], 20, nr.w - 16)
            draw_text(surf, name, 20, DARK, (nr.centerx, nr.centery))
            left = pygame.Rect(r.x + 85, r.y + 137, 48, 38)
            right = pygame.Rect(r.x + 167, r.y + 137, 48, 38)
            for rect, label in ((left, "<"), (right, ">")):
                pygame.draw.rect(surf, (38, 103, 170), rect.move(0, 4), border_radius=11)
                pygame.draw.rect(surf, (43, 111, 181), rect, border_radius=11)
                draw_text(surf, label, 24, WHITE, rect.center)
        else:
            avatar_center = (r.centerx, r.y + 68)
            pygame.draw.circle(surf, color, avatar_center, 38)
            draw_cone(surf, avatar_center[0], avatar_center[1] + 20, color, h=39, w=27, shadow=False)
            draw_text(surf, f"PEMAIN {i + 1}", 17, DARK, (r.centerx, r.y + 137))
            nr = self.name_rect(i)
            pygame.draw.rect(surf, (232, 235, 243), nr, border_radius=11)
            pygame.draw.rect(surf, color if self.focus == i else (220, 224, 235), nr,
                             2 if self.focus == i else 1, border_radius=11)
            name = fit_text(self.names[i], 18, nr.w - 14)
            draw_text(surf, name, 18, DARK, (nr.centerx, nr.centery))
            draw_text(surf, "Klik kolom nama untuk edit", 11, (155, 164, 185),
                      (r.centerx, r.y + 222), bold=False)
            left = pygame.Rect(r.centerx - 62, r.y + 245, 54, 42)
            right = pygame.Rect(r.centerx + 8, r.y + 245, 54, 42)
            for rect, label in ((left, "<"), (right, ">")):
                pygame.draw.rect(surf, (38, 103, 170), rect.move(0, 4), border_radius=11)
                pygame.draw.rect(surf, (43, 111, 181), rect, border_radius=11)
                draw_text(surf, label, 24, WHITE, rect.center)
            draw_text(surf, ["MERAH", "BIRU", "HIJAU", "UNGU"][self.color_indices[i]],
                      14, color, (r.centerx, r.y + 308))

        if self.focus == i and int(self.t * 2) % 2 == 0:
            nr = self.name_rect(i)
            font = get_font(18 if not compact else 20)
            text_w = font.size(self.names[i])[0]
            cursor_x = min(nr.right - 10, nr.centerx + text_w // 2 + 2)
            pygame.draw.line(surf, DARK, (cursor_x, nr.y + 9), (cursor_x, nr.bottom - 9), 2)

    def draw(self, surf):
        subj_label = "SEJARAH INDONESIA" if self.subject == "Sejarah" else self.subject.upper()
        draw_text(surf, f"PENGATURAN PEMAIN ({subj_label})", 32, DARK, (51, 69), anchor="topleft")
        draw_text(surf, "Pilih jumlah pemain, nama, dan avatar", 16, (64, 91, 125),
                  (52, 108), anchor="topleft", bold=False)

        draw_shadow_rect(surf, self.panel, 26, (0, 7), 65)
        pygame.draw.rect(surf, (241, 244, 250), self.panel, border_radius=26)
        draw_text(surf, "JUMLAH PEMAIN", 23, DARK, (90, 185), anchor="midleft")

        pygame.draw.rect(surf, (140, 151, 169), self.minus_rect.move(0, 4), border_radius=13)
        pygame.draw.rect(surf, (145, 156, 174), self.minus_rect, border_radius=13)
        draw_text(surf, "-", 27, WHITE, self.minus_rect.center)
        pygame.draw.rect(surf, WHITE, self.count_rect, border_radius=13)
        pygame.draw.rect(surf, (195, 204, 222), self.count_rect, 2, border_radius=13)
        draw_text(surf, str(self.mode), 23, DARK, self.count_rect.center)
        pygame.draw.rect(surf, (25, 166, 91), self.plus_rect.move(0, 4), border_radius=13)
        pygame.draw.rect(surf, (39, 196, 112), self.plus_rect, border_radius=13)
        draw_text(surf, "+", 27, WHITE, self.plus_rect.center)

        for i in range(self.human_count):
            self.draw_player_card(surf, i)

        draw_text(surf, "Nama unik, maksimal 16 karakter. Gunakan keyboard untuk mengedit nama terpilih.",
                  12, (157, 166, 185), (312, 698), anchor="midleft", bold=False)
        self.back_btn.draw(surf)
        self.start_btn.draw(surf)


# =====================================================================
# 11. LAYAR: PERMAINAN
# =====================================================================
class GameScreen:
    def __init__(self, app, difficulty, subject, players):
        self.app, self.diff, self.subject, self.players = app, difficulty, subject, players
        self.cfg = DIFFICULTY[difficulty]
        self.board = Board()
        for p in players:
            p.pos = 1
            p.px, p.py = square_center(1)
        self.turn = 0
        self.phase = "wait_roll"
        self.dice = 1
        self.shown_face = 1
        self.roll_t = self.face_t = self.rolled_timer = 0.0
        self.segments, self.seg_t, self.after_move = [], 0.0, None
        self.popup = None
        self.extra = False
        self.log = []
        self.t = 0.0
        self.roll_btn = Button((PANEL_X + 30, PANEL_Y + 460, PANEL_W - 60, 56),
                               "LEMPAR DADU", (255, 112, 67), size=26)
        self.menu_btn = Button((PANEL_X + PANEL_W // 2 - 70, PANEL_Y + 612, 140, 36),
                               "Menu", (120, 130, 160), size=20)
        self.add_log(f"Permainan dimulai ({subject} - {difficulty}).")

    @property
    def current(self):
        return self.players[self.turn]

    def add_log(self, text):
        self.log.append(text)
        self.log = self.log[-6:]

    def start_roll(self):
        self.dice = random.randint(1, 6)
        self.phase = "rolling"
        self.roll_t = self.face_t = 0.0

    def open_question(self):
        p = self.current
        q = generate_question(self.diff, self.subject)
        bad_text = "Jawaban salah/waktu habis. Posisi tetap di tempat."
        self.popup = QuestionPopup(q, p, self.dice, self.cfg["time"],
                                   f"Maju {self.dice} langkah!", bad_text,
                                   self.resolve_answer)
        self.phase = "question"

    def resolve_answer(self, correct, timeout):
        self.popup = None
        p = self.current
        if correct:
            self.app.stats["correct"] += 1
            self.add_log(f"{p.name} benar! Maju {self.dice}.")
            self.extra = (self.dice == 6)
            self.start_move(self.forward_path(p.pos, self.dice), "landed")
        else:
            self.app.stats["wrong"] += 1
            self.extra = False
            self.add_log(f"{p.name} salah" + (" (waktu habis)." if timeout else ". Posisi tetap."))
            self.end_turn()

    @staticmethod
    def forward_path(pos, steps):
        path, cur, d = [], pos, 1
        for i in range(steps):
            cur += d
            if cur == 100 and i < steps - 1:
                d = -1
            path.append(cur)
        return path

    def start_move(self, squares, after, slide=False, wiggle=False):
        p = self.current
        start = (p.px, p.py)
        self.segments = []
        for sq in squares:
            end = square_center(sq)
            if slide:
                dist = math.hypot(end[0] - start[0], end[1] - start[1])
                dur = clamp(dist / 330, 0.8, 1.7)
            else:
                dur = 0.22
            self.segments.append(dict(start=start, end=end, dur=dur, sq=sq,
                                      slide=slide, wiggle=wiggle))
            start = end
        self.seg_t = 0.0
        self.after_move = after
        self.phase = "moving"

    def update_moving(self, dt):
        seg = self.segments[0]
        p = self.current
        self.seg_t += dt
        t = min(1.0, self.seg_t / seg["dur"])
        e = ease_in_out(t) if seg["slide"] else t
        p.px = lerp(seg["start"][0], seg["end"][0], e)
        p.py = lerp(seg["start"][1], seg["end"][1], e)
        if seg["slide"]:
            p.hop = 0
            if seg["wiggle"]:
                p.px += math.sin(t * math.pi * 6) * 12 * (1 - t)
        else:
            p.hop = 4 * 20 * t * (1 - t)
        if t >= 1.0:
            p.pos, p.hop = seg["sq"], 0
            p.px, p.py = seg["end"]
            self.segments.pop(0)
            self.seg_t = 0.0
            if not self.segments:
                self.finish_move()

    def finish_move(self):
        p = self.current
        if p.pos == 100:
            self.win()
        elif self.after_move == "landed" and p.pos in LADDERS:
            self.show_special(True, p.pos, LADDERS[p.pos])
        elif self.after_move == "landed" and p.pos in SNAKES:
            self.show_special(False, p.pos, SNAKES[p.pos])
        else:
            self.end_turn()

    def show_special(self, is_ladder, src, dst):
        p = self.current
        if is_ladder:
            title, accent, icon = "TANGGA!", (46, 204, 113), "up"
            msg = f"Hore! {p.name} menemukan tangga dan naik dari kotak {src} ke {dst}."
        else:
            title, accent, icon = "ULAR!", (231, 76, 60), "down"
            msg = f"Aduh! {p.name} digigit ular dan meluncur dari kotak {src} ke {dst}."
        self.add_log(msg.split("! ", 1)[-1])
        self.phase = "info"
        self.popup = InfoPopup(title, msg, accent,
                               lambda: self.after_special(dst, not is_ladder),
                               icon=icon)

    def after_special(self, dst, wiggle):
        self.popup = None
        self.start_move([dst], "slide_done", slide=True, wiggle=wiggle)

    def end_turn(self):
        if self.extra:
            self.add_log("Dadu 6! Giliran tambahan.")
            self.extra = False
        else:
            self.turn = (self.turn + 1) % len(self.players)
        self.phase = "wait_roll"

    def win(self):
        self.phase = "win"
        self.app.stats["games"] += 1
        self.app.history.append(f"• {self.current.name} menang ({self.subject} - {self.diff})")
        GLOBAL_LEADERBOARD.append({"name": self.current.name, "score": 100, "diff": self.diff, "subject": self.subject})
        self.add_log(f"{self.current.name} menang!")
        self.popup = WinPopup(self.current, self.app.show_menu, self.app.quit)

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.show_menu()
            return
        if self.popup:
            self.popup.handle_event(e)
            return
        if self.menu_btn.clicked(e):
            self.app.show_menu()
            return
        if self.phase == "wait_roll":
            if self.roll_btn.clicked(e) or (e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE):
                self.start_roll()

    def update(self, dt):
        self.t += dt
        mouse = mouse_pos()
        self.roll_btn.enabled = (self.phase == "wait_roll" and self.popup is None)
        self.roll_btn.update(mouse, dt)
        self.menu_btn.update(mouse, dt)
        if self.popup:
            self.popup.update(dt, mouse)
        if self.phase == "rolling":
            self.roll_t += dt
            self.face_t += dt
            if self.face_t > 0.07:
                self.face_t = 0
                self.shown_face = random.randint(1, 6)
            if self.roll_t >= 1.0:
                self.shown_face = self.dice
                self.phase = "rolled"
                self.rolled_timer = 0.7
                self.add_log(f"{self.current.name} melempar dadu: {self.dice}")
        elif self.phase == "rolled":
            self.rolled_timer -= dt
            if self.rolled_timer <= 0:
                self.open_question()
        elif self.phase == "moving":
            self.update_moving(dt)

    def draw_token(self, surf, p, idx):
        ox, oy = TOKEN_OFFSETS[idx % 4]
        ground = p.py + oy + 14
        draw_cone(surf, p.px + ox, ground - p.hop, p.color, ground_y=ground)

    def draw(self, surf):
        frame = pygame.Rect(BOARD_X - 10, BOARD_Y - 10, BOARD_PX + 20, BOARD_PX + 20)
        draw_shadow_rect(surf, frame, 22, (0, 8), 90)
        pygame.draw.rect(surf, WHITE, frame, border_radius=22)
        surf.blit(self.board.surf, (BOARD_X, BOARD_Y))
        if self.phase == "wait_roll":
            cx, cy = square_center(self.current.pos)
            pulse = 3 + 2 * math.sin(self.t * 6)
            r = pygame.Rect(0, 0, CELL - 4, CELL - 4)
            r.center = (cx, cy)
            pygame.draw.rect(surf, self.current.color, r.inflate(pulse, pulse), 4,
                             border_radius=6)
        for i, p in enumerate(self.players):
            if i != self.turn:
                self.draw_token(surf, p, i)
        self.draw_token(surf, self.current, self.turn)
        self.draw_panel(surf)
        if self.popup:
            self.popup.draw(surf)

    def draw_panel(self, surf):
        panel = pygame.Rect(PANEL_X, PANEL_Y, PANEL_W, PANEL_H)
        draw_shadow_rect(surf, panel, 26, (0, 8), 80)
        pygame.draw.rect(surf, (255, 255, 255), panel, border_radius=26)
        draw_text(surf, "ULAR TANGGA", 34, DARK, (panel.centerx, PANEL_Y + 34))
        chip = pygame.Rect(panel.centerx - 95, PANEL_Y + 56, 190, 30)
        pygame.draw.rect(surf, self.cfg["color"], chip, border_radius=15)
        draw_text(surf, f"{self.subject} ({self.diff})", 16, WHITE, chip.center)
        for i, p in enumerate(self.players):
            row = pygame.Rect(panel.x + 20, PANEL_Y + 98 + i * 54, PANEL_W - 40, 48)
            is_cur = (i == self.turn)
            pygame.draw.rect(surf, shade(p.color, 0.8) if is_cur else (241, 243, 252),
                             row, border_radius=14)
            if is_cur:
                pygame.draw.rect(surf, p.color, row, 3, border_radius=14)
            draw_cone(surf, row.x + 26, row.centery + 15, p.color, h=28, w=19,
                      shadow=False)
            draw_text(surf, fit_text(p.name, 21, 150), 21, DARK,
                      (row.x + 50, row.centery), anchor="midleft")
            draw_text(surf, f"Kotak {p.pos}", 19, GRAY, (row.right - 14, row.centery),
                      anchor="midright")
        cur = self.current
        label = f"Giliran: {cur.name}"
        draw_text(surf, label, 24, cur.color, (panel.centerx, PANEL_Y + 340))
        jitter = (0, 0)
        if self.phase == "rolling":
            jitter = (random.randint(-5, 5), random.randint(-5, 5))
        draw_dice(surf, (panel.centerx, PANEL_Y + 404), 90, self.shown_face, jitter)
        self.roll_btn.text = "LEMPAR DADU" if self.phase == "wait_roll" else "Tunggu..."
        self.roll_btn.draw(surf)
        recent = self.log[-3:]
        for i, line in enumerate(recent):
            fade = 0.55 * (len(recent) - 1 - i) / 2
            draw_text(surf, fit_text(line, 17, PANEL_W - 48, False), 17, shade(DARK, fade), (panel.x + 24, PANEL_Y + 532 + i * 24),
                      anchor="topleft", bold=False)
        self.menu_btn.draw(surf)


# =====================================================================
# 12. APLIKASI UTAMA
# =====================================================================
class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Smart Ladder - Ular Tangga Edukasi")
        info = pygame.display.Info()
        dw, dh = info.current_w, info.current_h
        if dw <= 0 or dh <= 0:
            dw, dh = 1280, 800
        scale = FORCE_SCALE or min(1.0, dw * 0.92 / WIN_W, dh * 0.85 / WIN_H)
        size = (max(480, int(WIN_W * scale)), max(315, int(WIN_H * scale)))
        pygame.display.set_mode(size, pygame.RESIZABLE)
        self.screen = pygame.Surface((WIN_W, WIN_H))
        self.clock = pygame.time.Clock()
        self.bg = Background()
        self.stats = {"games": 0, "correct": 0, "wrong": 0}
        self.history = []
        self.scene = MenuScreen(self)

    def show_menu(self):
        self.scene = MenuScreen(self)

    def show_setup(self, difficulty, subject):
        self.scene = SetupScreen(self, difficulty, subject)

    def start_game(self, difficulty, subject, players):
        self.scene = GameScreen(self, difficulty, subject, players)

    def quit(self):
        pygame.quit()
        sys.exit()

    def present(self):
        win = pygame.display.get_surface()
        ww, wh = win.get_size()
        s = min(ww / WIN_W, wh / WIN_H)
        nw, nh = max(1, int(WIN_W * s)), max(1, int(WIN_H * s))
        ox, oy = (ww - nw) // 2, (wh - nh) // 2
        VIEW.update(scale=s, ox=ox, oy=oy)
        win.fill((20, 20, 40))
        if (nw, nh) == (WIN_W, WIN_H):
            win.blit(self.screen, (ox, oy))
        else:
            win.blit(pygame.transform.smoothscale(self.screen, (nw, nh)), (ox, oy))
        pygame.display.flip()

    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.quit()
                if e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                    continue
                if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP,
                              pygame.MOUSEMOTION):
                    d = dict(e.dict)
                    d["pos"] = to_canvas(e.pos)
                    e = pygame.event.Event(e.type, d)
                self.scene.handle_event(e)
            self.bg.update(dt)
            self.scene.update(dt)
            self.bg.draw(self.screen)
            self.scene.draw(self.screen)
            self.present()


if __name__ == "__main__":
    App().run()