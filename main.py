#!/usr/bin/env python3
"""Proud Cat, Obvious Crime Scene - wordless flat illustration, stdlib only."""
import math, os, struct, zlib

SS = 2                 # supersampling factor
W = H = 1024
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

def put(x, y, c):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i], buf[i+1], buf[i+2] = c

def span(y, x0, x1, c):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    row = bytes(c) * (x1 - x0 + 1)
    buf[i:i+len(row)] = row

def rect(x, y, w, h, c):
    for yy in range(int(y*SS), int((y+h)*SS)):
        span(yy, int(x*SS), int((x+w)*SS)-1, c)

def ellipse(cx, cy, rx, ry, c, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.sqrt((rx*cr)**2 + (ry*sr)**2) + 2
    exty = math.sqrt((rx*sr)**2 + (ry*cr)**2) + 2
    for yy in range(int((cy-exty)*SS), int((cy+exty)*SS)+1):
        dy = yy/SS - cy
        # solve x extent: ((dx cr + dy sr)/rx)^2 + ((-dx sr + dy cr)/ry)^2 <= 1
        A = (cr/rx)**2 + (sr/ry)**2
        B = 2*dy*(cr*sr/rx**2 - sr*cr/ry**2)
        Cc = (dy*sr/rx)**2 + (dy*cr/ry)**2 - 1
        disc = B*B - 4*A*Cc
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        x0 = (-B - sq)/(2*A); x1 = (-B + sq)/(2*A)
        span(yy, int((cx+x0)*SS), int((cx+x1)*SS), c)

def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)

def poly(pts, c):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)*SS), int(max(ys)*SS)+1):
        y = yy/SS
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            span(yy, int(xs[i]*SS), int(xs[i+1]*SS), c)

def capsule(x1, y1, x2, y2, r, c):
    steps = max(2, int(math.hypot(x2-x1, y2-y1) * SS / 2))
    for i in range(steps+1):
        t = i/steps
        circle(x1+(x2-x1)*t, y1+(y2-y1)*t, r, c)

def curve(pts, r, c):
    # quadratic-ish smoothing through points (Catmull-Rom)
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(p)-3):
        for j in range(24):
            t = j/24; t2, t3 = t*t, t*t*t
            x = 0.5*((2*p[i+1][0]) + (-p[i][0]+p[i+2][0])*t +
                     (2*p[i][0]-5*p[i+1][0]+4*p[i+2][0]-p[i+3][0])*t2 +
                     (-p[i][0]+3*p[i+1][0]-3*p[i+2][0]+p[i+3][0])*t3)
            y = 0.5*((2*p[i+1][1]) + (-p[i][1]+p[i+2][1])*t +
                     (2*p[i][1]-5*p[i+1][1]+4*p[i+2][1]-p[i+3][1])*t2 +
                     (-p[i][1]+3*p[i+1][1]-3*p[i+2][1]+p[i+3][1])*t3)
            circle(x, y, r, c)

def arc(cx, cy, rx, ry, a0, a1, r, c):
    steps = 60
    for i in range(steps+1):
        a = a0 + (a1-a0)*i/steps
        circle(cx+rx*math.cos(a), cy+ry*math.sin(a), r, c)

# palette
CREAM=(250,238,214); WALL=(244,222,182); ARCH=(238,205,150)
FLOOR=(196,120,82); FLOOR_D=(176,102,68); RUG=(38,128,122); RUG_D=(28,104,100)
ORANGE=(240,144,52); ORANGE_D=(214,110,36); ORANGE_L=(250,178,96)
CREAMCAT=(255,240,214); PINK=(244,140,150); NOSE=(226,92,104)
INK=(58,38,30); TERRA=(196,92,58); TERRA_D=(164,70,42); TERRA_L=(220,122,80)
SOIL=(92,58,38); SOIL_D=(70,42,26); SOIL_L=(122,84,54)
GREEN=(64,150,74); GREEN_D=(42,116,56); GREEN_L=(104,184,96)
WHITE=(255,252,244)

def paw_print(cx, cy, s, rot):
    cr, sr = math.cos(rot), math.sin(rot)
    def tr(dx, dy):
        return cx+dx*cr-dy*sr, cy+dx*sr+dy*cr
    x, y = tr(0, 8*s); ellipse(x, y, 17*s, 13*s, SOIL, rot)
    for dx, dy in [(-20,-6),(-7,-13),(7,-13),(20,-6)]:
        x, y = tr(dx*s, dy*s); ellipse(x, y, 7*s, 9*s, SOIL, rot)

