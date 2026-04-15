"""
renderer.py - Pillow chart compositor for ShortSpecs
"""

import os
from PIL import Image, ImageDraw, ImageFont

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
VEHICLES_DIR  = os.path.join(BASE_DIR, "static", "vehicles")
FONTS_DIR     = os.path.join(BASE_DIR, "static", "fonts")
TEMPLATES_DIR = os.path.join(BASE_DIR, "static", "templates")
FONT_BOLD     = "Prompt-SemiBold.ttf"
FONT_REGULAR  = "Prompt-Regular.ttf"

# =============================================================================
#  LAYOUT CONFIG  ←  EDIT THIS SECTION ONLY
# =============================================================================

# ── Canvas ────────────────────────────────────────────────────────────────────
CANVAS_WIDTH   = 2200
BG_COLOR       = "#D8D8D8"

# ── Header bar ────────────────────────────────────────────────────────────────
HEADER_HEIGHT        = 128    # height of black title bar (px)
HEADER_FONT_SIZE     = 72     # chart title text size
SUBHEADER_FONT_SIZE  = 48     # "SIZE CHART" text size
HEADER_BG_COLOR      = "#111111"
HEADER_TITLE_COLOR   = "#FFFFFF"
HEADER_SUB_COLOR     = "#AAAAAA"

# ── Footer ────────────────────────────────────────────────────────────────────
FOOTER_HEIGHT    = 100
FOOTER_TEXT      = "SHORTSPECS"
FOOTER_FONT_SIZE = 48
FOOTER_COLOR     = "#AAAAAA"

# ── Row spacing ───────────────────────────────────────────────────────────────
ROW_TOP_PAD = 60    # gap between header and first car (px)
ROW_GAP     = 80    # gap between cars (px)

# ── Global layout shift ───────────────────────────────────────────────────────
# Shifts text + car + badges together as one unit.
# Positive = move right, negative = move left.
LAYOUT_OFFSET_X = 0    # positive = shift right, negative = shift left

# ── Car group ─────────────────────────────────────────────────────────────────
# All cars rear-align then the group is centered on canvas.
# Positive = shift right, negative = shift left.
CAR_GROUP_SHIFT_X = 110

# ── Left text column ──────────────────────────────────────────────────────────
TEXT_COL_CX          = 330   # horizontal center of all left-side text
TEXT_VERTICAL_OFFSET = -120  # offset from row vertical center (negative = above)
TEXT_BRAND_GAP       = 80    # gap after brand+model line
TEXT_TRIM_GAP        = 60    # gap after trim line

FONT_BRAND_SIZE = 56
FONT_MODEL_SIZE = 56
FONT_TRIM_SIZE  = 34
FONT_PRICE_SIZE = 57

TEXT_COLOR_BRAND = "#1A1A2E"
TEXT_COLOR_MODEL = "#1A1A2E"
TEXT_COLOR_TRIM  = "#777777"
TEXT_COLOR_PRICE = "#1A1A2E"

# ── Right badge column ────────────────────────────────────────────────────────
BADGE_PADDING_RIGHT = 90  # gap from canvas right edge to badge right edge (px)
BADGE_GAP           = 12    # vertical gap between badges (px)

# Badge template widths — must match your actual PNG files
BADGE_W         = 138   # range + 0-100 badge width
BADGE_W_BATTERY = 157   # battery badge width

# ── Divider line between rows ─────────────────────────────────────────────────
DIVIDER_COLOR     = "#CCCCCC"
DIVIDER_THICKNESS = 2

# ── Vertical rear-of-car line ─────────────────────────────────────────────────
REAR_LINE_ENABLED = False
REAR_LINE_COLOR   = (40, 40, 40)
REAR_LINE_OPACITY = 102   # 0 = invisible, 255 = solid  (102 ≈ 40%)

# =============================================================================
#  INTERNAL — template pixel zones (do not change)
# =============================================================================
RANGE_VALUE_START = 26 / 82
RANGE_VALUE_END   = 77 / 82
BATT_BAND_END     = 30 / 55
BATT_BAND_CY      = 15 / 55
BATT_BLACK_CY     = 42 / 55


# ── Font loader ───────────────────────────────────────────────────────────────
def load_font(name, size):
    try:
        return ImageFont.truetype(os.path.join(FONTS_DIR, name), size)
    except Exception:
        return ImageFont.load_default()


