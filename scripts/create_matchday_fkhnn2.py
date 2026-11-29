import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def create_authentic_card(img_path, size=(180, 180), border_color=(204, 255, 0), bg_color=(254, 254, 254), radius=22, trim=0, pad=10):
    src = Image.open(img_path).convert("RGBA")
    if trim > 0 and src.width > trim * 2 and src.height > trim * 2:
        src = src.crop((trim, trim, src.width - trim, src.height - trim))

    scale = 2
    w, h = size[0] * scale, size[1] * scale
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)

    draw.rounded_rectangle([(0, 0), (w - 1, h - 1)], radius=radius * scale, fill=bg_color)

    bw = 3 * scale
    for i in range(bw):
        draw.rounded_rectangle([(i, i), (w - 1 - i, h - 1 - i)], radius=(radius - i // 2) * scale, outline=border_color)

    card = card.resize(size, Image.Resampling.LANCZOS)

    max_w = size[0] - pad * 2
    max_h = size[1] - pad * 2
    src.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

    sw, sh = src.size
    ox = (size[0] - sw) // 2
    oy = (size[1] - sh) // 2

    mask = Image.new("L", (w, h), 0)
    m_draw = ImageDraw.Draw(mask)
    m_draw.rounded_rectangle([(bw, bw), (w - 1 - bw, h - 1 - bw)], radius=(radius - 2) * scale, fill=255)
    mask = mask.resize(size, Image.Resampling.LANCZOS)

    content = Image.new("RGBA", size, (0, 0, 0, 0))
    content.paste(src, (ox, oy), src)

    # Apply rounded mask to content's own alpha so we don't erase card's bg_color!
    c_alpha = content.split()[-1]
    from PIL import ImageChops
    clipped_alpha = ImageChops.multiply(c_alpha, mask)
    content.putalpha(clipped_alpha)

    card = Image.alpha_composite(card, content)
    return card

def build_poster(raw_path="smm/media/2026-12-01_fkhnn2_raw.jpg"):
    out_path = "smm/media/2026-12-01_fkhnn2_matchday.jpg"
    base = Image.open(raw_path).convert("RGBA")
    if base.size != (1024, 1024):
        base = base.resize((1024, 1024), Image.Resampling.LANCZOS)
    W, H = base.size

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d_ov = ImageDraw.Draw(overlay)

    # Top dark fade for crisp header & shields
    for y in range(430):
        alpha = int(205 * (1 - y / 430.0) ** 1.15)
        d_ov.line([(0, y), (W, y)], fill=(8, 10, 14, alpha))

    # Bottom dark fade for headline & match info
    for y in range(660, H):
        prog = (y - 660) / float(H - 660)
        alpha = int(245 * (prog ** 1.05))
        d_ov.line([(0, y), (W, y)], fill=(6, 8, 12, alpha))

    combined = Image.alpha_composite(base, overlay)
    draw = ImageDraw.Draw(combined)

    # Fonts
    font_pill = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 17)
    font_vs = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 62)
    font_tour = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 18)
    font_name = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 32)
    font_sub = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 15)
    font_headline = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 48)
    font_date = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 52)
    font_venue = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 20)
    font_note = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 17)

    # Top Neon Volt stripe
    draw.rectangle([(0, 0), (W, 5)], fill=(204, 255, 0))

    # Top Pill
    pill_text = "ЧЕМПИОНАТ НИЖНЕГО НОВГОРОДА • ПЕРВАЯ ЛИГА • 15 ТУР"
    p_box = draw.textbbox((0, 0), pill_text, font=font_pill)
    pw = p_box[2] - p_box[0]
    px = (W - pw) // 2
    py = 36
    draw.rounded_rectangle([(px - 22, py - 7), (px + pw + 22, py + 26)], radius=16, fill=(10, 12, 16, 230), outline=(204, 255, 0), width=1)
    draw.text((px, py - 2), pill_text, font=font_pill, fill=(204, 255, 0))

    # Logos (Note: Screen 1 lists ФХНН-2 vs Доза Агро, let's keep ФХНН-2 left & Доза Агро right, OR Доза left & ФХНН-2 right; user wrote "1.12 в 22:10 игра доза агро против фхнн-2" — let's put ДОЗА АГРО on the left with Neon Volt spotlight and ФХНН-2 on the right with crimson rim!)
    badge_size = (180, 180)
    # Use high-res 300x300 img/shields/doza_agro.png! No trim needed because img/shields/doza_agro.png is clean full-bleed 300x300!
    card_doza = create_authentic_card("img/shields/doza_agro.png", size=badge_size, border_color=(204, 255, 0), bg_color=(254, 254, 254), radius=22, trim=0, pad=0)
    card_fkhnn = create_authentic_card("smm/media/logo_fkhnn2_authentic.png", size=badge_size, border_color=(230, 40, 40), bg_color=(255, 255, 255), radius=22, trim=0, pad=14)

    glow_size = 240
    g_doza = Image.new("RGBA", (glow_size, glow_size), (0, 0, 0, 0))
    ImageDraw.Draw(g_doza).rounded_rectangle([(30, 30), (210, 210)], radius=26, fill=(204, 255, 0, 85))
    g_doza = g_doza.filter(ImageFilter.GaussianBlur(22))

    g_fkhnn = Image.new("RGBA", (glow_size, glow_size), (0, 0, 0, 0))
    ImageDraw.Draw(g_fkhnn).rounded_rectangle([(30, 30), (210, 210)], radius=26, fill=(235, 40, 40, 80))
    g_fkhnn = g_fkhnn.filter(ImageFilter.GaussianBlur(22))

    logo_y = 108
    doza_x = 120
    fkhnn_x = W - 120 - badge_size[0]

    combined.alpha_composite(g_doza, (doza_x - 30, logo_y - 30))
    combined.alpha_composite(g_fkhnn, (fkhnn_x - 30, logo_y - 30))
    combined.alpha_composite(card_doza, (doza_x, logo_y))
    combined.alpha_composite(card_fkhnn, (fkhnn_x, logo_y))

    draw = ImageDraw.Draw(combined)

    # Center VS
    vs_text = "VS"
    vs_box = draw.textbbox((0, 0), vs_text, font=font_vs)
    vs_w = vs_box[2] - vs_box[0]
    vs_x = (W - vs_w) // 2
    vs_y = logo_y + 42
    draw.text((vs_x + 3, vs_y + 4), vs_text, font=font_vs, fill=(0, 0, 0, 210))
    draw.text((vs_x, vs_y), vs_text, font=font_vs, fill=(204, 255, 0))

    # Matchday badge under VS
    m_text = "MATCHDAY"
    m_box = draw.textbbox((0, 0), m_text, font=font_tour)
    mw = m_box[2] - m_box[0]
    mx = (W - mw) // 2
    my = logo_y + 128
    draw.rounded_rectangle([(mx - 14, my - 4), (mx + mw + 14, my + 24)], radius=12, fill=(204, 255, 0))
    draw.text((mx, my - 2), m_text, font=font_tour, fill=(10, 12, 16))

    # Team labels under badges
    def draw_team_label(team_name, sub_name, x, sub_col):
        t_box = draw.textbbox((0, 0), team_name, font=font_name)
        s_box = draw.textbbox((0, 0), sub_name, font=font_sub)
        tw = t_box[2] - t_box[0]
        sbw = s_box[2] - s_box[0]

        cx = x + badge_size[0] // 2
        tx = cx - tw // 2
        subx = cx - sbw // 2

        pw_box = max(tw, sbw) + 28
        py_box = logo_y + badge_size[1] + 14
        draw.rounded_rectangle([(cx - pw_box // 2, py_box), (cx + pw_box // 2, py_box + 58)], radius=12, fill=(10, 12, 16, 225), outline=(255, 255, 255, 45), width=1)
        draw.text((tx, py_box + 4), team_name, font=font_name, fill=(255, 255, 255))
        draw.text((subx, py_box + 36), sub_name, font=font_sub, fill=sub_col)

    draw_team_label("ДОЗА АГРО", "комбикормовые заводы", doza_x, (175, 235, 225))
    draw_team_label("ФХНН-2", "Нижний Новгород", fkhnn_x, (255, 160, 160))

    # Bottom Section
    bot_y = 722

    # Big Date & Time
    dt_text = "1 ДЕКАБРЯ  |  22:10"
    dt_box = draw.textbbox((0, 0), dt_text, font=font_date)
    dtw = dt_box[2] - dt_box[0]
    draw.text(((W - dtw) // 2 + 2, bot_y + 3), dt_text, font=font_date, fill=(0, 0, 0, 210))
    draw.text(((W - dtw) // 2, bot_y), dt_text, font=font_date, fill=(204, 255, 0))

    # Venue pill
    v_text = "ФОК «ПРИОКСКИЙ» • НИЖНИЙ НОВГОРОД • ВХОД СВОБОДНЫЙ"
    v_box = draw.textbbox((0, 0), v_text, font=font_venue)
    vw = v_box[2] - v_box[0]
    vx = (W - vw) // 2
    vy = bot_y + 68
    draw.rounded_rectangle([(vx - 20, vy - 6), (vx + vw + 20, vy + 28)], radius=14, fill=(12, 15, 20, 225), outline=(255, 255, 255, 50), width=1)
    draw.text((vx, vy - 1), v_text, font=font_venue, fill=(255, 255, 255))

    # White Bianconeri divider
    div_y = vy + 44
    draw.line([(160, div_y), (W - 160, div_y)], fill=(255, 255, 255, 200), width=2)

    # Tournament stakes punchline (shows hunger without cheesy slogans)
    hl_text = "ШАГ ДО ТОП-4 • ВРЕМЯ ЗАБИРАТЬ СВОЁ"
    h_box = draw.textbbox((0, 0), hl_text, font=font_headline)
    # Resize headline slightly if wide
    if (h_box[2] - h_box[0]) > W - 100:
        font_headline = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 40)
        h_box = draw.textbbox((0, 0), hl_text, font=font_headline)
    hw = h_box[2] - h_box[0]
    draw.text(((W - hw) // 2, div_y + 14), hl_text, font=font_headline, fill=(255, 255, 255))

    note_text = "6-е место (6 очков) против 4-го места (7 очков) • Возвращаемся в гонку за призы"
    n_box = draw.textbbox((0, 0), note_text, font=font_note)
    nw = n_box[2] - n_box[0]
    draw.text(((W - nw) // 2, div_y + 70), note_text, font=font_note, fill=(204, 255, 0))

    # Footer
    foot_text = "МФК «ДОЗА АГРО» • ГРУППА А"
    f_box = draw.textbbox((0, 0), foot_text, font=font_pill)
    fw = f_box[2] - f_box[0]
    draw.text(((W - fw) // 2, H - 40), foot_text, font=font_pill, fill=(135, 145, 160))

    combined.convert("RGB").save(out_path, quality=96)
    print("Generated:", out_path)

if __name__ == "__main__":
    build_poster()
