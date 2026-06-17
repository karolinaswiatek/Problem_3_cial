import pygame
import math
import random

pygame.init()

WIDTH, HEIGHT = 1100, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Problem Trzech Ciał")
clock = pygame.time.Clock()

# ── Stałe ──────────────────────────────────────────────────────────────────────
G = 3
dt = 0.2
SOFTENING = 200
TRAIL_LEN = 120
PANEL_W = 220

# ── Kamera ─────────────────────────────────────────────────────────────────────
cam_x, cam_y = 0.0, 0.0
cam_zoom = 1.0
cam_dragging = False
cam_drag_start = (0, 0)
cam_drag_origin = (0.0, 0.0)

def world_to_screen(wx, wy):
    sx = (wx - cam_x) * cam_zoom + WIDTH / 2
    sy = (wy - cam_y) * cam_zoom + HEIGHT / 2
    return int(sx), int(sy)

def screen_to_world(sx, sy):
    wx = (sx - WIDTH / 2) / cam_zoom + cam_x
    wy = (sy - HEIGHT / 2) / cam_zoom + cam_y
    return wx, wy

# ── Klasa ciała ────────────────────────────────────────────────────────────────
class Body:
    def __init__(self, x, y, mass, vx=0.0, vy=0.0, color=(255, 255, 255)):
        self.x = x
        self.y = y
        self.mass = mass
        self.vx = vx
        self.vy = vy
        self.color = color
        self.trail = []
        self.alive = True
        self.radius = max(4, int(mass ** 0.45))

    def update(self, bodies):
        if not self.alive:
            return
        fx, fy = 0.0, 0.0
        for other in bodies:
            if other is self or not other.alive:
                continue
            dx = other.x - self.x
            dy = other.y - self.y
            dist2 = dx * dx + dy * dy + SOFTENING
            dist = math.sqrt(dist2)
            force = G * self.mass * other.mass / dist2
            fx += force * dx / dist
            fy += force * dy / dist

        ax = fx / self.mass
        ay = fy / self.mass
        self.vx += ax * dt
        self.vy += ay * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        self.trail.append((self.x, self.y))
        if len(self.trail) > TRAIL_LEN:
            self.trail.pop(0)

    def draw(self, surface):
        if not self.alive:
            return

        # ślad – jedna linia, jeden kolor, bez gradientu
        if len(self.trail) > 1:
            pts = [world_to_screen(px, py) for px, py in self.trail]
            pygame.draw.lines(surface, self.color, False, pts, 1)

        # ciało – zwykłe kółko, bez blasku
        sx, sy = world_to_screen(self.x, self.y)
        r = max(3, int(self.radius * cam_zoom))
        pygame.draw.circle(surface, self.color, (sx, sy), r)

# (kolizje wyłączone – ciała przenikają się nawzajem)


# ── Presety ────────────────────────────────────────────────────────────────────
def preset_figure8():
    sv = 1.2247
    sp = 100
    p1x, p1y = 0.97000436, -0.24308753
    v3x, v3y = -0.93240737, -0.86473146
    v1x, v1y = -v3x / 2, -v3y / 2
    colors = [(255, 100, 80), (80, 200, 255), (160, 255, 100)]
    return [
        Body( p1x*sp,  p1y*sp, 50, v1x*sv, v1y*sv, colors[0]),
        Body(-p1x*sp, -p1y*sp, 50, v1x*sv, v1y*sv, colors[1]),
        Body(0,        0,      50, v3x*sv, v3y*sv, colors[2]),
    ]

def preset_stable_orbit():
    M = 500
    r1, r2 = 150, 280
    v1 =  math.sqrt(G * M / r1)   # ~3.873
    v2 = -math.sqrt(G * M / r2)   # ~2.315
    return [
        Body(   0,  0, M, 0,  0,  (255, 220,  50)),
        Body( r1,   0, 3, 0, v1,  (100, 180, 255)),
        Body(-r2,   0, 3, 0, v2,  (255, 140,  80)),
    ]

def preset_binary():
    sep = 120
    M_bin = 200
    v_bin = math.sqrt(G * M_bin / (2 * sep))   # ~1.732
    r_pl = 400
    v_pl = math.sqrt(G * 2 * M_bin / r_pl)     # ~1.732
    return [
        Body(-sep/2,    0, M_bin, 0,  v_bin, (255, 180,  60)),
        Body( sep/2,    0, M_bin, 0, -v_bin, (255,  80,  80)),
        Body(0,      -r_pl,    5, v_pl,   0, (120, 220, 255)),
    ]