# ── Badge drawers ─────────────────────────────────────────────────────────────

def _badge_range(canvas, draw, x, y, value, unit):
    tmpl = Image.open(os.path.join(TEMPLATES_DIR, "range_template.png")).convert("RGBA")
    bh   = round(BADGE_W * tmpl.height / tmpl.width)
    tmpl = tmpl.resize((BADGE_W, bh), Image.LANCZOS)
    canvas.paste(tmpl, (x, y), tmpl)

    vz_s  = round(bh * RANGE_VALUE_START)
    vz_e  = round(bh * RANGE_VALUE_END)
    vz_h  = vz_e - vz_s
    vz_cy = y + vz_s + vz_h // 2

    f_val  = load_font(FONT_BOLD,    round(vz_h * 0.8))
    f_unit = load_font(FONT_REGULAR, round(vz_h * 0.3))

    vbbox = draw.textbbox((0, 0), value, font=f_val)
    ubbox = draw.textbbox((0, 0), unit,  font=f_unit)
    val_w = vbbox[2] - vbbox[0]
    unt_w = ubbox[2] - ubbox[0]
    sx = x + (BADGE_W - val_w - 4 - unt_w) // 2 - vbbox[0]

    val_y = vz_cy - (vbbox[1] + vbbox[3]) // 2
    unt_y = vz_cy - (ubbox[1] + ubbox[3]) // 2 + 8

    draw.text((sx, val_y),           value, fill="#111111", font=f_val)
    draw.text((sx + val_w + 4, unt_y), unit, fill="#555555", font=f_unit)
    return bh


def _badge_battery(canvas, draw, x, y, kwh, dc_kw, arch):
    name = "battery_red_template.png" if arch == 800 else "battery_grey_template.png"
    tmpl = Image.open(os.path.join(TEMPLATES_DIR, name)).convert("RGBA")
    bh   = round(BADGE_W_BATTERY * tmpl.height / tmpl.width)
    tmpl = tmpl.resize((BADGE_W_BATTERY, bh), Image.LANCZOS)
    canvas.paste(tmpl, (x, y), tmpl)

    band_h    = round(bh * BATT_BAND_END)
    black_top = y + band_h
    black_h   = bh - band_h

    f_kwh_val = load_font(FONT_BOLD,    round(band_h * 0.8))
    f_kwh_unt = load_font(FONT_REGULAR, round(band_h * 0.6))
    vbbox = draw.textbbox((0, 0), kwh,   font=f_kwh_val)
    ubbox = draw.textbbox((0, 0), "kWh", font=f_kwh_unt)
    val_w = vbbox[2] - vbbox[0]
    unt_w = ubbox[2] - ubbox[0]
    band_cy = y + round(bh * BATT_BAND_CY)
    sx    = x + (BADGE_W_BATTERY - val_w - 4 - unt_w) // 2 - vbbox[0]
    val_y = band_cy - (vbbox[1] + vbbox[3]) // 2
    draw.text((sx, val_y + 2),          kwh,   fill="#FFFFFF", font=f_kwh_val)
    draw.text((sx + val_w + 4, val_y + 9), "kWh", fill="#FFFFFF", font=f_kwh_unt)

    f_dc_val = load_font(FONT_BOLD,    round(black_h * 0.9))
    f_dc_lbl = load_font(FONT_REGULAR, round(black_h * 0.6))
    vbbox = draw.textbbox((0, 0), dc_kw, font=f_dc_val)
    ubbox = draw.textbbox((0, 0), "kW",  font=f_dc_lbl)
    lbbox = draw.textbbox((0, 0), "DC ", font=f_dc_lbl)
    val_w = vbbox[2] - vbbox[0]
    lbl_w = lbbox[2] - lbbox[0]
    unt_w = ubbox[2] - ubbox[0]
    black_cy = black_top + black_h // 2
    sx    = x + (BADGE_W_BATTERY - lbl_w - val_w - 4 - unt_w) // 2
    val_y = black_cy - (vbbox[1] + vbbox[3]) // 2
    lbl_y = black_cy - (lbbox[1] + lbbox[3]) // 2
    draw.text((sx,                     lbl_y + 1), "DC ",  fill="#AAAAAA", font=f_dc_lbl)
    draw.text((sx + lbl_w,             val_y),     dc_kw,  fill="#FFFFFF", font=f_dc_val)
    draw.text((sx + lbl_w + val_w + 4, lbl_y + 1), "kW",  fill="#AAAAAA", font=f_dc_lbl)
    return bh


