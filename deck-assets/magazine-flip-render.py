import sys, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC, BG, OUT, STILL = sys.argv[1:5]
PREVIEW = sys.argv[5] if len(sys.argv) > 5 else None

W, H = 1920, 1080
PW, PH = 645, 860
SPINE = W // 2
TOP = (H - PH) // 2
CY = TOP + PH / 2
FPS = 60
CAM = 2600.0          # camera distance for perspective

def load(name, box):
    return Image.open(f"{SRC}/{name}").convert("RGB").crop(box)

def spread(name, box):
    im = load(name, box).resize((PW * 2, PH), Image.LANCZOS)
    return np.asarray(im.crop((0, 0, PW, PH))), np.asarray(im.crop((PW, 0, PW * 2, PH)))

def gutter(a, side):
    a = a.astype(np.float32)
    x = np.linspace(0, 1, PW)
    if side == 'left':
        x = x[::-1]
    g = 1 - 0.28 * np.clip((x - 0.88) / 0.12, 0, 1) ** 1.6
    return (a * g[None, :, None]).clip(0, 255).astype(np.uint8)

cover = np.asarray(load("Cover.png", (63, 44, 1607, 2090)).resize((PW, PH), Image.LANCZOS))
s1 = spread("1.png", (45, 36, 3132, 2094))
s2 = spread("2.png", (38, 38, 3125, 2096))
s45 = spread("4 5.png", (43, 36, 3130, 2094))
s67 = spread("6 7.png", (113, 90, 3200, 2148))
s89 = spread("8 9.png", (33, 54, 3120, 2112))
L = lambda p: gutter(p, 'right')
R = lambda p: gutter(p, 'left')
# (front: shown on the right before turning, back: shown on the left after), and what lies under it on the right
last = np.asarray(load("Last.png", (38, 30, 740, 939)).resize((PW, PH), Image.LANCZOS))
# the last turn closes the magazine: pages 8-9's right half and the back cover go over together, showing the back cover
sheets = [(cover, L(s1[0])), (R(s1[1]), L(s2[0])), (R(s2[1]), L(s45[0])), (R(s45[1]), L(s67[0])), (R(s67[1]), L(s89[0])), (R(s89[1]), last)]
under = [R(s1[1]), R(s2[1]), R(s45[1]), R(s67[1]), R(s89[1]), None]
stiff = [0.3, 1, 1, 1, 1, 0.3]       # the covers are stiffer than the paper pages

HOLD0, FLIP, HOLD, END = 0.45, 0.9, 0.6, 1.0
starts = [HOLD0 + i * (FLIP + HOLD) for i in range(len(sheets))]
TOTAL = starts[-1] + FLIP + END

bg = np.asarray(Image.open(BG).convert("RGB").resize((W, H))).astype(np.float32)

def ease(t):  # ease in-out, a little softer than smoothstep at the ends
    return 0.5 - 0.5 * math.cos(math.pi * t)

def book_shadow(x0, x1):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle([x0 + 8, TOP + 22, x1 + 8, TOP + PH + 26], radius=6, fill=200)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(26))).astype(np.float32)[..., None] / 255

US = np.arange(0, PW, 0.5)       # sample the page every half pixel along its width

def draw_page(canvas, img_front, img_back, spine, p, k):
    """Draw a soft page turning from right (p=0) to left (p=1): the free edge leads and the paper bends."""
    th = ease(p) * math.pi
    # soft paper: the free edge leads and the sheet rolls over in a deep curve that relaxes as it lands
    bend = k * 2.6 * math.sin(math.pi * p) ** 0.85
    t = US / PW
    phi = np.clip(th + bend * (t ** 1.35 - 0.45 * t), 0, math.pi)
    du = 0.5
    x = spine + np.cumsum(np.cos(phi)) * du
    z = np.cumsum(np.sin(phi)) * du
    s = CAM / (CAM - z)
    xd = spine + (x - spine) * s
    order = np.argsort(z, kind='stable')
    front = np.cos(phi) >= 0
    # light: bright where the paper faces the viewer, darker where it turns edge-on, slight sheen on the bend
    shade = 0.62 + 0.38 * np.abs(np.cos(phi)) + 0.06 * np.sin(2 * phi) * (phi > 0.2)
    ys_full = np.arange(H)
    lifted_min = xd.max() if True else None
    for i in order:
        u = int(US[i])
        h = PH * s[i]
        y0 = CY - h / 2
        ya, yb = max(0, int(math.floor(y0))), min(H, int(math.ceil(y0 + h)))
        if yb <= ya:
            continue
        src_rows = ((ys_full[ya:yb] - y0) / h * PH).astype(int).clip(0, PH - 1)
        col = img_front[src_rows, u] if front[i] else img_back[src_rows, PW - 1 - u]
        xa = int(round(xd[i]))
        nx = 2 if (i + 1 < len(xd) and abs(xd[min(i + 1, len(xd) - 1)] - xd[i]) > 0.8) else 1
        for dx in range(nx):
            xx = xa + dx
            if 0 <= xx < W:
                canvas[ya:yb, xx] = col * shade[i]
    return xd

