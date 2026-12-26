import math
import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(len(c1)))


def cubic_bezier(p0, p1, p2, p3, steps=24):
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        mt = 1.0 - t
        x = (mt**3) * p0[0] + 3 * (mt**2) * t * p1[0] + 3 * mt * (t**2) * p2[0] + (t**3) * p3[0]
        y = (mt**3) * p0[1] + 3 * (mt**2) * t * p1[1] + 3 * mt * (t**2) * p2[1] + (t**3) * p3[1]
        pts.append((x, y))
    return pts


def bezier_chain(segments, steps=20):
    pts = []
    for idx, (p0, p1, p2, p3) in enumerate(segments):
        seg_pts = cubic_bezier(p0, p1, p2, p3, steps=steps)
        pts.extend(seg_pts if idx == 0 else seg_pts[1:])
    return pts


def draw_tapered_curve(draw, pts, fill, w_start, w_end):
    """Draw a smooth curve whose stroke width tapers from w_start to w_end."""
    n = len(pts) - 1
    if n <= 0:
        return
    for i in range(n):
        t = i / float(max(1, n - 1))
        w = max(2, int(lerp(w_start, w_end, t)))
        draw.line([pts[i], pts[i + 1]], fill=fill, width=w)
        r = w * 0.48
        x, y = pts[i + 1]
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def draw_star(draw, cx, cy, r_outer, r_inner, points, fill, outline=None, width=6):
    coords = []
    for i in range(points * 2):
        angle = math.radians(i * (180.0 / points) - 90)
        r = r_outer if i % 2 == 0 else r_inner
        coords.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
    draw.polygon(coords, fill=fill)
    if outline:
        draw.line(coords + [coords[0]], fill=outline, width=width, joint="curve")


def draw_sparkle(draw, cx, cy, r_long, r_short, fill):
    """Crisp 4-point specular star glint (no text)."""
    pts = [
        (cx, cy - r_long),
        (cx + r_short, cy - r_short),
        (cx + r_long, cy),
        (cx + r_short, cy + r_short),
        (cx, cy + r_long),
        (cx - r_short, cy + r_short),
        (cx - r_long, cy),
        (cx - r_short, cy - r_short),
    ]
    draw.polygon(pts, fill=fill)


def draw_gradient_polygon(base_img, pts, c_top, c_bot, horizontal=False):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1 = max(0, int(min(xs)) - 2), min(base_img.width, int(max(xs)) + 2)
    y0, y1 = max(0, int(min(ys)) - 2), min(base_img.height, int(max(ys)) + 2)
    if x1 <= x0 or y1 <= y0:
        return
    bw, bh = x1 - x0, y1 - y0
    grad = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grad)
    if horizontal:
        for gx in range(bw):
            t = gx / float(max(1, bw - 1))
            gdraw.line([(gx, 0), (gx, bh)], fill=lerp_color(c_top, c_bot, t))
    else:
        for gy in range(bh):
            t = gy / float(max(1, bh - 1))
            gdraw.line([(0, gy), (bw, gy)], fill=lerp_color(c_top, c_bot, t))
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).polygon([(p[0] - x0, p[1] - y0) for p in pts], fill=255)
    base_img.paste(grad, (x0, y0), mask)


def render_cowboy_hat(scale, brim_top, brim_bot, crown_top, crown_bot, band_col, outline_col,
                      tilt_deg=0.0, rim_side="right", flip=1, seed=101):
    """Cowboy hat with felt grain, irregular crown dents, stitched hatband, edge wear & golden rim."""
    hrng = random.Random(seed)
    cw, ch = int(700 * scale), int(480 * scale)
    hat = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cx, cy = cw * 0.5, ch * 0.62
    s = scale

    # Asymmetric irregular pinched crown
    crown_segs = [
        ((cx - flip * 114 * s, cy + 18 * s),
         (cx - flip * 110 * s, cy - 42 * s),
         (cx - flip * 95 * s, cy - 104 * s),
         (cx - flip * 54 * s, cy - 120 * s)),
        ((cx - flip * 54 * s, cy - 120 * s),
         (cx - flip * 24 * s, cy - 128 * s),
         (cx - flip * 8 * s, cy - 90 * s),
         (cx + flip * 14 * s, cy - 94 * s)),
        ((cx + flip * 14 * s, cy - 94 * s),
         (cx + flip * 38 * s, cy - 100 * s),
         (cx + flip * 58 * s, cy - 130 * s),
         (cx + flip * 84 * s, cy - 110 * s)),
        ((cx + flip * 84 * s, cy - 110 * s),
         (cx + flip * 106 * s, cy - 90 * s),
         (cx + flip * 110 * s, cy - 32 * s),
         (cx + flip * 115 * s, cy + 18 * s)),
    ]
    crown_pts = bezier_chain(crown_segs, steps=18)
    draw_gradient_polygon(hat, crown_pts, crown_top, crown_bot, horizontal=False)

    # Subtle felt texture clipped to crown
    crown_mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(crown_mask).polygon(crown_pts, fill=255)
    felt = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    fdraw = ImageDraw.Draw(felt)
    for _ in range(420):
        fx = hrng.randint(int(cx - 120 * s), int(cx + 120 * s))
        fy = hrng.randint(int(cy - 130 * s), int(cy + 20 * s))
        fc = (255, 224, 184, 24) if hrng.random() > 0.5 else (42, 20, 14, 28)
        fdraw.ellipse((fx, fy, fx + int(4 * s), fy + int(3 * s)), fill=fc)
    r_f, g_f, b_f, a_f = felt.split()
    felt = Image.merge("RGBA", (r_f, g_f, b_f, ImageChops.multiply(a_f, crown_mask)))
    hat = Image.alpha_composite(hat, felt)
    hdraw = ImageDraw.Draw(hat)

    # Irregular crown pinch dent & shadow
    crease = cubic_bezier(
        (cx - flip * 16 * s, cy - 100 * s),
        (cx + flip * 4 * s, cy - 70 * s),
        (cx + flip * 28 * s, cy - 66 * s),
        (cx + flip * 48 * s, cy - 92 * s),
        steps=16,
    )
    hdraw.line(crease, fill=lerp_color(crown_bot, outline_col, 0.48), width=max(3, int(7 * s)), joint="curve")

    # Restrained edge wear scuff on crown ridge
    wear = cubic_bezier(
        (cx - flip * 74 * s, cy - 96 * s),
        (cx - flip * 58 * s, cy - 110 * s),
        (cx - flip * 42 * s, cy - 112 * s),
        (cx - flip * 28 * s, cy - 104 * s),
        steps=12,
    )
    hdraw.line(wear, fill=lerp_color(crown_top, (255, 226, 182, 255), 0.35), width=max(2, int(4 * s)), joint="curve")

    # Warm golden rim light along sun-facing side of crown
    if rim_side == "right":
        rim_pts = cubic_bezier(
            (cx + flip * 78 * s, cy - 108 * s),
            (cx + flip * 100 * s, cy - 86 * s),
            (cx + flip * 104 * s, cy - 34 * s),
            (cx + flip * 108 * s, cy + 4 * s),
            steps=16,
        )
    else:
        rim_pts = cubic_bezier(
            (cx - flip * 58 * s, cy - 116 * s),
            (cx - flip * 90 * s, cy - 94 * s),
            (cx - flip * 102 * s, cy - 38 * s),
            (cx - flip * 106 * s, cy + 4 * s),
            steps=16,
        )
    hdraw.line(rim_pts, fill=(255, 224, 146, 225), width=max(4, int(9 * s)), joint="curve")
    hdraw.line(crown_pts, fill=outline_col, width=max(6, int(14 * s)), joint="curve")

    # Hatband with delicate curved stitching
    band_top = cubic_bezier(
        (cx - flip * 112 * s, cy - 18 * s),
        (cx - flip * 40 * s, cy - 4 * s),
        (cx + flip * 40 * s, cy - 4 * s),
        (cx + flip * 113 * s, cy - 18 * s),
        steps=20,
    )
    band_bot = cubic_bezier(
        (cx + flip * 115 * s, cy + 16 * s),
        (cx + flip * 40 * s, cy + 30 * s),
        (cx - flip * 40 * s, cy + 30 * s),
        (cx - flip * 114 * s, cy + 16 * s),
        steps=20,
    )
    band_pts = band_top + band_bot
    hdraw.polygon(band_pts, fill=band_col)
    hdraw.line(band_pts + [band_pts[0]], fill=outline_col, width=max(4, int(9 * s)), joint="curve")

    # Curved dashed stitching along hatband centerline
    stitch_curve = cubic_bezier(
        (cx - flip * 102 * s, cy - 1 * s),
        (cx - flip * 36 * s, cy + 13 * s),
        (cx + flip * 36 * s, cy + 13 * s),
        (cx + flip * 102 * s, cy - 1 * s),
        steps=32,
    )
    for si in range(0, len(stitch_curve) - 2, 3):
        hdraw.line([stitch_curve[si], stitch_curve[si + 1]],
                   fill=(234, 192, 134, 215), width=max(2, int(3.5 * s)))

    # Naturally curved sweeping Western brim
    brim_upper = cubic_bezier(
        (cx - flip * 232 * s, cy - 30 * s),
        (cx - flip * 120 * s, cy + 36 * s),
        (cx + flip * 112 * s, cy + 38 * s),
        (cx + flip * 238 * s, cy - 40 * s),
        steps=28,
    )
    brim_lower = cubic_bezier(
        (cx + flip * 238 * s, cy - 40 * s),
        (cx + flip * 138 * s, cy + 78 * s),
        (cx - flip * 126 * s, cy + 74 * s),
        (cx - flip * 232 * s, cy - 30 * s),
        steps=28,
    )
    brim_pts = brim_upper + brim_lower[1:]
    draw_gradient_polygon(hat, brim_pts, brim_top, brim_bot, horizontal=False)

    # Felt grain clipped to brim
    brim_mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(brim_mask).polygon(brim_pts, fill=255)
    bfelt = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    bfdraw = ImageDraw.Draw(bfelt)
    for _ in range(380):
        fx = hrng.randint(int(cx - 240 * s), int(cx + 240 * s))
        fy = hrng.randint(int(cy - 45 * s), int(cy + 80 * s))
        fc = (255, 226, 186, 22) if hrng.random() > 0.5 else (42, 20, 14, 26)
        bfdraw.ellipse((fx, fy, fx + int(4 * s), fy + int(3 * s)), fill=fc)
    r_b, g_b, b_b, a_b = bfelt.split()
    bfelt = Image.merge("RGBA", (r_b, g_b, b_b, ImageChops.multiply(a_b, brim_mask)))
    hat = Image.alpha_composite(hat, bfelt)
    hdraw = ImageDraw.Draw(hat)

    # Golden rim light along upper brim edge + subtle brim wear
    hdraw.line(brim_upper[3:-3], fill=(255, 226, 150, 210), width=max(3, int(7 * s)), joint="curve")
    hdraw.line(brim_pts + [brim_pts[0]], fill=outline_col, width=max(6, int(14 * s)), joint="curve")

    return hat.rotate(tilt_deg, resample=Image.Resampling.BICUBIC, expand=True)


