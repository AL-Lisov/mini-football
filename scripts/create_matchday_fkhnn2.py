import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import numpy as np

def create_authentic_card(img_path, size=(172, 172), border_color=(204, 255, 0), bg_color=(254, 254, 254), radius=18, pad=0):
    src = Image.open(img_path).convert("RGBA")
    scale = 2
    w, h = size[0] * scale, size[1] * scale
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)

    draw.rounded_rectangle([(0, 0), (w - 1, h - 1)], radius=radius * scale, fill=bg_color)

    if pad > 0:
        max_w = size[0] - pad * 2
        max_h = size[1] - pad * 2
        src.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    else:
        src = src.resize(size, Image.Resampling.LANCZOS)

    sw, sh = src.size
    ox = (size[0] - sw) // 2
    oy = (size[1] - sh) // 2

    mask = Image.new("L", (w, h), 0)
    m_draw = ImageDraw.Draw(mask)
    m_draw.rounded_rectangle([(4, 4), (w - 5, h - 5)], radius=(radius - 1) * scale, fill=255)
    mask = mask.resize(size, Image.Resampling.LANCZOS)

    card = card.resize(size, Image.Resampling.LANCZOS)
    content = Image.new("RGBA", size, (0, 0, 0, 0))
    content.paste(src, (ox, oy), src)

    clipped_alpha = ImageChops.multiply(content.split()[-1], mask)
    content.putalpha(clipped_alpha)
    card = Image.alpha_composite(card, content)

    # Draw crisp glowing border on top at 2x then downsample
    border_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border_layer)
    bw = 3 * scale
    for i in range(bw):
        bd.rounded_rectangle([(i, i), (w - 1 - i, h - 1 - i)], radius=(radius - i // 2) * scale, outline=border_color + (255,))
    border_layer = border_layer.resize(size, Image.Resampling.LANCZOS)

    card = Image.alpha_composite(card, border_layer)
    return card

def create_floor_reflection(card_img, glow_color, height_ratio=0.78):
    w, h = card_img.size
    refl_h = int(h * height_ratio)
    flipped = card_img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).crop((0, 0, w, refl_h))

    # Slight vertical squash / blur to mimic glossy wood floor reflection
    flipped = flipped.filter(ImageFilter.GaussianBlur(3.5))

    arr = np.array(flipped, dtype=float)
    # Fade alpha vertically from ~0.38 down to 0
    y_grad = np.linspace(0.36, 0.0, refl_h)[:, None]
    # Add subtle horizontal wood-grain ripple
    x_ripple = 0.85 + 0.15 * np.sin(np.linspace(0, 14, refl_h))[:, None]
    arr[:, :, 3] = arr[:, :, 3] * y_grad * x_ripple
    refl = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    # Add colored floor glow pool
    pool = Image.new("RGBA", (w + 60, refl_h + 40), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pool)
    pd.ellipse([(15, 0), (w + 45, refl_h + 15)], fill=glow_color + (55,))
    pool = pool.filter(ImageFilter.GaussianBlur(18))

    out = Image.new("RGBA", (w + 60, refl_h + 40), (0, 0, 0, 0))
    out.alpha_composite(pool, (0, 0))
    out.alpha_composite(refl, (30, 8))
    return out

def render_brushed_steel_text(text, font):
    # Measure text with padding
    dummy = Image.new("L", (10, 10), 0)
    d = ImageDraw.Draw(dummy)
    bbox = d.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad = 30
    W, H = tw + pad * 2, th + pad * 2

    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=255)

    # Brushed steel texture: metallic gradient + subtle vertical/horizontal micro-grain
    rng = np.random.default_rng(42)
    y_norm = np.linspace(0, 1, H)[:, None]
    # Classic silver chrome sheen curve
    sheen = 175 + 60 * np.sin(y_norm * np.pi * 2.2) + 20 * np.cos(y_norm * np.pi * 5.0)
    grain = rng.normal(0, 9, (H, W))
    # Stretch grain horizontally slightly for brushed steel look
    grain_img = Image.fromarray(np.clip(128 + grain, 0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur((4, 0)))
    grain_arr = (np.array(grain_img, dtype=float) - 128.0) * 1.4

    steel = np.clip(sheen + grain_arr, 70, 252)

    # 3D bevel from mask gradient
    alpha_f = np.array(mask, dtype=float) / 255.0
    dx = np.roll(alpha_f, 1, axis=1) - np.roll(alpha_f, -1, axis=1)
    dy = np.roll(alpha_f, 1, axis=0) - np.roll(alpha_f, -1, axis=0)
    bevel = np.clip((-0.6 * dx - 0.8 * dy) * 75.0, -65, 65)

    final_lum = np.clip(steel + bevel, 40, 255).astype(np.uint8)
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, 0] = final_lum
    rgba[:, :, 1] = np.clip(final_lum.astype(int) + 3, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip(final_lum.astype(int) + 7, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.array(mask)

    metal_layer = Image.fromarray(rgba)

    # Soft drop shadow
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow_alpha = mask.filter(ImageFilter.GaussianBlur(7))
    shadow_arr = np.zeros((H, W, 4), dtype=np.uint8)
    shadow_arr[:, :, 3] = (np.array(shadow_alpha, dtype=float) * 0.82).astype(np.uint8)
    shadow = Image.fromarray(shadow_arr)

    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 7))
    out.alpha_composite(metal_layer, (0, 0))
    return out