def preset_random():
    colors = [(255, 100, 100), (100, 255, 100), (100, 100, 255)]
    return [Body(random.uniform(-180, 180), random.uniform(-130, 130),
                 random.uniform(40, 80), random.uniform(-1.2, 1.2),
                 random.uniform(-1.2, 1.2), col) for col in colors]

PRESETS = [
    ("Cyfra 8",         preset_figure8),
    ("Stabilna orbita", preset_stable_orbit),
    ("Gwiazdy binarne", preset_binary),
    ("Losowe",          preset_random),
]

# ── Stan globalny ──────────────────────────────────────────────────────────────
bodies = preset_figure8()
paused = False
current_mass = 50
dragging_body = False
drag_start = None
selected_preset = 0

font_big   = pygame.font.SysFont("consolas", 17, bold=True)
font_med   = pygame.font.SysFont("consolas", 14)
font_small = pygame.font.SysFont("consolas", 12)

# ── Przyciski ──────────────────────────────────────────────────────────────────
class Button:
    def __init__(self, x, y, w, h, label, color=(60, 70, 90)):
        self.rect = pygame.Rect(x, y, w, h)
        self.label = label
        self.color = color
        self.hover = False

    def draw(self, surface):
        c = tuple(min(255, ch + 30) for ch in self.color) if self.hover else self.color
        pygame.draw.rect(surface, c, self.rect, border_radius=6)
        pygame.draw.rect(surface, (120, 140, 180), self.rect, 1, border_radius=6)
        txt = font_med.render(self.label, True, (220, 230, 255))
        surface.blit(txt, txt.get_rect(center=self.rect.center))

    def check(self, pos):
        self.hover = self.rect.collidepoint(pos)

    def clicked(self, pos):
        return self.rect.collidepoint(pos)

PX = WIDTH - PANEL_W + 10
btn_pause  = Button(PX, 10,  200, 32, "  Pauza / Wznów")
btn_reset  = Button(PX, 50,  200, 32, "  Reset preset")
btn_clear  = Button(PX, 90,  200, 32, "  Wyczyść wszystko")
btn_center = Button(PX, 130, 200, 32, "  Centruj kamerę")
preset_buttons = [Button(PX, 185 + i * 38, 200, 32, PRESETS[i][0]) for i in range(len(PRESETS))]
all_buttons = [btn_pause, btn_reset, btn_clear, btn_center] + preset_buttons