def frame(t):
    turned = sum(1 for s in starts if t >= s + FLIP)
    active, p = None, 0.0
    for i, s0 in enumerate(starts):
        if s0 <= t < s0 + FLIP:
            active, p = i, (t - s0) / FLIP
    # the closed cover sits centred; it glides to the spread's centre as it opens
    if active == 0:
        off = -PW / 2 * (1 - ease(p))
    elif turned == 0:
        off = -PW / 2
    elif active == len(sheets) - 1:
        off = PW / 2 * ease(p)
    elif turned == len(sheets):
        off = PW / 2
    else:
        off = 0
    spine = SPINE + off
    lx = spine - PW if turned > 0 else spine
    rx = spine if (turned == len(sheets) or active == len(sheets) - 1) else spine + PW
    canvas = bg * (1 - 0.85 * book_shadow(lx, rx))
    if turned > 0:
        x0 = int(round(spine - PW)); canvas[TOP:TOP + PH, x0:x0 + PW] = sheets[turned - 1][1]
    if active is not None:
        if under[active] is not None:
            x0 = int(round(spine)); canvas[TOP:TOP + PH, x0:x0 + PW] = under[active]
        # soft shadow the lifting page casts on the page below
        q = ease(p)
        if q < 0.6 and under[active] is not None:
            xs = np.arange(W) - spine
            reach = PW * (1 - q / 0.6)
            sh = 0.30 * math.sin(math.pi * min(1, q / 0.6)) * np.clip(1 - np.abs(xs - reach) / 220, 0, 1) * (xs >= 0) * (xs <= PW)
            canvas[TOP:TOP + PH] *= (1 - sh)[None, :, None]
        draw_page(canvas, sheets[active][0], sheets[active][1], spine, p, stiff[active])
    elif turned < len(sheets):
        x0 = int(round(spine)); canvas[TOP:TOP + PH, x0:x0 + PW] = sheets[turned][0]
    return Image.fromarray(canvas.clip(0, 255).astype(np.uint8))

if PREVIEW and PREVIEW.startswith("TEST:"):
    import time
    d = PREVIEW[5:]; t0 = time.time()
    ts = [starts[1] + 0.1 * FLIP, starts[1] + 0.3 * FLIP, starts[0] + 0.55 * FLIP, starts[1] + 0.2 * FLIP, starts[1] + 0.45 * FLIP, starts[1] + 0.7 * FLIP, starts[2] + 0.5 * FLIP, starts[5] + 0.5 * FLIP, TOTAL - 0.1]
    ims = [frame(t).resize((640, 360)) for t in ts]
    c = Image.new("RGB", (1280, 360 * 5))
    for i, im in enumerate(ims):
        c.paste(im, ((i % 2) * 640, (i // 2) * 360))
    c.save(d + "/test.png"); print("per frame", (time.time() - t0) / len(ts), "total", TOTAL)
    sys.exit()

n = int(round(TOTAL * FPS))
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
       "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for k in range(n):
    f = frame(k / FPS)
    if k == 0:
        f.save(STILL)
    if PREVIEW and k % 12 == 0:
        f.resize((480, 270)).save(f"{PREVIEW}/q{k:04d}.png")
    proc.stdin.write(f.tobytes())
proc.stdin.close(); proc.wait()
print("frames", n, "seconds", round(TOTAL, 2), "flips start at", [round(s, 2) for s in starts])