def _badge_acc(canvas, draw, x, y, value, unit="s"):
    f_lbl = load_font(FONT_REGULAR, 32)
    f_val = load_font(FONT_BOLD,    48)
    f_unt = load_font(FONT_REGULAR, 24)

    lbl_h = 24
    draw.text((x + BADGE_W // 2, y + lbl_h // 2 + 15),
              "0-100", fill="#555555", font=f_lbl, anchor="mm")

    vbbox = draw.textbbox((0, 0), value, font=f_val)
    ubbox = draw.textbbox((0, 0), unit,  font=f_unt)
    val_w = vbbox[2] - vbbox[0]
    unt_w = ubbox[2] - ubbox[0]
    sx    = x + (BADGE_W - val_w - 3 - unt_w) // 2 - vbbox[0]
    val_y = y + lbl_h + 8
    draw.text((sx,           val_y),      value, fill="#1A1A2E", font=f_val)
    draw.text((sx + val_w + 3, val_y + 25), unit, fill="#555555", font=f_unt)
    return lbl_h + 8 + (vbbox[3] - vbbox[1]) + 8


# ── Main entry point ──────────────────────────────────────────────────────────

def render_chart(data):
    title    = data.get("title", "SIZE CHART")
    selected = data["selected"]

    vehicle_images = []
    for v in selected:
        p   = os.path.join(VEHICLES_DIR, v["image"])
        img = Image.open(p).convert("RGBA") if os.path.exists(p) \
              else Image.new("RGBA", (800, 300), (200, 200, 200, 80))
        vehicle_images.append(img)

    total_h  = sum(i.height for i in vehicle_images) + ROW_GAP * (len(selected) - 1)
    canvas_h = HEADER_HEIGHT + ROW_TOP_PAD + total_h + FOOTER_HEIGHT + ROW_GAP
    canvas   = Image.new("RGB", (CANVAS_WIDTH, canvas_h), BG_COLOR)
    draw     = ImageDraw.Draw(canvas)

    # Header
    draw.rectangle([0, 0, CANVAS_WIDTH, HEADER_HEIGHT], fill=HEADER_BG_COLOR)
    draw.text((BADGE_PADDING_RIGHT, HEADER_HEIGHT // 2), title,
              fill=HEADER_TITLE_COLOR,
              font=load_font(FONT_BOLD, HEADER_FONT_SIZE), anchor="lm")
    draw.text((CANVAS_WIDTH - BADGE_PADDING_RIGHT, HEADER_HEIGHT // 2), "SIZE CHART",
              fill=HEADER_SUB_COLOR,
              font=load_font(FONT_REGULAR, SUBHEADER_FONT_SIZE), anchor="rm")

    max_w       = max(i.width for i in vehicle_images)
    group_right = CANVAS_WIDTH // 2 + max_w // 2

    y = HEADER_HEIGHT + ROW_TOP_PAD
    for v, img in zip(selected, vehicle_images):
        _draw_row(draw, canvas, v, img, y, CANVAS_WIDTH, group_right)
        y += img.height + ROW_GAP

    # Footer
    draw.text((CANVAS_WIDTH // 2, canvas_h - FOOTER_HEIGHT // 2), FOOTER_TEXT,
              fill=FOOTER_COLOR,
              font=load_font(FONT_BOLD, FOOTER_FONT_SIZE), anchor="mm")
    return canvas


# ── Row drawer ────────────────────────────────────────────────────────────────

def _draw_row(draw, canvas, v, img, y, cw, group_right):
    img_x = group_right - img.width + CAR_GROUP_SHIFT_X + LAYOUT_OFFSET_X
    canvas.paste(img, (img_x, y), img)
    mid_y = y + img.height // 2

    # Vertical rear line
    if REAR_LINE_ENABLED:
        lx      = img_x + img.width
        strip   = Image.new("RGBA", (2, img.height), REAR_LINE_COLOR + (REAR_LINE_OPACITY,))
        bg_strip = canvas.crop((lx, y, lx + 2, y + img.height)).convert("RGBA")
        canvas.paste(Image.alpha_composite(bg_strip, strip).convert("RGB"), (lx, y))

    # Left text column
    f_brand = load_font(FONT_BOLD,    FONT_BRAND_SIZE)
    f_model = load_font(FONT_BOLD,    FONT_MODEL_SIZE)
    f_trim  = load_font(FONT_REGULAR, FONT_TRIM_SIZE)
    f_price = load_font(FONT_BOLD,    FONT_PRICE_SIZE)

    cx = TEXT_COL_CX + LAYOUT_OFFSET_X

    # Count how many trim rows will be drawn to vertically centre the block
    trims_left = v.get("trims_left") or (
        [{"name": v.get("trim", ""), "price": v.get("price", 0)}]
        if v.get("trim") or v.get("price") else []
    )
    n_trims      = len(trims_left)
    block_h      = TEXT_BRAND_GAP + n_trims * (TEXT_TRIM_GAP + TEXT_TRIM_GAP) - TEXT_TRIM_GAP // 2
    ty           = mid_y - block_h // 2 + TEXT_VERTICAL_OFFSET

    # Brand + Model on same line, centred
    bw = draw.textlength(v["brand"], font=load_font(FONT_REGULAR, FONT_BRAND_SIZE))
    mw = draw.textlength(v["model"], font=f_model)
    gx = cx - (bw + 14 + mw) // 2
    draw.text((gx,           ty), v["brand"], fill=TEXT_COLOR_BRAND,
              font=load_font(FONT_REGULAR, FONT_BRAND_SIZE))
    draw.text((gx + bw + 14, ty), v["model"], fill=TEXT_COLOR_MODEL, font=f_model)
    ty += TEXT_BRAND_GAP

    # Stack selected trims: TRIM NAME then price on next line
    for t in trims_left:
        name  = t.get("name", "")
        price = t.get("price", 0)
        if name:
            draw.text((cx, ty), name.upper(), fill=TEXT_COLOR_TRIM,
                      font=f_trim, anchor="mt")
            ty += TEXT_TRIM_GAP
        draw.text((cx, ty), f"{price:,} บาท",
                  fill=TEXT_COLOR_PRICE, font=f_price, anchor="mt")
        ty += TEXT_TRIM_GAP + 10  # gap between trim blocks

    # Badge column
    rx    = cw - BADGE_PADDING_RIGHT - BADGE_W
    tmpl_r = Image.open(os.path.join(TEMPLATES_DIR, "range_template.png"))
    tmpl_b = Image.open(os.path.join(TEMPLATES_DIR, "battery_grey_template.png"))
    bh_r   = round(BADGE_W * tmpl_r.height / tmpl_r.width)
    bh_b   = round(BADGE_W_BATTERY * tmpl_b.height / tmpl_b.width)

    # Badge visibility flags (default all shown)
    show_battery = v.get("show_battery", True)
    show_range   = v.get("show_range",   True)
    show_acc     = v.get("show_acc",     True)

    # Layout: [ Battery ] on top, [ Range ] [ 0-100 ] side by side below
    row2_w   = BADGE_W + BADGE_GAP + BADGE_W
    col_left = cw - BADGE_PADDING_RIGHT - row2_w + LAYOUT_OFFSET_X

    # Calculate total height of badge block based on what is visible
    total_bh = 0
    if show_battery:
        total_bh += bh_b
        if show_range or show_acc:
            total_bh += BADGE_GAP
    if show_range or show_acc:
        total_bh += bh_r

    by = mid_y - total_bh // 2

    # Row 1: Battery
    if show_battery:
        batt_x = col_left + (BADGE_W - BADGE_W_BATTERY) // 2
        _badge_battery(canvas, draw, batt_x, by,
                       str(v.get("battery_kwh", "?")),
                       str(v.get("dc_charging_kw", "?")),
                       int(v.get("voltage_arch", 400)))
        if show_range or show_acc:
            by += bh_b + BADGE_GAP

    # Row 2: Range left, 0-100 right
    if show_range:
        _badge_range(canvas, draw, col_left, by,
                     str(v.get("range_km", "?")), "km")
    if show_acc:
        _badge_acc(canvas, draw, col_left + BADGE_W + BADGE_GAP, by,
                   str(v.get("acceleration", "?")))

    # Divider line
    line_y = y + img.height + ROW_GAP // 2
    draw.line([(BADGE_PADDING_RIGHT, line_y), (cw - BADGE_PADDING_RIGHT, line_y)],
              fill=DIVIDER_COLOR, width=DIVIDER_THICKNESS)