# ── Pętla główna ───────────────────────────────────────────────────────────────
running = True
while running:
    mx, my = pygame.mouse.get_pos()
    in_sim = mx < WIDTH - PANEL_W

    for btn in all_buttons:
        btn.check((mx, my))

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                paused = not paused
            elif event.key == pygame.K_r:
                bodies = PRESETS[selected_preset][1]()
            elif event.key == pygame.K_c:
                cam_x, cam_y = 0.0, 0.0
            elif event.key == pygame.K_DELETE or event.key == pygame.K_BACKSPACE:
                bodies.clear()

        # kółko myszy – TYLKO masa (zawsze)
        elif event.type == pygame.MOUSEWHEEL:
            current_mass += event.y * 5
            current_mass = max(5, min(500, current_mass))

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                clicked_btn = False
                if not in_sim:
                    if btn_pause.clicked((mx, my)):
                        paused = not paused; clicked_btn = True
                    elif btn_reset.clicked((mx, my)):
                        bodies = PRESETS[selected_preset][1](); clicked_btn = True
                    elif btn_clear.clicked((mx, my)):
                        bodies.clear(); clicked_btn = True
                    elif btn_center.clicked((mx, my)):
                        cam_x, cam_y = 0.0, 0.0; clicked_btn = True
                    else:
                        for i, pbtn in enumerate(preset_buttons):
                            if pbtn.clicked((mx, my)):
                                selected_preset = i
                                bodies = PRESETS[i][1]()
                                cam_x, cam_y = 0.0, 0.0
                                clicked_btn = True; break
                if not clicked_btn and in_sim:
                    dragging_body = True
                    drag_start = (mx, my)

            elif event.button == 3 and in_sim:
                cam_dragging = True
                cam_drag_start = (mx, my)
                cam_drag_origin = (cam_x, cam_y)

        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1 and dragging_body and drag_start and in_sim:
                end = (mx, my)
                dvx = (drag_start[0] - end[0]) * 0.05 / cam_zoom
                dvy = (drag_start[1] - end[1]) * 0.05 / cam_zoom
                wx, wy = screen_to_world(drag_start[0], drag_start[1])
                color = (random.randint(100, 255), random.randint(100, 255), random.randint(100, 255))
                bodies.append(Body(wx, wy, current_mass, dvx, dvy, color))
                dragging_body = False
                drag_start = None
            elif event.button == 3:
                cam_dragging = False

        elif event.type == pygame.MOUSEMOTION:
            if cam_dragging:
                dx = (mx - cam_drag_start[0]) / cam_zoom
                dy = (my - cam_drag_start[1]) / cam_zoom
                cam_x = cam_drag_origin[0] - dx
                cam_y = cam_drag_origin[1] - dy

    # ── Fizyka (3 kroki na klatkę) ──────────────────────
    if not paused:
        for _ in range(3):
            for body in bodies:
                body.update(bodies)

    # ── Rysowanie ──────────────────────────────────────────────────────────────
    screen.fill((0, 0, 0))

    for body in bodies:
        body.draw(screen)

    # strzałka dodawania
    if dragging_body and drag_start and in_sim:
        pygame.draw.line(screen, (255, 255, 100), drag_start, (mx, my), 1)
        r_prev = max(3, int(current_mass ** 0.45 * cam_zoom))
        pygame.draw.circle(screen, (200, 200, 200), drag_start, r_prev, 1)

    # ── Panel boczny ───────────────────────────────────────────────────────────
    panel_surf = pygame.Surface((PANEL_W, HEIGHT), pygame.SRCALPHA)
    panel_surf.fill((12, 14, 30, 210))
    screen.blit(panel_surf, (WIDTH - PANEL_W, 0))
    pygame.draw.line(screen, (60, 80, 130), (WIDTH - PANEL_W, 0), (WIDTH - PANEL_W, HEIGHT), 1)

    btn_pause.label = "  Wznów" if paused else "  Pauza"
    for btn in all_buttons:
        btn.draw(screen)

    lbl = font_small.render("── PRESETY ──", True, (100, 120, 180))
    screen.blit(lbl, (PX, 168))

    pr = preset_buttons[selected_preset].rect
    pygame.draw.rect(screen, (80, 120, 200), pr, 2, border_radius=6)

    sep_y = 185 + len(PRESETS) * 38 + 8
    pygame.draw.line(screen, (50, 70, 110), (WIDTH - PANEL_W + 5, sep_y), (WIDTH - 5, sep_y))

    y_info = sep_y + 12
    screen.blit(font_med.render("Masa nowego ciala:", True, (160, 180, 220)), (PX, y_info)); y_info += 20
    mass_bar_w = int(current_mass / 500 * 196)
    pygame.draw.rect(screen, (40, 50, 80), (PX, y_info, 196, 10), border_radius=4)
    pygame.draw.rect(screen, (100, 160, 255), (PX, y_info, mass_bar_w, 10), border_radius=4)
    y_info += 16
    screen.blit(font_med.render(f"  {int(current_mass)}  (kolko myszy)", True, (200, 210, 255)), (PX, y_info))
    y_info += 24

    if paused:
        screen.blit(font_big.render("*** PAUZA ***", True, (255, 200, 60)), (PX, y_info))
    y_info += 28

    pygame.draw.line(screen, (50, 70, 110), (WIDTH - PANEL_W + 5, y_info), (WIDTH - 5, y_info)); y_info += 10
    screen.blit(font_big.render("STEROWANIE", True, (140, 160, 220)), (PX, y_info)); y_info += 22
    for line in [
        "LPM+ciagnij  dodaj cialo",
        "PPM+ciagnij  przesun kam.",
        "Kolko myszy  masa",
        "SPACJA       pauza",
        "R            reset",
        "C            centruj",
        "DEL          wyczysc",
    ]:
        screen.blit(font_small.render(line, True, (150, 170, 210)), (PX, y_info))
        y_info += 16

    pygame.display.flip()
    clock.tick(60)

pygame.quit()