def paste_centered(base_img, overlay, cx, cy):
    ox = int(cx - overlay.width / 2)
    oy = int(cy - overlay.height / 2)
    base_img.alpha_composite(overlay, (ox, oy))


def draw_trapped_partner_sock(img, vx, vy, rs, outline_col):
    """PRIORITY 1: Trapped matching sock (+22% longer, squeezed distressed eyes, struggle marks, stretched knit)."""
    SOCK_CREAM = (242, 224, 194, 255)
    SOCK_SHADE = (188, 158, 124, 255)
    SOCK_RED = (204, 54, 44, 255)
    SOCK_NAVY = (38, 64, 100, 255)

    # Emerges from directly underneath the robot's front-right roller brush
    px, py = vx + int(428 * rs), vy + int(204 * rs)

    # Contact shadow right under the trapped sock
    pinch = Image.new("RGBA", img.size, (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(pinch)
    pdraw.ellipse((px - 30, py + 24, px + 545, py + 168), fill=(42, 14, 12, 155))
    pinch = pinch.filter(ImageFilter.GaussianBlur(13))
    img.alpha_composite(pinch)

    # +22% longer organic Bézier silhouette, pinched narrow under vacuum and flaring gently to cuff
    body_segs = [
        ((px - 20, py - 4), (px + 125, py - 38), (px + 305, py - 18), (px + 472, py - 50)),
        ((px + 472, py - 50), (px + 516, py + 6), (px + 522, py + 82), (px + 480, py + 130)),
        ((px + 480, py + 130), (px + 312, py + 148), (px + 130, py + 114), (px - 20, py + 82)),
        ((px - 20, py + 82), (px - 52, py + 48), (px - 52, py + 18), (px - 20, py - 4)),
    ]
    sock_pts = bezier_chain(body_segs, steps=22)

    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(sock_pts, fill=255)
    slayer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_gradient_polygon(slayer, sock_pts, SOCK_CREAM, SOCK_SHADE, horizontal=False)
    sdraw = ImageDraw.Draw(slayer)

    # Stretched knit lines radiating from the pinch point underneath the vacuum
    for ky_off in range(-10, 95, 16):
        st_line = cubic_bezier(
            (px - 10, py + ky_off * 0.72),
            (px + 110, py + ky_off * 0.85 - 6),
            (px + 250, py + ky_off * 0.96 + 4),
            (px + 465, py + ky_off * 1.04 - 8),
            steps=16,
        )
        sdraw.line(st_line, fill=(166, 138, 106, 86), width=3, joint="curve")

    # Unmistakable matching RED - NAVY - RED cuff stripes!
    def stripe_band(u1, u2, color):
        t1 = (lerp(px - 20, px + 472, u1), lerp(py - 28, py - 56, u1))
        t2 = (lerp(px - 20, px + 472, u2), lerp(py - 28, py - 56, u2))
        b2 = (lerp(px - 20, px + 480, u2), lerp(py + 102, py + 144, u2))
        b1 = (lerp(px - 20, px + 480, u1), lerp(py + 102, py + 144, u1))
        sdraw.polygon([t1, t2, b2, b1], fill=color)

    stripe_band(0.60, 0.68, SOCK_RED)
    stripe_band(0.715, 0.795, SOCK_NAVY)
    stripe_band(0.83, 0.91, SOCK_RED)

    # Compressed fabric pull-folds where it disappears beneath the vacuum
    for f_pts in [
        ((px + 18, py + 8), (px + 86, py + 14), (px + 158, py + 2), (px + 215, py - 8)),
        ((px + 24, py + 44), (px + 98, py + 38), (px + 166, py + 52), (px + 228, py + 58)),
        ((px + 34, py + 72), (px + 94, py + 76), (px + 148, py + 88), (px + 196, py + 94)),
    ]:
        sdraw.line(cubic_bezier(*f_pts, steps=12), fill=(142, 112, 82, 225), width=7, joint="curve")

    # Subtle shadow cast by robot bumper over the trapped left end
    sdraw.rectangle((px - 50, py - 40, px + 95, py + 140), fill=(48, 22, 18, 95))

    img.paste(slayer, (0, 0), mask)
    draw = ImageDraw.Draw(img)

    # Open limp cuff oval at right end
    cuff_pts = bezier_chain([
        ((px + 472, py - 50), (px + 522, py - 16), (px + 528, py + 88), (px + 480, py + 130)),
        ((px + 480, py + 130), (px + 438, py + 84), (px + 434, py - 8), (px + 472, py - 50)),
    ], steps=14)
    draw.polygon(cuff_pts, fill=(132, 102, 78, 255))
    draw.line(cuff_pts + [cuff_pts[0]], fill=outline_col, width=10, joint="curve")

    # Two +40% larger tightly squeezed, distressed eyes positioned cleanly in the cream fabric!
    ex, ey = px + 182, py + 38
    # Left squeezed eye (curving inward toward right)
    sq_l_top = cubic_bezier((ex - 60, ey - 24), (ex - 38, ey - 15), (ex - 20, ey - 6), (ex - 10, ey + 2), 12)
    sq_l_bot = cubic_bezier((ex - 10, ey + 2), (ex - 22, ey + 14), (ex - 40, ey + 22), (ex - 60, ey + 28), 12)
    draw.line(sq_l_top, fill=outline_col, width=12, joint="curve")
    draw.line(sq_l_bot, fill=outline_col, width=12, joint="curve")
    # Right squeezed eye (curving inward toward left)
    sq_r_top = cubic_bezier((ex + 66, ey - 28), (ex + 44, ey - 18), (ex + 24, ey - 8), (ex + 14, ey + 0), 12)
    sq_r_bot = cubic_bezier((ex + 14, ey + 0), (ex + 26, ey + 12), (ex + 46, ey + 20), (ex + 66, ey + 25), 12)
    draw.line(sq_r_top, fill=outline_col, width=12, joint="curve")
    draw.line(sq_r_bot, fill=outline_col, width=12, joint="curve")
    # Distressed brow wrinkle cleanly above squeezed eyes
    draw.line(cubic_bezier((ex - 26, ey - 32), (ex + 0, ey - 24), (ex + 18, ey - 26), (ex + 40, ey - 36), 12),
              fill=(128, 94, 68, 225), width=6, joint="curve")

    # Crisp outer contour + warm golden rim gleam along top edge
    draw.line(sock_pts + [sock_pts[0]], fill=outline_col, width=13, joint="curve")
    top_rim = cubic_bezier((px + 75, py - 26), (px + 200, py - 28), (px + 330, py - 26), (px + 462, py - 46), 16)
    draw.line(top_rim, fill=(255, 232, 168, 215), width=7, joint="curve")

    # Two small curved struggle/quiver marks near the cuff (pure comic motion arcs)
    st1 = cubic_bezier((px + 498, py - 88), (px + 528, py - 74), (px + 544, py - 46), (px + 548, py - 18), 12)
    st2 = cubic_bezier((px + 524, py - 102), (px + 556, py - 84), (px + 572, py - 54), (px + 576, py - 24), 12)
    draw_tapered_curve(draw, st1, (76, 34, 28, 220), 8, 3)
    draw_tapered_curve(draw, st2, (76, 34, 28, 175), 6, 2)




def generate_duel_image(output_path="duel.png"):
    # 2x supersampling -> crisp 1920x1080 PNG
    W, H = 3840, 2160
    img = Image.new("RGBA", (W, H), (56, 28, 42, 255))
    draw = ImageDraw.Draw(img)
    OUTLINE = (30, 16, 22, 255)
    rng = random.Random(42)

    # 1. Slightly muted warm sunset living room walls (keeps focus on foreground duel)
    for y in range(0, 1290):
        t = y / 1290.0
        col = lerp_color((76, 36, 48, 255), (112, 54, 62, 255), t)
        draw.line([(0, y), (W, y)], fill=col)

    # 2. Central window & strong golden Western sunset sky
    win_l, win_r, win_t, win_b = 1140, 2700, 0, 1215
    for y in range(win_t, win_b):
        t = y / float(win_b)
        if t < 0.52:
            col = lerp_color((226, 98, 52, 255), (250, 172, 82, 255), t / 0.52)
        else:
            col = lerp_color((250, 172, 82, 255), (255, 228, 152, 255), (t - 0.52) / 0.48)
        draw.line([(win_l, y), (win_r, y)], fill=col)

    # Glowing Western Sun (-15% diameter) + controlled warm atmospheric haze
    sun_cx, sun_cy = 1920, 860
    sun_r = 272
    haze = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hdraw = ImageDraw.Draw(haze)
    hdraw.ellipse((sun_cx - 640, sun_cy - 540, sun_cx + 640, sun_cy + 540), fill=(255, 206, 112, 85))
    hdraw.ellipse((sun_cx - 420, sun_cy - 420, sun_cx + 420, sun_cy + 420), fill=(255, 232, 154, 115))
    haze = haze.filter(ImageFilter.GaussianBlur(145))
    img = Image.alpha_composite(img, haze)
    draw = ImageDraw.Draw(img)
    draw.ellipse((sun_cx - sun_r, sun_cy - sun_r, sun_cx + sun_r, sun_cy + sun_r), fill=(255, 249, 214, 255))

    # Window mullions (soft warm silhouettes)
    mullion_col = (176, 90, 58, 255)
    draw.rectangle((1500, 0, 1536, win_b), fill=mullion_col)
    draw.rectangle((2304, 0, 2340, win_b), fill=mullion_col)
    draw.rectangle((win_l, 435, win_r, 472), fill=mullion_col)

    # Subtle atmospheric window light-bleed over mullions
    win_haze = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    whdraw = ImageDraw.Draw(win_haze)
    whdraw.ellipse((sun_cx - 480, sun_cy - 360, sun_cx + 480, sun_cy + 360), fill=(255, 224, 146, 52))
    win_haze = win_haze.filter(ImageFilter.GaussianBlur(95))
    img = Image.alpha_composite(img, win_haze)
    draw = ImageDraw.Draw(img)

    # Window frame
    frame_col = (62, 30, 40, 255)
    draw.rectangle((win_l - 42, 0, win_l, win_b + 28), fill=frame_col)
    draw.rectangle((win_r, 0, win_r + 42, win_b + 28), fill=frame_col)
    draw.rectangle((win_l - 72, win_b, win_r + 72, win_b + 48), fill=frame_col)

    # Curved full-height curtains (muted background contrast)
    curtain_col = (66, 28, 42, 255)
    left_curtain = [(0, 0), (1200, 0)]
    for i in range(25):
        t = i / 24.0
        left_curtain.append((1200 - 315 * math.sin(t * math.pi * 0.72), t * 1185))
    left_curtain.append((0, 1185))
    draw.polygon(left_curtain, fill=curtain_col)

    right_curtain = [(W, 0), (2640, 0)]
    for i in range(25):
        t = i / 24.0
        right_curtain.append((2640 + 315 * math.sin(t * math.pi * 0.72), t * 1185))
    right_curtain.append((W, 1185))
    draw.polygon(right_curtain, fill=curtain_col)

    # Baseboard
    draw.rectangle((0, 1185, W, 1284), fill=(90, 44, 50, 255))
    draw.line([(0, 1185), (W, 1185)], fill=(48, 24, 30, 255), width=8)

    # 3. Left background: Mid-century couch (slightly muted saturation/contrast)
    bg_out = (44, 24, 30, 255)
    couch_col = (48, 102, 106, 255)
    couch_dark = (36, 76, 82, 255)
    draw.polygon([(180, 1170), (234, 1170), (198, 1365), (156, 1365)], fill=(112, 66, 46, 255), outline=bg_out)
    draw.polygon([(900, 1170), (954, 1170), (990, 1365), (948, 1365)], fill=(112, 66, 46, 255), outline=bg_out)
    draw.rounded_rectangle((-60, 525, 920, 1080), radius=130, fill=couch_col, outline=bg_out, width=11)
    draw.rounded_rectangle((-60, 840, 1020, 1192), radius=80, fill=couch_dark, outline=bg_out, width=11)
    draw.rounded_rectangle((-60, 800, 960, 1012), radius=68, fill=couch_col, outline=bg_out, width=11)

    # 4. Right background: Cactus & shelf MOVED UPWARD for wide clean separation from sock hat!
    cx_p, shelf_y = 3495, 760
    draw.rectangle((3230, shelf_y, 3840, shelf_y + 46), fill=(146, 88, 56, 255), outline=bg_out, width=9)
    pot_pts = [(cx_p - 110, shelf_y - 148), (cx_p + 110, shelf_y - 148), (cx_p + 76, shelf_y), (cx_p - 76, shelf_y)]
    draw.polygon(pot_pts, fill=(176, 88, 58, 255))
    draw.line(pot_pts + [pot_pts[0]], fill=bg_out, width=9)
    cac_col = (54, 118, 88, 255)
    draw.rounded_rectangle((cx_p - 46, shelf_y - 540, cx_p + 46, shelf_y - 138), radius=46, fill=cac_col, outline=bg_out, width=10)
    draw.rounded_rectangle((cx_p - 154, shelf_y - 425, cx_p - 82, shelf_y - 275), radius=32, fill=cac_col, outline=bg_out, width=10)
    draw.rectangle((cx_p - 112, shelf_y - 344, cx_p - 40, shelf_y - 275), fill=cac_col)
    draw.line([(cx_p - 112, shelf_y - 344), (cx_p - 46, shelf_y - 344)], fill=bg_out, width=10)
    draw.line([(cx_p - 112, shelf_y - 275), (cx_p - 46, shelf_y - 275)], fill=bg_out, width=10)
    draw.rounded_rectangle((cx_p + 82, shelf_y - 472, cx_p + 154, shelf_y - 315), radius=32, fill=cac_col, outline=bg_out, width=10)
    draw.rectangle((cx_p + 40, shelf_y - 384, cx_p + 112, shelf_y - 315), fill=cac_col)
    draw.line([(cx_p + 46, shelf_y - 384), (cx_p + 96, shelf_y - 384)], fill=bg_out, width=10)
    draw.line([(cx_p + 46, shelf_y - 315), (cx_p + 96, shelf_y - 315)], fill=bg_out, width=10)
    draw.line([(cx_p - 38, shelf_y - 492), (cx_p - 38, shelf_y - 356)], fill=(134, 188, 146, 175), width=6)

    # 5. Hardwood floor & Geometric Living Room Rug
    for y in range(1284, H):
        t = (y - 1284) / float(H - 1284)
        col = lerp_color((148, 84, 50, 255), (108, 54, 34, 255), t)
        draw.line([(0, y), (W, y)], fill=col)

    rug_pts = [(160, 1338), (3680, 1338), (3960, H), (-120, H)]
    draw.polygon(rug_pts, fill=(210, 134, 78, 255))
    draw.line([(160, 1338), (3680, 1338)], fill=bg_out, width=10)

    # Procedural woven rug texture
    for _ in range(3200):
        ry = rng.randint(1360, 1940)
        rx = rng.randint(50, W - 50)
        dot_col = (186, 112, 60, 110) if rng.random() > 0.5 else (238, 170, 108, 110)
        draw.rectangle((rx, ry, rx + 14, ry + 6), fill=dot_col)

    # Strong warm golden sunset sunbeam cast across the rug
    beam_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(beam_layer)
    bdraw.polygon([(1140, 1215), (2700, 1215), (3440, H), (400, H)], fill=(255, 224, 136, 86))
    img = Image.alpha_composite(img, beam_layer)
    draw = ImageDraw.Draw(img)

    # Southwestern geometric rug border (slightly quieter so main action stays dominant)
    border_y1, border_y2 = 1958, 2126
    draw.rectangle((0, border_y1, W, border_y2), fill=(128, 48, 44, 255))
    draw.line([(0, border_y1), (W, border_y1)], fill=(224, 184, 122, 255), width=11)
    draw.line([(0, border_y2), (W, border_y2)], fill=(224, 184, 122, 255), width=11)
    for dx in range(0, W + 240, 240):
        cy_b = (border_y1 + border_y2) // 2
        diamond = [(dx, cy_b - 56), (dx + 96, cy_b), (dx, cy_b + 56), (dx - 96, cy_b)]
        draw.polygon(diamond, fill=(96, 36, 36, 255))
        draw.line(diamond + [diamond[0]], fill=(224, 184, 122, 255), width=7)
        draw.ellipse((dx - 15, cy_b - 15, dx + 15, cy_b + 15), fill=(242, 214, 154, 255))

    # 6. Elongated Directional Shadows + Darker Tight Contact Shadows
    shadow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow_layer)
    # Robot elongated directional shadow stretching toward lower-left corner
    sdraw.polygon([
        (320, 1615), (1410, 1600), (1050, 1930), (-120, 1935)
    ], fill=(56, 20, 18, 125))
    # Sock elongated directional shadow stretching toward lower-right corner
    sdraw.polygon([
        (2440, 1645), (3240, 1620), (3960, 1935), (2880, 1930)
    ], fill=(56, 20, 18, 125))
    # Tumbleweed soft ground shadow (floating slightly above it for mid-bounce!)
    sdraw.ellipse((1820, 1655, 2075, 1718), fill=(58, 22, 18, 125))
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(24))
    img = Image.alpha_composite(img, shadow_layer)

    # Tight darker contact shadows directly under each character
    contact = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(contact)
    cdraw.ellipse((190, 1650, 1445, 1815), fill=(36, 12, 12, 175))
    cdraw.ellipse((2380, 1680, 3340, 1835), fill=(36, 12, 12, 175))
    contact = contact.filter(ImageFilter.GaussianBlur(11))
    img = Image.alpha_composite(img, contact)
    draw = ImageDraw.Draw(img)

    # 7. TRAPPED MATCHING PARTNER SOCK under robot's front-right roller brush!
    vx, vy = 800, 1535
    rs = 1.12
    draw_trapped_partner_sock(img, vx, vy, rs, OUTLINE)
    draw = ImageDraw.Draw(img)

    # 8. LEFT FIGHTER: Intimidating Sheriff Robot Vacuum
    body_rx, body_ry = int(560 * rs), int(146 * rs)
    body_h = int(236 * rs)
    body_l, body_r = vx - body_rx, vx + body_rx
    body_top_y, body_bot_y = vy - body_h // 2, vy + body_h // 2

    # Cylinder lower body with brushed-metal horizontal gradient
    draw.ellipse((body_l, body_bot_y - body_ry, body_r, body_bot_y + body_ry), fill=(26, 72, 82, 255), outline=OUTLINE, width=17)
    side_pts = [(body_l, body_top_y), (body_r, body_top_y), (body_r, body_bot_y), (body_l, body_bot_y)]
    draw_gradient_polygon(img, side_pts, (20, 58, 68, 255), (48, 120, 130, 255), horizontal=True)

    # Subtle brushed-metal reflections & tiny battle-worn scratches on body
    metal_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mdraw = ImageDraw.Draw(metal_layer)
    # Brushed specular bands
    mdraw.polygon([(vx - int(325 * rs), body_top_y + 8), (vx - int(230 * rs), body_top_y + 8),
                   (vx - int(230 * rs), body_bot_y + 42), (vx - int(325 * rs), body_bot_y + 34)],
                  fill=(152, 224, 232, 62))
    mdraw.polygon([(vx - int(195 * rs), body_top_y + 8), (vx - int(162 * rs), body_top_y + 8),
                   (vx - int(162 * rs), body_bot_y + 48), (vx - int(195 * rs), body_bot_y + 45)],
                  fill=(182, 238, 244, 48))
    # Tiny battle-worn scratches on side bumper
    for sc in [
        [(vx - 440, vy + 28), (vx - 392, vy + 42)],
        [(vx - 432, vy + 46), (vx - 404, vy + 55)],
        [(vx - 110, vy + 92), (vx - 68, vy + 108)],
        [(vx - 98, vy + 114), (vx - 76, vy + 122)],
    ]:
        mdraw.line(sc, fill=(14, 34, 40, 175), width=5)
        mdraw.line([(sc[0][0], sc[0][1] + 4), (sc[1][0], sc[1][1] + 4)], fill=(184, 236, 240, 145), width=3)
    img = Image.alpha_composite(img, metal_layer)
    draw = ImageDraw.Draw(img)

    draw.line([(body_l, body_top_y), (body_l, body_bot_y)], fill=OUTLINE, width=17)
    draw.line([(body_r, body_top_y), (body_r, body_bot_y)], fill=OUTLINE, width=17)

    # Top deck with curved brushed-metal reflections, micro-scratches & golden rim light
    draw.ellipse((body_l, body_top_y - body_ry, body_r, body_top_y + body_ry), fill=(70, 154, 166, 255), outline=OUTLINE, width=17)
    draw.ellipse((body_l + 96, body_top_y - body_ry + 44, body_r - 96, body_top_y + body_ry - 44),
                 fill=(92, 178, 188, 255), outline=(40, 98, 110, 255), width=7)

    refl_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rdraw = ImageDraw.Draw(refl_layer)
    # Brushed-metal reflection arcs
    rdraw.arc((body_l + 46, body_top_y - body_ry + 20, body_r - 46, body_top_y + body_ry - 20),
              start=202, end=336, fill=(214, 248, 250, 120), width=26)
    rdraw.arc((body_l + 128, body_top_y - body_ry + 58, body_r - 128, body_top_y + body_ry - 58),
              start=196, end=278, fill=(228, 252, 255, 92), width=12)
    # Tiny battle-worn scratches on top deck
    rdraw.line([(vx + 280, body_top_y - 34), (vx + 332, body_top_y - 20)], fill=(34, 78, 86, 165), width=4)
    rdraw.line([(vx + 284, body_top_y - 30), (vx + 334, body_top_y - 16)], fill=(220, 250, 252, 140), width=3)
    # Thin warm golden rim lighting along sun-facing right edge of robot
    rdraw.arc((body_l + 9, body_top_y - body_ry + 9, body_r - 9, body_top_y + body_ry - 9),
              start=310, end=52, fill=(255, 224, 146, 235), width=16)
    rdraw.line([(body_r - 12, body_top_y + 10), (body_r - 12, body_bot_y - 8)], fill=(255, 220, 136, 215), width=11)
    img = Image.alpha_composite(img, refl_layer)
    draw = ImageDraw.Draw(img)

    # Dark front sensor visor shifted right
    visor_pts = [
        (vx - int(18 * rs), vy + int(16 * rs)),
        (vx + int(512 * rs), vy - int(26 * rs)),
        (vx + int(512 * rs), vy + int(134 * rs)),
        (vx - int(18 * rs), vy + int(176 * rs)),
    ]
    draw.polygon(visor_pts, fill=(16, 20, 30, 255))
    draw.line(visor_pts + [visor_pts[0]], fill=OUTLINE, width=13, joint="curve")

    # Cold, villainous glowing cyan eyes directed RIGHT with LOWERED INNER CORNERS!
    eye_glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    edraw = ImageDraw.Draw(eye_glow)
    eye1 = [
        (vx + int(110 * rs), vy + int(42 * rs)),   # outer left top (high)
        (vx + int(294 * rs), vy + int(84 * rs)),   # inner right top (LOWERED sharply!)
        (vx + int(272 * rs), vy + int(122 * rs)),  # inner right bottom
        (vx + int(146 * rs), vy + int(108 * rs)),  # outer left bottom
    ]
    eye2 = [
        (vx + int(334 * rs), vy + int(80 * rs)),   # inner left top (LOWERED sharply!)
        (vx + int(482 * rs), vy + int(18 * rs)),   # outer right top (high)
        (vx + int(468 * rs), vy + int(74 * rs)),   # outer right bottom
        (vx + int(348 * rs), vy + int(112 * rs)),  # inner left bottom
    ]
    edraw.polygon(eye1, fill=(88, 246, 255, 235))
    edraw.polygon(eye2, fill=(88, 246, 255, 235))
    eye_glow = eye_glow.filter(ImageFilter.GaussianBlur(24))
    img = Image.alpha_composite(img, eye_glow)
    draw = ImageDraw.Draw(img)
    draw.polygon(eye1, fill=(158, 253, 255, 255))
    draw.polygon(eye2, fill=(158, 253, 255, 255))

    # Golden Sheriff Star badge + crisp golden specular glint!
    sx_b, sy_b = vx - int(295 * rs), vy + int(112 * rs)
    draw_star(draw, sx_b, sy_b, int(88 * rs), int(42 * rs), 6,
              fill=(252, 210, 78, 255), outline=OUTLINE, width=10)
    draw.ellipse((sx_b - int(18 * rs), sy_b - int(18 * rs), sx_b + int(18 * rs), sy_b + int(18 * rs)),
                 fill=(255, 238, 162, 255))
    draw_sparkle(draw, sx_b + int(42 * rs), sy_b - int(44 * rs), int(40 * rs), int(10 * rs),
                 fill=(255, 252, 224, 245))

    # HIGHEST PRIORITY: Defined mechanical side-brush hub & 4 thicker (+25%) gunslinger-poised bristle clusters!
    hx, hy = body_r - 8, vy + int(50 * rs)
    # Soft cast shadow on rug below poised bristles
    bsh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bsdraw = ImageDraw.Draw(bsh)
    bsdraw.ellipse((hx + 38, hy + 116, hx + 290, hy + 170), fill=(52, 20, 16, 86))
    bsh = bsh.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img, bsh)
    draw = ImageDraw.Draw(img)

    # 4 distinct, +25% thicker curved bristle clusters with pronounced downward quick-draw hooks & individual bends
    # Drawn from rotor collar BEFORE hub cap so they seat cleanly inside the mechanical spinner!
    cluster_specs = [
        # (segs: list of 2 cubic Béziers for a subtle individual bend + pronounced downward tip curl, base_w)
        # Upper cluster (poised thumb-like arch hooking down)
        ([((hx + 42, hy - 14), (hx + 106, hy - 72), (hx + 176, hy - 78), (hx + 224, hy - 44)),
          ((hx + 224, hy - 44), (hx + 244, hy - 28), (hx + 250, hy - 8), (hx + 244, hy + 14))], 15.5),
        # Upper-mid cluster (longest index-like reach, crisp downward curl)
        ([((hx + 46, hy - 4), (hx + 126, hy - 38), (hx + 216, hy - 32), (hx + 266, hy + 8)),
          ((hx + 266, hy + 8), (hx + 286, hy + 26), (hx + 288, hy + 52), (hx + 276, hy + 72))], 16.5),
        # Lower-mid cluster (slightly steeper tension bend, curled tip hovering clear of trapped sock)
        ([((hx + 44, hy + 8), (hx + 116, hy + 4), (hx + 194, hy + 18), (hx + 236, hy + 58)),
          ((hx + 236, hy + 58), (hx + 250, hy + 74), (hx + 248, hy + 96), (hx + 234, hy + 112))], 15.5),
        # Lower cluster (compact tight curl, clearly separated above trapped sock)
        ([((hx + 38, hy + 18), (hx + 96, hy + 34), (hx + 156, hy + 54), (hx + 188, hy + 88)),
          ((hx + 188, hy + 88), (hx + 198, hy + 102), (hx + 194, hy + 118), (hx + 178, hy + 128))], 14.5),
    ]
    for segs, bw in cluster_specs:
        # 3 tightly bundled brush fibers per cluster (distinct vacuum-fiber texture + strong silhouette)
        for oy, col, w_mul in [
            (-7, (24, 18, 22, 255), 0.78),
            (0, (34, 24, 28, 255), 1.0),
            (7, (56, 44, 46, 240), 0.74),
        ]:
            shifted_segs = [tuple((p[0], p[1] + oy) for p in seg) for seg in segs]
            curve = bezier_chain(shifted_segs, steps=14)
            draw_tapered_curve(draw, curve, col, max(5, bw * w_mul), 3.5)
        # Subtle warm sunlit rim highlight along upper curve of each bristle cluster
        rim_segs = [tuple((p[0], p[1] - 6) for p in seg) for seg in segs]
        rim_curve = bezier_chain(rim_segs, steps=12)
        draw_tapered_curve(draw, rim_curve[:-4], (244, 206, 138, 135), 4.5, 1.5)

    # Detailed mechanical side-brush mount & beveled rotor hub on vacuum's right rim
    # Chassis mounting bracket
    draw.rounded_rectangle((hx - 32, hy - 30, hx + 22, hy + 30), radius=12, fill=(32, 42, 50, 255), outline=OUTLINE, width=10)
    draw.line([(hx - 14, hy - 20), (hx - 14, hy + 20)], fill=(74, 94, 106, 220), width=5)
    # Bristle collar ring
    draw.rounded_rectangle((hx + 14, hy - 22, hx + 58, hy + 22), radius=10, fill=(44, 56, 66, 255), outline=OUTLINE, width=9)
    # Beveled circular spinner hub + metallic center bolt + specular highlight
    draw.ellipse((hx - 2, hy - 30, hx + 58, hy + 30), fill=(58, 74, 86, 255), outline=OUTLINE, width=10)
    draw.arc((hx + 4, hy - 24, hx + 52, hy + 24), start=200, end=340, fill=(166, 198, 210, 190), width=6)
    draw.ellipse((hx + 13, hy - 15, hx + 43, hy + 15), fill=(36, 46, 54, 255), outline=OUTLINE, width=6)
    draw.ellipse((hx + 20, hy - 8, hx + 36, hy + 8), fill=(178, 202, 212, 255))

    # Robot Cowboy Hat tilted 6° CLOCKWISE (-6)
    robot_hat = render_cowboy_hat(
        scale=2.06 * rs,
        brim_top=(216, 136, 68, 255),
        brim_bot=(160, 90, 44, 255),
        crown_top=(184, 106, 52, 255),
        crown_bot=(122, 62, 34, 255),
        band_col=(74, 34, 22, 255),
        outline_col=OUTLINE,
        tilt_deg=-6.0,
        rim_side="right",
        flip=1,
        seed=101,
    )
    paste_centered(img, robot_hat, vx - int(22 * rs), vy - int(242 * rs))
    draw = ImageDraw.Draw(img)

    # 9. PRIORITY 4: Household Dust-Bunny Tumbleweed floating mid-bounce!
    tx, ty = 1955, 1520  # Floating slightly above its ground shadow at y=1686!

    # Three tapered curved horizontal motion lines (wind blowing left -> right)
    draw_tapered_curve(draw, cubic_bezier((tx - 385, ty - 28), (tx - 305, ty - 38), (tx - 225, ty - 32), (tx - 148, ty - 20), 16),
                       (120, 62, 42, 195), 3, 10)
    draw_tapered_curve(draw, cubic_bezier((tx - 315, ty + 16), (tx - 250, ty + 8), (tx - 190, ty + 12), (tx - 132, ty + 18), 16),
                       (120, 62, 42, 165), 2, 8)
    draw_tapered_curve(draw, cubic_bezier((tx - 245, ty + 54), (tx - 198, ty + 48), (tx - 160, ty + 50), (tx - 122, ty + 52), 14),
                       (120, 62, 42, 130), 2, 6)

    # Fluffy, airy multi-puff lint cloud + warm sunlit top rim
    lint_fuzz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lfdraw = ImageDraw.Draw(lint_fuzz)
    for _ in range(30):
        ang_f = rng.uniform(0, math.tau)
        dist_f = rng.uniform(0, 62)
        fx = tx + math.cos(ang_f) * dist_f
        fy = ty + math.sin(ang_f) * dist_f * 0.85
        fr = rng.randint(22, 48)
        puff_c = rng.choice([(154, 118, 94, 58), (186, 154, 126, 52), (124, 88, 68, 62)])
        lfdraw.ellipse((fx - fr, fy - fr, fx + fr, fy + fr), fill=puff_c)
    lfdraw.ellipse((tx - 78, ty - 84, tx + 74, ty + 6), fill=(255, 228, 162, 74))
    lint_fuzz = lint_fuzz.filter(ImageFilter.GaussianBlur(16))
    img = Image.alpha_composite(img, lint_fuzz)
    draw = ImageDraw.Draw(img)

    # Light, loosely tangled inner fibers (broken irregular arcs, not tight concentric spirals)
    for _ in range(24):
        p0 = (tx + rng.uniform(-54, 54), ty + rng.uniform(-46, 46))
        p1 = (p0[0] + rng.uniform(-58, 58), p0[1] + rng.uniform(-52, 52))
        p2 = (p1[0] + rng.uniform(-58, 58), p1[1] + rng.uniform(-52, 52))
        p3 = (tx + rng.uniform(-68, 68), ty + rng.uniform(-58, 58))
        strand = cubic_bezier(p0, p1, p2, p3, steps=16)
        col = rng.choice([
            (108, 72, 54, 210),
            (148, 110, 84, 200),
            (194, 160, 128, 195),
            (242, 212, 164, 175),
        ])
        draw.line(strand, fill=col, width=rng.randint(3, 6), joint="curve")

    # Fine, irregular, outward-curling stray flyaway fibers radiating off the dust bunny!
    for _ in range(28):
        ang = rng.uniform(0, math.tau)
        r_in = rng.uniform(22, 52)
        r_mid = r_in + rng.uniform(28, 54)
        r_out = r_mid + rng.uniform(22, 52)
        curl = rng.choice([-1, 1]) * rng.uniform(0.35, 0.85)
        p0 = (tx + math.cos(ang) * r_in, ty + math.sin(ang) * r_in * 0.88)
        p1 = (tx + math.cos(ang + curl * 0.3) * r_mid, ty + math.sin(ang + curl * 0.3) * r_mid * 0.88)
        p2 = (tx + math.cos(ang + curl * 0.85) * r_out, ty + math.sin(ang + curl * 0.85) * r_out * 0.88)
        p3 = (tx + math.cos(ang + curl * 1.35) * (r_out - 8), ty + math.sin(ang + curl * 1.35) * (r_out - 8) * 0.88)
        wisp = cubic_bezier(p0, p1, p2, p3, steps=14)
        w_col = rng.choice([
            (116, 80, 60, 195),
            (168, 132, 102, 185),
            (236, 204, 154, 180),
        ])
        draw_tapered_curve(draw, wisp, w_col, rng.randint(4, 6), 1)

    # 10. RIGHT FIGHTER: Standing Striped Sock (leaning slightly toward robot, curved knit!)
    ss = 1.10
    sx, sy = 2895, 1525
    SOCK_CREAM = (246, 229, 200, 255)
    SOCK_SHADE = (192, 164, 130, 255)
    SOCK_RED = (204, 54, 44, 255)
    SOCK_NAVY = (38, 64, 100, 255)

    # Slightly more forward-leaning upper body confronting the robot!
    sock_segs = [
        # Cuff top leaning forward/left
        ((sx - 216 * ss, sy - 486 * ss), (sx - 66 * ss, sy - 506 * ss),
         (sx + 98 * ss, sy - 498 * ss), (sx + 232 * ss, sy - 466 * ss)),
        # Back calf curving smoothly down to heel
        ((sx + 232 * ss, sy - 466 * ss), (sx + 280 * ss, sy - 275 * ss),
         (sx + 318 * ss, sy - 65 * ss), (sx + 336 * ss, sy + 95 * ss)),
        # Naturally rounded heel
        ((sx + 336 * ss, sy + 95 * ss), (sx + 344 * ss, sy + 205 * ss),
         (sx + 265 * ss, sy + 275 * ss), (sx + 135 * ss, sy + 272 * ss)),
        # Sole grounded on rug
        ((sx + 135 * ss, sy + 272 * ss), (sx - 60 * ss, sy + 274 * ss),
         (sx - 265 * ss, sy + 274 * ss), (sx - 418 * ss, sy + 256 * ss)),
        # Naturally curved upturned toe
        ((sx - 418 * ss, sy + 256 * ss), (sx - 540 * ss, sy + 236 * ss),
         (sx - 548 * ss, sy + 72 * ss), (sx - 408 * ss, sy + 32 * ss)),
        # Instep curving into compressed leaning ankle
        ((sx - 408 * ss, sy + 32 * ss), (sx - 282 * ss, sy - 4 * ss),
         (sx - 206 * ss, sy + 6 * ss), (sx - 190 * ss, sy - 74 * ss)),
        # Front shin leaning forward/left toward robot
        ((sx - 190 * ss, sy - 74 * ss), (sx - 182 * ss, sy - 205 * ss),
         (sx - 204 * ss, sy - 360 * ss), (sx - 216 * ss, sy - 486 * ss)),
    ]
    sock_pts = bezier_chain(sock_segs, steps=22)

    sock_mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sock_mask).polygon(sock_pts, fill=255)
    sock_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_gradient_polygon(sock_layer, sock_pts, SOCK_CREAM, SOCK_SHADE, horizontal=True)
    skdraw = ImageDraw.Draw(sock_layer)

    # Curved procedural knitted texture following the sock's leaning silhouette!
    for row_i in range(-22, 14):
        base_y = sy + row_i * 22 * ss
        lean_x = -row_i * 1.4 * ss
        knit_curve = cubic_bezier(
            (sx - 530 * ss + lean_x, base_y + 12 * ss),
            (sx - 180 * ss + lean_x, base_y - 10 * ss),
            (sx + 100 * ss + lean_x, base_y + 14 * ss),
            (sx + 340 * ss + lean_x, base_y + 26 * ss),
            steps=30,
        )
        for ki in range(0, len(knit_curve) - 2, 2):
            pA, pB = knit_curve[ki], knit_curve[ki + 1]
            mx, my = (pA[0] + pB[0]) * 0.5, (pA[1] + pB[1]) * 0.5 + 6 * ss
            skdraw.line([pA, (mx, my), pB], fill=(172, 142, 108, 62), width=3)

    # Curved red toe cap & heel patch
    skdraw.ellipse((sx - 565 * ss, sy + 18 * ss, sx - 285 * ss, sy + 295 * ss), fill=SOCK_RED, outline=OUTLINE, width=10)
    skdraw.ellipse((sx + 135 * ss, sy + 35 * ss, sx + 395 * ss, sy + 295 * ss), fill=SOCK_RED, outline=OUTLINE, width=10)

    # Matching RED - NAVY - RED cuff stripes following the leaning cuff curve!
    def draw_curved_stripe(y_off, h_px, color):
        top_c = cubic_bezier(
            (sx - 235 * ss, sy + (y_off - 6) * ss),
            (sx - 65 * ss, sy + (y_off + 12) * ss),
            (sx + 95 * ss, sy + (y_off + 14) * ss),
            (sx + 265 * ss, sy + (y_off + 8) * ss),
            steps=18,
        )
        bot_c = cubic_bezier(
            (sx + 265 * ss, sy + (y_off + h_px + 8) * ss),
            (sx + 95 * ss, sy + (y_off + h_px + 14) * ss),
            (sx - 65 * ss, sy + (y_off + h_px + 12) * ss),
            (sx - 235 * ss, sy + (y_off + h_px - 6) * ss),
            steps=18,
        )
        skdraw.polygon(top_c + bot_c, fill=color)

    draw_curved_stripe(-426, 36, SOCK_RED)
    draw_curved_stripe(-366, 34, SOCK_NAVY)
    draw_curved_stripe(-308, 36, SOCK_RED)

    # Natural compression folds around the leaning ankle
    for fold_pts, w_f in [
        (((sx - 186 * ss, sy - 58 * ss), (sx - 102 * ss, sy - 20 * ss), (sx - 24 * ss, sy - 10 * ss), (sx + 42 * ss, sy - 26 * ss)), 8),
        (((sx - 196 * ss, sy + 4 * ss), (sx - 108 * ss, sy + 38 * ss), (sx - 34 * ss, sy + 48 * ss), (sx + 28 * ss, sy + 30 * ss)), 7),
        (((sx - 245 * ss, sy + 46 * ss), (sx - 165 * ss, sy + 68 * ss), (sx - 92 * ss, sy + 72 * ss), (sx - 28 * ss, sy + 58 * ss)), 6),
        (((sx + 108 * ss, sy - 142 * ss), (sx + 178 * ss, sy - 124 * ss), (sx + 232 * ss, sy - 92 * ss), (sx + 280 * ss, sy - 68 * ss)), 7),
    ]:
        skdraw.line(cubic_bezier(*fold_pts, steps=14), fill=(156, 126, 92, 195), width=w_f, joint="curve")

    # Warm golden rim lighting along sun-facing left edge of standing sock
    left_rim = bezier_chain([sock_segs[4], sock_segs[5], sock_segs[6]], steps=16)
    skdraw.line(left_rim, fill=(255, 232, 160, 225), width=18, joint="curve")

    img.paste(sock_layer, (0, 0), sock_mask)
    draw = ImageDraw.Draw(img)
    # Stronger outer silhouette (variable line weight!)
    draw.line(sock_pts + [sock_pts[0]], fill=OUTLINE, width=17, joint="curve")

    # Anger + fear + determination eyes directed LEFT at the vacuum
    o_eye1 = [
        (sx - 178 * ss, sy - 216 * ss),
        (sx - 66 * ss, sy - 174 * ss),
        (sx - 80 * ss, sy - 122 * ss),
        (sx - 166 * ss, sy - 146 * ss),
    ]
    o_eye2 = [
        (sx - 26 * ss, sy - 174 * ss),
        (sx + 102 * ss, sy - 224 * ss),
        (sx + 90 * ss, sy - 146 * ss),
        (sx - 10 * ss, sy - 126 * ss),
    ]
    draw.polygon(o_eye1, fill=OUTLINE)
    draw.polygon(o_eye2, fill=OUTLINE)
    # Subtle tense brow-worry crease above eyes (anger + fear + determination)
    draw.line(cubic_bezier((sx - 152 * ss, sy - 236 * ss), (sx - 88 * ss, sy - 212 * ss),
                           (sx - 34 * ss, sy - 208 * ss), (sx + 48 * ss, sy - 236 * ss), 12),
              fill=(136, 106, 78, 195), width=6, joint="curve")

    # MUST KEEP: Single glossy blue nervous sweat droplet on the sock's temple!
    sbx, sby = sx + 158 * ss, sy - 224 * ss
    sweat_pts = bezier_chain([
        ((sbx, sby - 36 * ss), (sbx + 28 * ss, sby - 4 * ss), (sbx + 30 * ss, sby + 30 * ss), (sbx, sby + 38 * ss)),
        ((sbx, sby + 38 * ss), (sbx - 30 * ss, sby + 30 * ss), (sbx - 28 * ss, sby - 4 * ss), (sbx, sby - 36 * ss)),
    ], steps=12)
    draw.polygon(sweat_pts, fill=(134, 222, 255, 250))
    draw.line(sweat_pts + [sweat_pts[0]], fill=OUTLINE, width=7, joint="curve")
    draw.ellipse((sbx - 11 * ss, sby - 4 * ss, sbx - 1 * ss, sby + 13 * ss), fill=(248, 253, 255, 255))

    # Crimson Bandit Bandana with tails fluttering RIGHTWARD (matching the lint's left->right breeze!)
    tail1 = bezier_chain([
        ((sx + 230 * ss, sy - 86 * ss), (sx + 345 * ss, sy - 125 * ss), (sx + 435 * ss, sy - 108 * ss), (sx + 528 * ss, sy - 138 * ss)),
        ((sx + 528 * ss, sy - 138 * ss), (sx + 488 * ss, sy - 72 * ss), (sx + 468 * ss, sy - 46 * ss), (sx + 448 * ss, sy - 26 * ss)),
        ((sx + 448 * ss, sy - 26 * ss), (sx + 372 * ss, sy - 18 * ss), (sx + 304 * ss, sy - 10 * ss), (sx + 236 * ss, sy + 2 * ss)),
    ], steps=12)
    tail2 = bezier_chain([
        ((sx + 230 * ss, sy - 42 * ss), (sx + 332 * ss, sy - 24 * ss), (sx + 408 * ss, sy - 4 * ss), (sx + 492 * ss, sy + 14 * ss)),
        ((sx + 492 * ss, sy + 14 * ss), (sx + 446 * ss, sy + 52 * ss), (sx + 422 * ss, sy + 72 * ss), (sx + 398 * ss, sy + 84 * ss)),
        ((sx + 398 * ss, sy + 84 * ss), (sx + 332 * ss, sy + 58 * ss), (sx + 282 * ss, sy + 36 * ss), (sx + 216 * ss, sy + 16 * ss)),
    ], steps=12)
    draw_gradient_polygon(img, tail2, (174, 38, 36, 255), (124, 24, 26, 255), horizontal=True)
    draw = ImageDraw.Draw(img)
    draw.line(tail2 + [tail2[0]], fill=OUTLINE, width=12, joint="curve")
    draw_gradient_polygon(img, tail1, (218, 52, 46, 255), (166, 34, 34, 255), horizontal=True)
    draw = ImageDraw.Draw(img)
    draw.line(tail1 + [tail1[0]], fill=OUTLINE, width=12, joint="curve")

    bandana = bezier_chain([
        ((sx - 226 * ss, sy - 98 * ss), (sx - 38 * ss, sy - 82 * ss),
         (sx + 128 * ss, sy - 82 * ss), (sx + 276 * ss, sy - 100 * ss)),
        ((sx + 276 * ss, sy - 100 * ss), (sx + 258 * ss, sy + 12 * ss),
         (sx + 148 * ss, sy + 86 * ss), (sx + 18 * ss, sy + 132 * ss)),
        ((sx + 18 * ss, sy + 132 * ss), (sx - 108 * ss, sy + 96 * ss),
         (sx - 206 * ss, sy + 18 * ss), (sx - 226 * ss, sy - 98 * ss)),
    ], steps=16)
    draw_gradient_polygon(img, bandana, (226, 56, 48, 255), (166, 34, 34, 255), horizontal=True)
    draw = ImageDraw.Draw(img)
    b_rim = cubic_bezier((sx - 214 * ss, sy - 88 * ss), (sx - 194 * ss, sy + 8 * ss),
                         (sx - 102 * ss, sy + 80 * ss), (sx + 12 * ss, sy + 118 * ss), 14)
    draw.line(b_rim, fill=(255, 208, 140, 195), width=9, joint="curve")
    draw.line(bandana + [bandana[0]], fill=OUTLINE, width=14, joint="curve")
    b_trim = bezier_chain([
        ((sx - 184 * ss, sy - 66 * ss), (sx - 32 * ss, sy - 54 * ss),
         (sx + 106 * ss, sy - 54 * ss), (sx + 232 * ss, sy - 68 * ss)),
        ((sx + 232 * ss, sy - 68 * ss), (sx + 208 * ss, sy + 6 * ss),
         (sx + 116 * ss, sy + 58 * ss), (sx + 18 * ss, sy + 92 * ss)),
        ((sx + 18 * ss, sy + 92 * ss), (sx - 84 * ss, sy + 66 * ss),
         (sx - 164 * ss, sy + 12 * ss), (sx - 184 * ss, sy - 66 * ss)),
    ], steps=14)
    draw.line(b_trim + [b_trim[0]], fill=(248, 214, 166, 255), width=7, joint="curve")

    # Sock Cowboy Hat tilted 8° COUNTERCLOCKWISE (+8)
    sock_hat = render_cowboy_hat(
        scale=1.96 * ss,
        brim_top=(180, 102, 52, 255),
        brim_bot=(128, 66, 34, 255),
        crown_top=(146, 76, 40, 255),
        crown_bot=(92, 46, 26, 255),
        band_col=(56, 22, 18, 255),
        outline_col=OUTLINE,
        tilt_deg=8.0,
        rim_side="left",
        flip=-1,
        seed=202,
    )
    paste_centered(img, sock_hat, sx - int(4 * ss), sy - int(574 * ss))

    # 11. Floating warm dust particles — KEPT CLEAR of character faces & hats!
    mote_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mdraw = ImageDraw.Draw(mote_layer)
    face_exclusions = [
        (200, 1050, 1480, 1820),   # Robot + hat + trapped sock face
        (2350, 760, 3420, 1800),   # Standing sock + hat + face
    ]
    placed = 0
    attempts = 0
    while placed < 68 and attempts < 500:
        attempts += 1
        mx = rng.randint(1050, 2800)
        my = rng.randint(200, 1520)
        if any(x0 <= mx <= x1 and y0 <= my <= y1 for (x0, y0, x1, y1) in face_exclusions):
            continue
        mr = rng.randint(4, 10)
        ma = rng.randint(85, 205)
        mdraw.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(255, 244, 198, ma))
        placed += 1
    img = Image.alpha_composite(img, mote_layer)

    # 12. Gentle cinematic corner vignette (preserves center brightness & contrast)
    vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vdraw = ImageDraw.Draw(vig)
    # Soft dark warm-plum corner arcs
    vdraw.rectangle((0, 0, W, H), fill=(24, 10, 18, 72))
    vdraw.ellipse((240, 120, W - 240, H - 120), fill=(0, 0, 0, 0))
    vig = vig.filter(ImageFilter.GaussianBlur(240))
    img = Image.alpha_composite(img, vig)

    # Export crisp 1920x1080 PNG via 2x supersampling
    final_img = img.convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    final_img.save(output_path, "PNG")


if __name__ == "__main__":
    generate_duel_image("duel.png")