def build_poster():
    raw_path = "smm/media/2026-12-01_fkhnn2_raw.jpg"
    out_path = "smm/media/2026-12-01_fkhnn2_matchday.jpg"

    base = Image.open(raw_path).convert("RGBA")
    if base.size != (1024, 1024):
        base = base.resize((1024, 1024), Image.Resampling.LANCZOS)
    W, H = base.size

    # Very light top/bottom vignette to keep arena atmosphere intact
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d_ov = ImageDraw.Draw(overlay)
    for y in range(130):
        alpha = int(120 * (1 - y / 130.0))
        d_ov.line([(0, y), (W, y)], fill=(6, 8, 10, alpha))
    for y in range(840, H):
        prog = (y - 840) / float(H - 840)
        alpha = int(185 * (prog ** 1.1))
        d_ov.line([(0, y), (W, y)], fill=(6, 8, 10, alpha))

    combined = Image.alpha_composite(base, overlay)
    draw = ImageDraw.Draw(combined)

    # Fonts
    font_pill = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 19)
    font_vs = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 128)
    font_date = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 28)
    font_venue = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 21)

    # 1. Top Frosted Glass Pill (exact minimalist style of Gemini_Generated_Image_7b8k447b8k447b8k)
    pill_text = "ЧЕМПИОНАТ НИЖНЕГО НОВГОРОДА • ПЕРВАЯ ЛИГА • 15 ТУР"
    p_box = draw.textbbox((0, 0), pill_text, font=font_pill)
    pw = p_box[2] - p_box[0]
    ph = p_box[3] - p_box[1]
    px = (W - pw) // 2
    py = 44

    pill_bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill_bg)
    pd.rounded_rectangle([(px - 26, py - 10), (px + pw + 26, py + ph + 12)], radius=22, fill=(14, 17, 22, 180), outline=(210, 220, 230, 120), width=1)
    combined = Image.alpha_composite(combined, pill_bg)
    draw = ImageDraw.Draw(combined)
    draw.text((px, py - 2), pill_text, font=font_pill, fill=(235, 240, 245))

    # 2. Glowing Club Cards positioned cleanly in mid-frame flanking the ball, with parquet floor reflections!
    badge_size = (176, 176)
    card_doza = create_authentic_card("img/shields/doza_agro.png", size=badge_size, border_color=(204, 255, 0), bg_color=(254, 254, 254), radius=16, pad=0)
    card_fkhnn = create_authentic_card("smm/media/logo_fkhnn2_authentic.png", size=badge_size, border_color=(245, 45, 45), bg_color=(255, 255, 255), radius=16, pad=14)

    # Outer glow halos
    glow_size = 246
    g_doza = Image.new("RGBA", (glow_size, glow_size), (0, 0, 0, 0))
    ImageDraw.Draw(g_doza).rounded_rectangle([(35, 35), (211, 211)], radius=20, fill=(204, 255, 0, 115))
    g_doza = g_doza.filter(ImageFilter.GaussianBlur(18))

    g_fkhnn = Image.new("RGBA", (glow_size, glow_size), (0, 0, 0, 0))
    ImageDraw.Draw(g_fkhnn).rounded_rectangle([(35, 35), (211, 211)], radius=20, fill=(245, 45, 45, 115))
    g_fkhnn = g_fkhnn.filter(ImageFilter.GaussianBlur(18))

    # Floor reflections
    refl_doza = create_floor_reflection(card_doza, (204, 255, 0))
    refl_fkhnn = create_floor_reflection(card_fkhnn, (245, 45, 45))

    logo_y = 480
    doza_x = 122
    fkhnn_x = W - 122 - badge_size[0]

    # Composite reflections onto floor first
    combined.alpha_composite(refl_doza, (doza_x - 30, logo_y + badge_size[1] - 2))
    combined.alpha_composite(refl_fkhnn, (fkhnn_x - 30, logo_y + badge_size[1] - 2))

    # Composite glows & cards
    combined.alpha_composite(g_doza, (doza_x - 35, logo_y - 35))
    combined.alpha_composite(g_fkhnn, (fkhnn_x - 35, logo_y - 35))
    combined.alpha_composite(card_doza, (doza_x, logo_y))
    combined.alpha_composite(card_fkhnn, (fkhnn_x, logo_y))

    # 3. Brushed 3D Metallic "VS" floating above the ball
    vs_img = render_brushed_steel_text("VS", font_vs)
    vs_x = (W - vs_img.width) // 2
    vs_y = 398
    combined.alpha_composite(vs_img, (vs_x, vs_y))

    draw = ImageDraw.Draw(combined)

    # 4. Ultra-clean minimal footer info (Date/Time + Venue)
    dt_text = "1 ДЕКАБРЯ  •  22:10"
    dt_box = draw.textbbox((0, 0), dt_text, font=font_date)
    dtw = dt_box[2] - dt_box[0]
    draw.text(((W - dtw) // 2 + 1, 898), dt_text, font=font_date, fill=(0, 0, 0, 180))
    draw.text(((W - dtw) // 2, 896), dt_text, font=font_date, fill=(235, 240, 245))

    venue_text = "ФОК «ПРИОКСКИЙ»"
    v_box = draw.textbbox((0, 0), venue_text, font=font_venue)
    vw = v_box[2] - v_box[0]
    draw.text(((W - vw) // 2, 944), venue_text, font=font_venue, fill=(175, 185, 195))

    combined.convert("RGB").save(out_path, quality=96)
    print("Generated minimalist matchday poster:", out_path)

if __name__ == "__main__":
    build_poster()