def leaf(cx, cy, length, width, rot, c):
    ellipse(cx, cy, length, width, c, rot)
    cr, sr = math.cos(rot), math.sin(rot)
    capsule(cx-length*0.8*cr, cy-length*0.8*sr,
            cx+length*0.85*cr, cy+length*0.85*sr, 2.2, GREEN_D)

def draw():
    # room
    rect(0, 0, W, H, WALL)
    ellipse(640, 470, 360, 430, ARCH)          # halo arch behind cat
    rect(0, 742, W, H-742, FLOOR)
    for x in range(-200, 1200, 170):            # floor boards
        capsule(x, 742, x-90, 1024, 3, FLOOR_D)
    capsule(0, 742, 1024, 742, 4, FLOOR_D)
    ellipse(512, 905, 470, 108, RUG)            # rug
    ellipse(512, 905, 420, 88, RUG_D)
    ellipse(512, 905, 368, 70, RUG)

    # crooked picture frame knocked askew on the wall
    poly([(96,150),(330,196),(306,420),(72,374)], TERRA_D)
    poly([(118,176),(308,214),(288,394),(96,356)], CREAM)
    leaf(202, 292, 62, 26, -0.9, GREEN)
    capsule(178, 348, 216, 252, 6, GREEN_D)

    # ---- overturned pot, left, mouth facing right toward cat ----
    ellipse(215, 838, 150, 30, (0,0,0)) if False else None
    ellipse(220, 845, 155, 26, FLOOR_D)         # contact shadow
    # pot body lying on side: trapezoid from base (left) to rim (right)
    poly([(92,724),(300,668),(330,838),(120,884)], TERRA)
    poly([(92,724),(300,668),(312,742),(104,796)], TERRA_L)
    # rim
    ellipse(322, 754, 34, 92, TERRA_D)
    ellipse(330, 754, 26, 80, SOIL_D)           # dark mouth full of soil
    ellipse(334, 754, 18, 64, SOIL)
    # pot stripes
    capsule(150, 716, 176, 878, 7, TERRA_D)
    capsule(215, 694, 240, 862, 7, TERRA_D)
    # broken shard
    poly([(392,884),(452,862),(438,900)], TERRA)
    poly([(392,884),(452,862),(420,884)], TERRA_L)

    # soil spill pouring from mouth toward cat
    ellipse(430, 858, 130, 34, SOIL)
    ellipse(400, 838, 88, 30, SOIL_L)
    ellipse(492, 846, 70, 24, SOIL)
    for (x,y,r) in [(356,806,13),(398,820,10),(452,812,12),(520,828,9),
                    (300,884,10),(560,872,11),(620,892,8),(262,838,9)]:
        circle(x, y, r, SOIL)
    # sprawled plant: stems + leaves flopped on floor
    curve([(330,730),(405,694),(470,712)], 7, GREEN_D)
    curve([(330,780),(405,812),(462,800)], 7, GREEN_D)
    leaf(452, 676, 60, 23, -0.5, GREEN)
    leaf(486, 736, 52, 20, 0.35, GREEN_L)
    leaf(452, 822, 56, 21, 0.45, GREEN)
    leaf(392, 742, 48, 19, -1.0, GREEN_L)
    leaf(500, 648, 42, 16, -0.2, GREEN)

    # ---- paw-print trail looping from spill to cat ----
    paw_print(398, 934, 1.15, 0.6)
    paw_print(492, 964, 1.2, 0.2)
    paw_print(318, 896, 1.0, 1.0)

    # ---- CAT, big, sitting proudly right of centre ----
    ellipse(672, 884, 215, 34, RUG_D)           # shadow on rug
    # tail curled neatly around front
    curve([(852,800),(902,872),(812,928),(668,940),(560,922)], 34, ORANGE)
    curve([(852,800),(902,872),(812,928),(668,940),(560,922)], 34, ORANGE)
    for (x,y) in [(884,852),(838,906),(742,934),(640,938)]:
        capsule(x-14, y-20, x+16, y+18, 9, ORANGE_D)
    ellipse(548, 918, 46, 30, ORANGE_L)              # tail tip
    capsule(530, 898, 556, 936, 8, ORANGE_D)
    # haunches + body (pear)
    ellipse(560, 806, 96, 104, ORANGE)
    ellipse(792, 806, 96, 104, ORANGE)
    ellipse(676, 700, 172, 218, ORANGE)
    ellipse(676, 742, 112, 160, CREAMCAT)       # chest/belly
    # body stripes
    for (x,y,a) in [(528,640,-0.5),(522,706,-0.3),(824,640,0.5),(830,706,0.3)]:
        capsule(x-26*math.cos(a), y-26*math.sin(a),
                x+26*math.cos(a), y+26*math.sin(a), 9, ORANGE_D)
    # front legs straight, prim
    capsule(618, 768, 612, 896, 30, ORANGE)
    capsule(736, 768, 742, 896, 30, ORANGE)
    ellipse(610, 906, 40, 20, CREAMCAT)
    ellipse(744, 906, 40, 20, CREAMCAT)
    capsule(598, 894, 598, 914, 3, ORANGE_D)
    capsule(622, 894, 622, 914, 3, ORANGE_D)
    capsule(732, 894, 732, 914, 3, ORANGE_D)
    capsule(756, 894, 756, 914, 3, ORANGE_D)
    # muddy paw print stamped on chest (evidence)
    paw_print(676, 796, 1.25, 0.2)

    # ears
    poly([(540,400),(552,214),(664,330)], ORANGE)
    poly([(812,400),(800,214),(688,330)], ORANGE)
    poly([(566,368),(574,264),(636,332)], PINK)
    poly([(786,368),(778,264),(716,332)], PINK)
    # head, chin up
    ellipse(676, 428, 168, 148, ORANGE)
    ellipse(676, 492, 104, 74, CREAMCAT)        # muzzle/chin
    # forehead stripes
    capsule(676, 292, 676, 344, 9, ORANGE_D)
    capsule(618, 300, 630, 348, 9, ORANGE_D)
    capsule(734, 300, 722, 348, 9, ORANGE_D)
    # cheek stripes
    capsule(522, 452, 574, 464, 8, ORANGE_D)
    capsule(830, 452, 778, 464, 8, ORANGE_D)
    # smug half-lidded eyes, looking sideways away from mess
    for ex in (602, 750):
        ellipse(ex, 424, 34, 26, WHITE)
        circle(ex+13, 428, 15, INK)             # pupils glancing right, away
        circle(ex+18, 422, 5, WHITE)
        ellipse(ex, 404, 37, 20, ORANGE)        # heavy lids = smug
        arc(ex, 410, 35, 24, math.pi*1.08, math.pi*1.92, 5, INK)
    # brows raised, innocent
    arc(602, 368, 30, 16, math.pi*1.15, math.pi*1.85, 5, ORANGE_D)
    arc(750, 368, 30, 16, math.pi*1.15, math.pi*1.85, 5, ORANGE_D)
    # nose + tiny self-satisfied smile
    poly([(658,478),(694,478),(676,498)], NOSE)
    arc(658, 500, 20, 15, math.pi*0.15, math.pi*0.95, 5, INK)
    arc(694, 500, 20, 15, math.pi*0.05, math.pi*0.85, 5, INK)
    # whiskers
    for (x1,y1,x2,y2) in [(586,486,492,468),(588,508,500,514),
                          (766,486,860,468),(764,508,852,514)]:
        capsule(x1, y1, x2, y2, 3.5, WHITE)
    # blush
    ellipse(556, 500, 26, 14, (248,170,150))
    ellipse(796, 500, 26, 14, (248,170,150))

    # ---- soil crown on head with sprout (the big clue) ----
    ellipse(676, 290, 76, 32, SOIL)
    ellipse(642, 270, 46, 26, SOIL_L)
    ellipse(712, 272, 42, 24, SOIL)
    circle(606, 296, 15, SOIL); circle(746, 296, 14, SOIL)
    circle(676, 254, 20, SOIL_L)
    for (x,y,r) in [(620,278,7),(700,262,6),(742,284,6),(648,292,5)]:
        circle(x, y, r, SOIL_D)
    capsule(676, 252, 676, 196, 7, GREEN_D)     # sprout stem
    leaf(632, 188, 46, 19, -0.55, GREEN)
    leaf(722, 184, 46, 19, 0.55, GREEN_L)
    # one leaf stuck to cheek
    leaf(806, 540, 34, 14, 0.9, GREEN)

def downsample():
    out = bytearray(W*H*3)
    for y in range(H):
        for x in range(W):
            i = (y*W+x)*3
            for ch in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y*SS+dy)*SW + x*SS)*3 + ch
                    for dx in range(SS):
                        s += buf[base + dx*3]
                out[i+ch] = s // (SS*SS)
    return bytes(out)

def write_png(path, raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
    scan = b"".join(b"\x00" + raw[y*W*3:(y+1)*W*3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(scan, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)

def main():
    draw()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", downsample())

if __name__ == "__main__":
    main()
