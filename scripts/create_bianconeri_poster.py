import argparse
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops


FONT_BAHN = "C:/Windows/Fonts/bahnschrift.ttf"
FONT_SEGOE = "C:/Windows/Fonts/segoeui.ttf"
FONT_SEGOE_BOLD = "C:/Windows/Fonts/segoeuib.ttf"

# Bianconeri + Electric Volt Design Tokens (synced with styles.css)
OBSIDIAN = (8, 9, 13)
CARD_DARK = (15, 18, 28)
PURE_WHITE = (255, 255, 255)
ELECTRIC_VOLT = (212, 255, 0)
MUTED_GRAY = (142, 155, 174)


def load_bahn(size, variation=b"Bold Condensed"):
    font = ImageFont.truetype(FONT_BAHN, size)
    try:
        font.set_variation_by_name(variation)
    except Exception:
        pass
    return font


def create_editorial_badge(img_path, size=(116, 116), bg_color=(255, 255, 255), border_color=(255, 255, 255, 120), pad=10, radius=10):
    src = Image.open(img_path).convert("RGBA")
    scale = 2
    w, h = size[0] * scale, size[1] * scale

    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([(0, 0), (w - 1, h - 1)], radius=radius * scale, fill=bg_color)

    max_w = size[0] - pad * 2
    max_h = size[1] - pad * 2
    src.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

    sw, sh = src.size
    ox = (size[0] - sw) // 2
    oy = (size[1] - sh) // 2

    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([(3, 3), (w - 4, h - 4)], radius=max(1, (radius - 1)) * scale, fill=255)
    mask = mask.resize(size, Image.Resampling.LANCZOS)
    card = card.resize(size, Image.Resampling.LANCZOS)

    content = Image.new("RGBA", size, (0, 0, 0, 0))
    content.paste(src, (ox, oy), src)
    clipped_alpha = ImageChops.multiply(content.split()[-1], mask)
    content.putalpha(clipped_alpha)
    card = Image.alpha_composite(card, content)

    # Crisp 1px architectural border
    bd_layer = Image.new("RGBA", size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(bd_layer)
    bd.rounded_rectangle([(0, 0), (size[0] - 1, size[1] - 1)], radius=radius, outline=border_color, width=2)
    return Image.alpha_composite(card, bd_layer)


def draw_spaced_text(draw, xy, text, font, fill, tracking=2):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        bbox = draw.textbbox((0, 0), ch, font=font)
        x += (bbox[2] - bbox[0]) + tracking
    return x


def measure_spaced_text(draw, text, font, tracking=2):
    if not text:
        return 0
    total = 0
    for i, ch in enumerate(text):
        bbox = draw.textbbox((0, 0), ch, font=font)
        total += (bbox[2] - bbox[0])
        if i < len(text) - 1:
            total += tracking
    return total


def build_bianconeri_poster(
    hero_path,
    out_path,
    left_team="ДОЗА АГРО",
    left_logo="img/shields/doza_agro.png",
    right_team="ФХНН-2",
    right_logo="smm/media/logo_fkhnn2_authentic.png",
    left_score="2",
    right_score="1",
    kicker="ПОБЕДА",
    sub_kicker="СЕРИЯ ХАРАКТЕРА • +3 ОЧКА",
    league_line="ЧЕМПИОНАТ НИЖНЕГО НОВГОРОДА • ПЕРВАЯ ЛИГА",
    meta_right="15 ТУР • 01.12.2026",
    banner_line="ВАЛИДОЛЬНАЯ ПОБЕДА • СТРОГО ОТ ОБОРОНЫ • +3 ОЧКА",
    footer_left="ФОК «ПРИОКСКИЙ» • 4-Е МЕСТО В ТАБЛИЦЕ (9 ОЧКОВ)",
    footer_right="МФК «ДОЗА АГРО»",
    highlight_left=True,
):
    W, H = 1080, 1350
    canvas = Image.new("RGBA", (W, H), OBSIDIAN + (255,))

    # 1. Load & fit Hero visual into 1080x1350 preserving aspect ratio
    hero = Image.open(hero_path).convert("RGBA")
    scale = max(W / hero.width, H / hero.height)
    nw, nh = int(hero.width * scale), int(hero.height * scale)
    hero = hero.resize((nw, nh), Image.Resampling.LANCZOS)
    hx = (nw - W) // 2
    hy = max(0, (nh - H) // 3)
    hero = hero.crop((hx, hy, hx + W, hy + H))
    canvas = Image.alpha_composite(canvas, hero)

    # 2. Subtle Juventus vertical tonal stripes along left/right editorial columns + top/bottom dark fades
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    # Subtle vertical architectural stripes (subtle Bianconeri DNA)
    stripe_w = 54
    for sx in range(0, W, stripe_w * 2):
        od.rectangle([(sx, 0), (sx + stripe_w, H)], fill=(255, 255, 255, 5))

    # Top editorial vignette (0..320)
    for y in range(320):
        a = int(242 * (1 - y / 320.0) ** 1.1)
        od.line([(0, y), (W, y)], fill=OBSIDIAN + (a,))

    # Smooth feathered radial shadow behind top-left kicker (no hard rectangle edges)
    kicker_shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ksd = ImageDraw.Draw(kicker_shadow)
    ksd.ellipse([(-140, 60), (540, 520)], fill=OBSIDIAN + (190,))
    kicker_shadow = kicker_shadow.filter(ImageFilter.GaussianBlur(75))
    overlay = Image.alpha_composite(overlay, kicker_shadow)

    # Bottom architectural fade (780..1350)
    for y in range(780, H):
        prog = (y - 780) / float(H - 780)
        a = int(248 * min(1.0, (prog * 1.15) ** 1.05))
        od.line([(0, y), (W, y)], fill=OBSIDIAN + (a,))

    canvas = Image.alpha_composite(canvas, overlay)
    draw = ImageDraw.Draw(canvas)

    # 3. Architectural Editorial Frame (Bianconeri Luxury Grid)
    margin = 32
    draw.rectangle([(margin, margin), (W - margin, H - margin)], outline=(255, 255, 255, 55), width=1)
    # Top-left Electric Volt architectural accent bar
    draw.rectangle([(margin, margin), (margin + 180, margin + 5)], fill=ELECTRIC_VOLT + (255,))
    # Bottom-right Electric Volt accent bar
    draw.rectangle([(W - margin - 180, H - margin - 5), (W - margin, H - margin)], fill=ELECTRIC_VOLT + (255,))

    # Fonts
    f_club_hdr = load_bahn(24, b"Bold Condensed")
    f_meta_hdr = ImageFont.truetype(FONT_SEGOE_BOLD, 14)
    f_kicker = load_bahn(118, b"Bold Condensed")
    f_pill = load_bahn(22, b"Bold Condensed")
    f_score = load_bahn(116, b"Bold Condensed")
    f_team = load_bahn(34, b"Bold Condensed")
    f_banner = load_bahn(25, b"Bold Condensed")
    f_footer = ImageFont.truetype(FONT_SEGOE_BOLD, 15)

    # 4. Top Masthead Bar
    pad_x = margin + 24
    top_y = margin + 20
    draw_spaced_text(draw, (pad_x, top_y), "МФК «ДОЗА АГРО»", f_club_hdr, PURE_WHITE, tracking=2)
    draw.text((pad_x, top_y + 30), league_line, font=f_meta_hdr, fill=MUTED_GRAY)

    # Right aligned match info
    m_w = measure_spaced_text(draw, meta_right, f_club_hdr, tracking=2)
    draw_spaced_text(draw, (W - pad_x - m_w, top_y), meta_right, f_club_hdr, ELECTRIC_VOLT, tracking=2)
    venue_str = "НИЖНИЙ НОВГОРОД"
    vw = draw.textbbox((0, 0), venue_str, font=f_meta_hdr)[2]
    draw.text((W - pad_x - vw, top_y + 30), venue_str, font=f_meta_hdr, fill=MUTED_GRAY)

    # Crisp white Bianconeri hairline separator
    draw.line([(pad_x, top_y + 62), (W - pad_x, top_y + 62)], fill=(255, 255, 255, 140), width=1)

    # 5. Editorial Status Pill & Giant Kicker in Top-Left Architectural Zone (keeps subject 100% clear)
    f_subkicker = load_bahn(24, b"SemiBold Condensed")
    pill_txt = "FULL TIME  •  ИТОГ МАТЧА"
    pw = measure_spaced_text(draw, pill_txt, f_pill, tracking=2)
    px = pad_x
    py = top_y + 94
    draw.rectangle([(px, py), (px + pw + 32, py + 34)], fill=ELECTRIC_VOLT + (255,))
    draw_spaced_text(draw, (px + 16, py + 5), pill_txt, f_pill, OBSIDIAN, tracking=2)

    # Giant Kicker ("ПОБЕДА") left-aligned below pill
    kicker_y = py + 46
    draw_spaced_text(draw, (px + 3, kicker_y + 4), kicker, f_kicker, (0, 0, 0, 190), tracking=4)
    draw_spaced_text(draw, (px, kicker_y), kicker, f_kicker, PURE_WHITE, tracking=4)

    # Crisp editorial sub-kicker accent line below ПОБЕДА
    if sub_kicker:
        sk_y = kicker_y + 124
        draw.rectangle([(px, sk_y + 4), (px + 4, sk_y + 24)], fill=ELECTRIC_VOLT + (255,))
        draw_spaced_text(draw, (px + 14, sk_y), sub_kicker, f_subkicker, (225, 232, 240), tracking=2)

    # 6. Lower-Third Bianconeri Architectural Scoreboard Plaque (Juve Match Ribbon Style)
    plaque_x1 = margin + 24
    plaque_x2 = W - margin - 24
    plaque_y1 = 918
    plaque_y2 = 1170

    plaque_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plaque_layer)
    # Frosted dark obsidian container
    pd.rectangle([(plaque_x1, plaque_y1), (plaque_x2, plaque_y2)], fill=CARD_DARK + (238,), outline=(255, 255, 255, 110), width=1)
    # Top 4px Electric Volt stripe on plaque
    pd.rectangle([(plaque_x1, plaque_y1), (plaque_x2, plaque_y1 + 5)], fill=ELECTRIC_VOLT + (255,))
    # Pure white bottom contrast strip (Juventus high-contrast signature bar)
    strip_y1 = plaque_y2 - 54
    pd.rectangle([(plaque_x1, strip_y1), (plaque_x2, plaque_y2)], fill=PURE_WHITE + (255,))
    canvas = Image.alpha_composite(canvas, plaque_layer)
    draw = ImageDraw.Draw(canvas)

    # Logos inside plaque
    badge_size = (116, 116)
    b_left = create_editorial_badge(left_logo, size=badge_size, bg_color=(254, 254, 254), border_color=ELECTRIC_VOLT + (235,), pad=0, radius=10)
    b_right = create_editorial_badge(right_logo, size=badge_size, bg_color=(255, 255, 255), border_color=(255, 255, 255, 160), pad=10, radius=10)

    mid_y = (plaque_y1 + 5 + strip_y1) // 2
    lx_center = plaque_x1 + 165
    rx_center = plaque_x2 - 165

    canvas.alpha_composite(b_left, (lx_center - badge_size[0] // 2, mid_y - badge_size[1] // 2 - 16))
    canvas.alpha_composite(b_right, (rx_center - badge_size[0] // 2, mid_y - badge_size[1] // 2 - 16))
    draw = ImageDraw.Draw(canvas)

    # Team names under shields
    lt_w = measure_spaced_text(draw, left_team, f_team, tracking=2)
    rt_w = measure_spaced_text(draw, right_team, f_team, tracking=2)
    draw_spaced_text(draw, (lx_center - lt_w // 2, mid_y + 46), left_team, f_team, PURE_WHITE, tracking=2)
    draw_spaced_text(draw, (rx_center - rt_w // 2, mid_y + 46), right_team, f_team, PURE_WHITE, tracking=2)

    # Center Score (e.g., "2 : 1" with winning digit in Electric Volt)
    sc_l_col = ELECTRIC_VOLT if highlight_left else PURE_WHITE
    sc_r_col = PURE_WHITE if highlight_left else ELECTRIC_VOLT

    w_l = draw.textbbox((0, 0), left_score, font=f_score)[2]
    w_col = draw.textbbox((0, 0), " : ", font=f_score)[2]
    w_r = draw.textbbox((0, 0), right_score, font=f_score)[2]
    total_sw = w_l + w_col + w_r
    sx = (W - total_sw) // 2
    sy = mid_y - 68

    draw.text((sx, sy), left_score, font=f_score, fill=sc_l_col)
    draw.text((sx + w_l, sy), " : ", font=f_score, fill=(170, 180, 195))
    draw.text((sx + w_l + w_col, sy), right_score, font=f_score, fill=sc_r_col)

    # High-contrast black-on-white Juventus banner line
    bw = measure_spaced_text(draw, banner_line, f_banner, tracking=2)
    draw_spaced_text(draw, ((W - bw) // 2, strip_y1 + 14), banner_line, f_banner, OBSIDIAN, tracking=2)

    # 7. Footer bar + Signature Bianconeri Triple-Stripe Mark (|||)
    foot_y = H - margin - 42
    draw.text((pad_x, foot_y), footer_left, font=f_footer, fill=MUTED_GRAY)

    # Signature triple stripe mark at bottom right
    mark_x = W - pad_x - 24
    mark_y = foot_y - 2
    draw.rectangle([(mark_x, mark_y), (mark_x + 4, mark_y + 20)], fill=PURE_WHITE)
    draw.rectangle([(mark_x + 9, mark_y), (mark_x + 13, mark_y + 20)], fill=ELECTRIC_VOLT)
    draw.rectangle([(mark_x + 18, mark_y), (mark_x + 22, mark_y + 20)], fill=PURE_WHITE)

    fr_w = draw.textbbox((0, 0), footer_right, font=f_footer)[2]
    draw.text((mark_x - 14 - fr_w, foot_y), footer_right, font=f_footer, fill=PURE_WHITE)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    canvas.convert("RGB").save(out_path, quality=95)
    print(f"Created Bianconeri editorial poster: {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create Juventus Bianconeri Editorial Club Poster")
    parser.add_argument("--hero", default="smm/media/2026-12-01_fkhnn2_victory_hero.jpg")
    parser.add_argument("--out", default="smm/media/2026-12-01_fkhnn2_victory_2_1.jpg")
    parser.add_argument("--left-team", default="ДОЗА АГРО")
    parser.add_argument("--left-logo", default="img/shields/doza_agro.png")
    parser.add_argument("--right-team", default="ФХНН-2")
    parser.add_argument("--right-logo", default="smm/media/logo_fkhnn2_authentic.png")
    parser.add_argument("--left-score", default="2")
    parser.add_argument("--right-score", default="1")
    parser.add_argument("--kicker", default="ПОБЕДА")
    parser.add_argument("--meta-right", default="15 ТУР • 01.12.2026")
    parser.add_argument("--banner", default="ВАЛИДОЛЬНАЯ ПОБЕДА • СТРОГО ОТ ОБОРОНЫ • +3 ОЧКА")
    parser.add_argument("--footer-left", default="ФОК «ПРИОКСКИЙ» • 4-Е МЕСТО В ТАБЛИЦЕ (9 ОЧКОВ)")
    args = parser.parse_args()

    build_bianconeri_poster(
        hero_path=args.hero,
        out_path=args.out,
        left_team=args.left_team,
        left_logo=args.left_logo,
        right_team=args.right_team,
        right_logo=args.right_logo,
        left_score=args.left_score,
        right_score=args.right_score,
        kicker=args.kicker,
        meta_right=args.meta_right,
        banner_line=args.banner,
        footer_left=args.footer_left,
    )
