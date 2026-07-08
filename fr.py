from PIL import Image, ImageDraw, ImageFont
import os

# ── Dimensions ──────────────────────────────────────────────────────────
W, H = 1400, 580
LABEL_W = 290
ROW_H   = 42
HEADER_H= 60
MARGIN_T= HEADER_H
MARGIN_B= 30
MONTHS  = ['S1','S2','S3','S4','S5','S6','S7','S8','S9','S10','S11','S12']
NM      = len(MONTHS)

# ── Couleurs ─────────────────────────────────────────────────────────────
BG       = (255, 255, 255)
HDR_BG   = (26,  58, 110)   # bleu foncé
HDR_FG   = (255, 255, 255)
ROW_ODD  = (238, 245, 251)
ROW_EVEN = (255, 255, 255)
BAR_MAIN = (37,  99, 168)
BAR_IA   = (33, 115, 70)
BAR_TEST = (180, 83,  9)
BAR_DEP  = (130,  0,  0)
GRID_CLR = (200, 215, 230)
TEXT_CLR = (30,  30,  30)
TITLE_CLR= (26,  58, 110)

# ── Tâches: (label, debut_sem, duree_sem, couleur, phase) ────────────────
TASKS = [
    # Phase 0 — Cadrage
    ("Phase 0 — Cadrage & CDC",        1, 1, BAR_MAIN, 0),
    # Phase 1 — MVP
    ("Authentification & utilisateurs", 2, 2, BAR_MAIN, 1),
    ("Module gestion des cours",        2, 3, BAR_MAIN, 1),
    ("Module gestion des notes",        3, 3, BAR_MAIN, 1),
    ("GED & documents",                 4, 2, BAR_MAIN, 1),
    # Phase 2 — Enrichissement
    ("Ressources & planification",      6, 2, BAR_MAIN, 2),
    ("Qualité & sécurité chantier",     7, 2, BAR_MAIN, 2),
    ("Intégrations ERP / BIM",          7, 3, BAR_MAIN, 2),
    ("Tableaux de bord & reporting",    8, 2, BAR_MAIN, 2),
    # Phase 3 — IA
    ("Prédiction des retards (ML)",     9, 2, BAR_IA,   3),
    ("Détection anomalies budgétaires", 9, 2, BAR_IA,   3),
    ("Assistant conversationnel (LLM)", 10,2, BAR_IA,   3),
    ("Vision par ordinateur (photos)",  10,2, BAR_IA,   3),
    # Phase 4 — Déploiement
    ("Tests de charge & audit sécu.",   11,1, BAR_TEST, 4),
    ("Formation & mise en production",  12,1, BAR_DEP,  4),
]

NT    = len(TASKS)
CHART_H = MARGIN_T + NT * ROW_H + MARGIN_B + 30
img   = Image.new('RGB', (W, CHART_H), BG)
draw  = ImageDraw.Draw(img)

# polices (fallback si pas de TTF)
try:
    fnt_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    fnt_hdr   = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
    fnt_label = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",      11)
    fnt_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",      10)
except:
    fnt_title = fnt_hdr = fnt_label = fnt_small = ImageFont.load_default()

# ── Titre ────────────────────────────────────────────────────────────────
draw.rectangle([0, 0, W, 36], fill=HDR_BG)
draw.text((W//2, 18), "DIAGRAMME DE GANTT — Projet BTP-IA (12 semaines)",
          font=fnt_title, fill=HDR_FG, anchor="mm")

# ── En-tête colonnes mois ────────────────────────────────────────────────
cell_w = (W - LABEL_W) / NM
draw.rectangle([0, 36, W, HEADER_H], fill=(46, 95, 163))
draw.rectangle([0, 36, LABEL_W, HEADER_H], fill=(26, 58, 110))
draw.text((LABEL_W//2, 48), "Tâche", font=fnt_hdr, fill=HDR_FG, anchor="mm")
for i, m in enumerate(MONTHS):
    x = LABEL_W + i * cell_w + cell_w/2
    draw.text((x, 48), m, font=fnt_hdr, fill=HDR_FG, anchor="mm")

# ── Lignes de tâches ─────────────────────────────────────────────────────
phase_labels = {0:"Phase 0",1:"Phase 1 — MVP",2:"Phase 2",3:"Phase 3 — IA",4:"Phase 4"}
phase_colors = {0:(240,248,255),1:(240,248,255),2:(240,248,255),
                3:(240,252,244),4:(255,245,235)}

prev_phase = -1
for ti, (label, start, dur, color, phase) in enumerate(TASKS):
    y0 = HEADER_H + ti * ROW_H
    y1 = y0 + ROW_H
    bg = phase_colors.get(phase, ROW_EVEN) if ti%2==0 else tuple(max(0,c-8) for c in phase_colors.get(phase,ROW_ODD))
    draw.rectangle([0, y0, W, y1], fill=bg)
    # grille verticale
    for i in range(NM+1):
        x = LABEL_W + i*cell_w
        draw.line([x, y0, x, y1], fill=GRID_CLR, width=1)
    # ligne horizontale
    draw.line([0, y1, W, y1], fill=GRID_CLR, width=1)
    # label tâche
    draw.text((6, y0+ROW_H//2), label, font=fnt_label, fill=TEXT_CLR, anchor="lm")
    # barre Gantt
    bx0 = LABEL_W + (start-1)*cell_w + 3
    bx1 = LABEL_W + (start-1+dur)*cell_w - 3
    by0 = y0 + 7
    by1 = y1 - 7
    draw.rectangle([bx0, by0, bx1, by1], fill=color)
    # texte durée
    mid = (bx0+bx1)//2
    draw.text((mid, (by0+by1)//2), f"{dur}S", font=fnt_small, fill=(255,255,255), anchor="mm")

# ── Légende ───────────────────────────────────────────────────────────────
ly = HEADER_H + NT*ROW_H + 8
items = [
    (BAR_MAIN, "Développement logiciel"),
    (BAR_IA,   "Module IA"),
    (BAR_TEST, "Tests & audit"),
    (BAR_DEP,  "Déploiement"),
]
lx = LABEL_W
for col, txt in items:
    draw.rectangle([lx, ly+4, lx+22, ly+18], fill=col)
    draw.text((lx+28, ly+11), txt, font=fnt_small, fill=TEXT_CLR, anchor="lm")
    lx += 200

img.save('/home/claude/gantt.png')
print(f"Gantt: {W}x{CHART_H} — OK")