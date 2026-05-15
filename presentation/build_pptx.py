"""
NightOwls — generate the project presentation .pptx.
Run:  python3 build_pptx.py
Output: NightOwls_Presentation.pptx in the same directory.
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(HERE, "cau_logo.png")
OUT  = os.path.join(HERE, "NightOwls_Presentation.pptx")

# --- Brand palette (CAU black/gold + dashboard accents) -------------------
BG       = RGBColor(0x0F, 0x11, 0x15)     # near-black background
PANEL    = RGBColor(0x18, 0x1C, 0x23)     # slightly lighter panel
PANEL2   = RGBColor(0x20, 0x25, 0x2E)
GOLD     = RGBColor(0xC5, 0x8E, 0x15)     # CAU gold
GOLD_LT  = RGBColor(0xE6, 0xB0, 0x3A)
TEXT     = RGBColor(0xE8, 0xE8, 0xEA)
MUTED    = RGBColor(0x9A, 0xA1, 0xAE)
GOOD     = RGBColor(0x5B, 0xE5, 0x84)
BAD      = RGBColor(0xFF, 0x66, 0x63)
WARN     = RGBColor(0xF0, 0xB4, 0x00)
ACCENT   = RGBColor(0x4E, 0xA3, 0xFF)

FONT = "Calibri"

# 16:9 widescreen
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

prs = Presentation()
prs.slide_width  = SLIDE_W
prs.slide_height = SLIDE_H

BLANK = prs.slide_layouts[6]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def set_solid(shape, rgb):
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb


def no_line(shape):
    shape.line.fill.background()


def add_bg(slide, rgb=BG):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
    set_solid(bg, rgb)
    no_line(bg)
    return bg


def add_text(slide, x, y, w, h, text, *,
             size=18, bold=False, color=TEXT, align=PP_ALIGN.LEFT,
             font=FONT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def add_bullets(slide, x, y, w, h, items, *,
                size=18, color=TEXT, bullet_color=GOLD, line_spacing=1.2,
                font=FONT):
    """items: list of strings OR list of (text, level) tuples."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)

    for i, item in enumerate(items):
        if isinstance(item, tuple):
            text, level = item
        else:
            text, level = item, 0

        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.line_spacing = line_spacing
        p.level = level

        # Bullet glyph (gold) + space + text
        marker = p.add_run()
        marker.text = ("    " * level) + ("• " if level == 0 else "– ")
        marker.font.name = font
        marker.font.size = Pt(size)
        marker.font.color.rgb = bullet_color
        marker.font.bold = True

        body = p.add_run()
        body.text = text
        body.font.name = font
        body.font.size = Pt(size)
        body.font.color.rgb = color
    return tb


def add_section_header(slide, number, title, presenter=None):
    """Top bar with slide number, title, presenter tag."""
    # Gold accent bar (left edge)
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.55), Inches(0.18), Inches(0.85))
    set_solid(bar, GOLD)
    no_line(bar)

    # Number
    add_text(slide, Inches(0.45), Inches(0.55), Inches(1.0), Inches(0.5),
             f"{number:02d}", size=36, bold=True, color=GOLD, font=FONT)
    # Title
    add_text(slide, Inches(1.45), Inches(0.6), Inches(9.5), Inches(0.7),
             title, size=30, bold=True, color=TEXT, font=FONT)
    # Presenter tag (top-right pill)
    if presenter:
        pill_w = Inches(2.7)
        pill_h = Inches(0.42)
        px = SLIDE_W - pill_w - Inches(0.55)
        py = Inches(0.62)
        pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px, py, pill_w, pill_h)
        set_solid(pill, PANEL2)
        pill.line.color.rgb = GOLD
        pill.line.width = Pt(0.75)
        tf = pill.text_frame
        tf.margin_left = tf.margin_right = Emu(0)
        tf.margin_top = tf.margin_bottom = Emu(0)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = f"Presenter: {presenter}"
        r.font.name = FONT
        r.font.size = Pt(11)
        r.font.bold = True
        r.font.color.rgb = TEXT

    # Footer line + footer text
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.5), SLIDE_H - Inches(0.55),
        SLIDE_W - Inches(1.0), Emu(9525))
    set_solid(line, GOLD)
    no_line(line)
    add_text(slide, Inches(0.5), SLIDE_H - Inches(0.45),
             SLIDE_W - Inches(1.0), Inches(0.4),
             "NightOwls — ESP32 Vehicle Tracker  ·  Central Asian University  ·  6 May 2026",
             size=10, color=MUTED)


def add_speaker_notes(slide, text):
    notes = slide.notes_slide.notes_text_frame
    notes.text = text


def add_box(slide, x, y, w, h, *, fill=PANEL, line=GOLD, line_w=0.75):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    set_solid(box, fill)
    box.line.color.rgb = line
    box.line.width = Pt(line_w)
    return box


def add_block(slide, x, y, w, h, label, sublabel=None, *,
              fill=PANEL, border=GOLD, label_size=14, sub_size=10):
    """A labeled rounded box used in block diagrams."""
    box = add_box(slide, x, y, w, h, fill=fill, line=border, line_w=1.0)
    tf = box.text_frame
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name = FONT
    r.font.size = Pt(label_size)
    r.font.bold = True
    r.font.color.rgb = TEXT
    if sublabel:
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run()
        r2.text = sublabel
        r2.font.name = FONT
        r2.font.size = Pt(sub_size)
        r2.font.color.rgb = MUTED
    return box


def add_arrow(slide, x1, y1, x2, y2, *, color=GOLD, width=1.5):
    line = slide.shapes.add_connector(1, x1, y1, x2, y2)
    line.line.color.rgb = color
    line.line.width = Pt(width)
    # End arrow head
    ln = line.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"),
                            {"type": "triangle", "w": "med", "len": "med"})
    return line


def add_pill(slide, x, y, w, h, text, color):
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    set_solid(pill, PANEL2)
    pill.line.color.rgb = color
    pill.line.width = Pt(1.0)
    tf = pill.text_frame
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = color


def add_placeholder_image(slide, x, y, w, h, label):
    box = add_box(slide, x, y, w, h, fill=PANEL2, line=MUTED, line_w=0.5)
    tf = box.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = f"[ {label} ]"
    r.font.name = FONT
    r.font.size = Pt(13)
    r.font.italic = True
    r.font.color.rgb = MUTED


# ===========================================================================
# SLIDE 1 — TITLE
# ===========================================================================
def slide_title():
    s = prs.slides.add_slide(BLANK)
    add_bg(s)

    # CAU logo (top-center)
    if os.path.exists(LOGO):
        s.shapes.add_picture(LOGO, Inches(4.4), Inches(0.45),
                             width=Inches(4.5))

    # Project title
    add_text(s, Inches(0.5), Inches(2.4), Inches(12.3), Inches(0.9),
             "NightOwls", size=64, bold=True, color=GOLD,
             align=PP_ALIGN.CENTER)
    add_text(s, Inches(0.5), Inches(3.25), Inches(12.3), Inches(0.7),
             "ESP32-Based Vehicle Tracker", size=32, bold=True,
             color=TEXT, align=PP_ALIGN.CENTER)
    add_text(s, Inches(0.5), Inches(3.85), Inches(12.3), Inches(0.45),
             "Real-time GPS · Motion-aware geofencing · Live web dashboard",
             size=16, color=MUTED, align=PP_ALIGN.CENTER)

    # Member grid
    members = [
        ("Tohirov Hikmatillo", "230272"),
        ("Bo'taboyev Sherzod", "230804"),
        ("Mamadaliyev Fozil",  "230336"),
        ("Choriyev Mirjalol",  "230234"),
    ]
    grid_y = Inches(4.7)
    card_w = Inches(2.85)
    card_h = Inches(1.05)
    gap    = Inches(0.15)
    total_w = card_w * 4 + gap * 3
    start_x = (SLIDE_W - total_w) / 2
    for i, (name, sid) in enumerate(members):
        x = start_x + i * (card_w + gap)
        card = add_box(s, x, grid_y, card_w, card_h, fill=PANEL, line=GOLD)
        tf = card.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = Inches(0.1)
        tf.margin_right = Inches(0.1)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = name
        r.font.name = FONT; r.font.size = Pt(14); r.font.bold = True
        r.font.color.rgb = TEXT
        p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run(); r2.text = f"ID: {sid}"
        r2.font.name = FONT; r2.font.size = Pt(11)
        r2.font.color.rgb = GOLD_LT

    # Footer
    add_text(s, Inches(0.5), Inches(6.4), Inches(12.3), Inches(0.4),
             "Central Asian University · School of Engineering",
             size=14, color=TEXT, align=PP_ALIGN.CENTER)
    add_text(s, Inches(0.5), Inches(6.75), Inches(12.3), Inches(0.4),
             "Group Project · 6 May 2026",
             size=12, color=MUTED, align=PP_ALIGN.CENTER)

    add_speaker_notes(s,
        "Greet audience. Introduce the team and the project name. "
        "Hand off to Mirjalol for the problem statement.")


# ===========================================================================
# SLIDE 2 — PROBLEM STATEMENT
# ===========================================================================
def slide_problem():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 2, "Problem Statement", "Mirjalol")

    add_bullets(s, Inches(0.7), Inches(1.7), Inches(11.9), Inches(4.5), [
        "Vehicle theft and unauthorized use remain widespread, especially for "
        "motorcycles and small cars.",
        "Commercial GPS trackers are subscription-locked, closed-source, and "
        "expensive to install or service.",
        "Drivers and small fleet owners lack a way to monitor their vehicles "
        "in real time without paying recurring fees.",
        "There is a need for an open, low-cost, hackable tracker that anyone "
        "can build, modify, and self-host.",
    ], size=20, line_spacing=1.4)

    # Side callout
    box = add_box(s, Inches(0.7), Inches(5.4), Inches(11.9), Inches(1.2),
                  fill=PANEL2, line=GOLD)
    tf = box.text_frame
    tf.margin_left = Inches(0.2); tf.margin_right = Inches(0.2)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    r1 = p.add_run(); r1.text = "Our goal:  "
    r1.font.name = FONT; r1.font.size = Pt(18); r1.font.bold = True
    r1.font.color.rgb = GOLD
    r2 = p.add_run()
    r2.text = "an ESP32-based tracker with live cloud telemetry — under $25 BOM, fully self-built."
    r2.font.name = FONT; r2.font.size = Pt(18); r2.font.color.rgb = TEXT

    add_speaker_notes(s,
        "Talk about why vehicle tracking matters. Mention real-world theft "
        "statistics in Uzbekistan if available. Stress that commercial "
        "alternatives lock you in. Hand off to next presenter.")


# ===========================================================================
# SLIDE 3 — OBJECTIVES
# ===========================================================================
def slide_objectives():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 3, "Objectives", "Mirjalol")

    objs = [
        ("Live GPS tracking", "Stream position, speed, heading at 1 Hz over WiFi/cloud"),
        ("Motion awareness", "MPU-6500 IMU detects moving / parked states for context"),
        ("Geofence breach alerts", "Haversine distance check; firmware emits a breach event"),
        ("Real-time web dashboard", "Live map, trail, status pills — viewable on any browser"),
        ("Low-cost, open BOM", "Off-the-shelf modules, no proprietary components"),
        ("Cellular fallback (planned)", "SIM800L for areas without WiFi — deferred to future work"),
    ]
    cw = Inches(6.0); ch = Inches(0.95); gx = Inches(0.4); gy = Inches(0.25)
    x0 = Inches(0.55); y0 = Inches(1.7)
    for i, (head, sub) in enumerate(objs):
        col = i % 2
        row = i // 2
        x = x0 + col * (cw + gx)
        y = y0 + row * (ch + gy)
        card = add_box(s, x, y, cw, ch, fill=PANEL, line=GOLD)
        tf = card.text_frame
        tf.margin_left = Inches(0.15); tf.margin_right = Inches(0.15)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = head
        r.font.name = FONT; r.font.size = Pt(16); r.font.bold = True
        r.font.color.rgb = GOLD
        p2 = tf.add_paragraph()
        r2 = p2.add_run(); r2.text = sub
        r2.font.name = FONT; r2.font.size = Pt(12); r2.font.color.rgb = TEXT

    add_speaker_notes(s,
        "Six clear deliverables. The first five are met, the sixth is "
        "documented as future work. Don't dwell — move quickly to system "
        "overview.")


# ===========================================================================
# SLIDE 4 — SYSTEM OVERVIEW (BLOCK DIAGRAM)
# ===========================================================================
def slide_system_overview():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 4, "System Overview", "Hikmatillo")

    # Center: ESP32
    cx = Inches(5.85); cy = Inches(3.55)
    cw = Inches(1.65); ch = Inches(1.0)
    esp = add_block(s, cx, cy, cw, ch, "ESP32", "DevKit V1", fill=PANEL2, border=GOLD)

    # Left side: sensors
    sx = Inches(0.6); sw = Inches(2.9); sh = Inches(0.85)
    gps = add_block(s, sx, Inches(2.2), sw, sh,
                    "NEO-6M GPS", "UART2  ·  9600 baud", fill=PANEL, border=ACCENT)
    imu = add_block(s, sx, Inches(3.4), sw, sh,
                    "MPU-6500 IMU", "I²C  ·  0x68", fill=PANEL, border=ACCENT)
    led = add_block(s, sx, Inches(4.6), sw, sh,
                    "Status LEDs", "GPIO  ·  green / red", fill=PANEL, border=ACCENT)

    # Right side: comms + cloud + browser
    rx = Inches(9.95); rw = Inches(2.9); rh = Inches(0.85)
    wifi = add_block(s, rx, Inches(1.7), rw, rh,
                     "WiFi (802.11n)", "STAFF / hotspot", fill=PANEL, border=ACCENT)
    sim  = add_block(s, rx, Inches(2.85), rw, rh,
                     "SIM800L (deferred)", "UART1  ·  cellular", fill=PANEL, border=MUTED)
    cloud = add_block(s, rx, Inches(4.0), rw, rh,
                      "HiveMQ Cloud", "MQTT-TLS  ·  8883", fill=PANEL, border=GOLD)
    dash  = add_block(s, rx, Inches(5.15), rw, rh,
                      "Browser Dashboard", "Leaflet + Paho-JS  ·  WSS", fill=PANEL, border=GOLD)

    # Power block (bottom)
    pwr = add_block(s, Inches(0.6), Inches(5.95), Inches(2.9), Inches(0.85),
                    "12 V → LM2596 → 5 V", "ESP32 VIN", fill=PANEL, border=WARN)

    # Arrows
    # Left sensors → ESP32
    add_arrow(s, sx + sw, Inches(2.2) + sh / 2, cx, cy + ch * 0.25, color=ACCENT)
    add_arrow(s, sx + sw, Inches(3.4) + sh / 2, cx, cy + ch * 0.5,  color=ACCENT)
    add_arrow(s, sx + sw, Inches(4.6) + sh / 2, cx, cy + ch * 0.75, color=ACCENT)
    # Power → ESP32
    add_arrow(s, Inches(0.6) + Inches(2.9) / 2, Inches(5.95),
              cx + cw * 0.5, cy + ch, color=WARN)
    # ESP32 → WiFi
    add_arrow(s, cx + cw, cy + ch * 0.3,
              rx, Inches(1.7) + rh / 2, color=ACCENT)
    # ESP32 → SIM (dashed look via muted color)
    add_arrow(s, cx + cw, cy + ch * 0.6,
              rx, Inches(2.85) + rh / 2, color=MUTED)
    # WiFi → Cloud
    add_arrow(s, rx + rw / 2, Inches(1.7) + rh,
              rx + rw / 2, Inches(4.0), color=GOLD, width=2)
    # Cloud → Dashboard
    add_arrow(s, rx + rw / 2, Inches(4.0) + rh,
              rx + rw / 2, Inches(5.15), color=GOLD, width=2)

    # Legend
    add_text(s, Inches(0.6), Inches(7.0), Inches(12.0), Inches(0.4),
             "Sensors → ESP32 (I²C / UART)        WiFi → MQTT-TLS → Browser (WSS)",
             size=11, color=MUTED, align=PP_ALIGN.CENTER)

    add_speaker_notes(s,
        "Walk through the diagram from left to right. Sensors feed the ESP32; "
        "ESP32 publishes telemetry over WiFi to HiveMQ Cloud; the browser "
        "subscribes via WebSocket-over-TLS. SIM800L is shown faded — designed "
        "in, deferred for the demo.")


# ===========================================================================
# SLIDE 5 — HARDWARE DESIGN
# ===========================================================================
def slide_hardware():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 5, "Hardware Design", "Sherzod")

    # BOM table (left)
    add_text(s, Inches(0.7), Inches(1.6), Inches(7.0), Inches(0.4),
             "Bill of Materials", size=18, bold=True, color=GOLD)
    bom = [
        ("MCU",         "ESP32 DevKit V1",     "WiFi + BT, dual-core 240 MHz"),
        ("GPS",         "u-blox NEO-6M",       "10 Hz update, 50-channel"),
        ("IMU",         "InvenSense MPU-6500", "6-axis, ±2g / ±250 dps"),
        ("GSM (future)","SIM800L",             "GPRS / SMS — UART1"),
        ("Power",       "LM2596 buck",         "12 V → 5 V regulator"),
        ("Indicators",  "5 mm LEDs",           "Green = fix · Red = breach"),
    ]
    yy = Inches(2.05)
    add_text(s, Inches(0.7), yy, Inches(1.4), Inches(0.35),
             "Role", size=12, bold=True, color=GOLD_LT)
    add_text(s, Inches(2.1), yy, Inches(2.2), Inches(0.35),
             "Part", size=12, bold=True, color=GOLD_LT)
    add_text(s, Inches(4.3), yy, Inches(3.4), Inches(0.35),
             "Notes", size=12, bold=True, color=GOLD_LT)
    yy = Inches(2.45)
    for role, part, note in bom:
        add_text(s, Inches(0.7), yy, Inches(1.4), Inches(0.35),
                 role, size=12, color=TEXT)
        add_text(s, Inches(2.1), yy, Inches(2.2), Inches(0.35),
                 part, size=12, color=TEXT, bold=True)
        add_text(s, Inches(4.3), yy, Inches(3.4), Inches(0.35),
                 note, size=12, color=MUTED)
        yy += Inches(0.36)

    # Pinout table (right)
    add_text(s, Inches(8.2), Inches(1.6), Inches(4.8), Inches(0.4),
             "ESP32 Pin Assignments", size=18, bold=True, color=GOLD)
    pins = [
        ("GPIO 16",  "GPS RX  (UART2)"),
        ("GPIO 17",  "GPS TX  (UART2)"),
        ("GPIO 21",  "I²C SDA (IMU)"),
        ("GPIO 22",  "I²C SCL (IMU)"),
        ("GPIO 4",   "SIM TX  (UART1, future)"),
        ("GPIO 5",   "SIM RX  (UART1, future)"),
        ("GPIO 25",  "Green LED"),
        ("GPIO 26",  "Red LED"),
        ("VIN / GND","5 V power input"),
    ]
    yy = Inches(2.05)
    add_text(s, Inches(8.2), yy, Inches(1.6), Inches(0.35),
             "Pin", size=12, bold=True, color=GOLD_LT)
    add_text(s, Inches(9.9), yy, Inches(3.0), Inches(0.35),
             "Function", size=12, bold=True, color=GOLD_LT)
    yy = Inches(2.45)
    for pin, fn in pins:
        add_text(s, Inches(8.2), yy, Inches(1.6), Inches(0.32),
                 pin, size=12, color=TEXT, bold=True)
        add_text(s, Inches(9.9), yy, Inches(3.0), Inches(0.32),
                 fn, size=12, color=MUTED)
        yy += Inches(0.32)

    # Photo placeholder
    add_placeholder_image(s, Inches(0.7), Inches(5.05), Inches(7.0), Inches(1.65),
                          "Insert photo of assembled prototype here")
    # Power topology mini-diagram
    add_text(s, Inches(8.2), Inches(5.05), Inches(4.8), Inches(0.35),
             "Power topology", size=14, bold=True, color=GOLD)
    add_block(s, Inches(8.2), Inches(5.45), Inches(1.4), Inches(0.55),
              "12 V", "battery / supply", fill=PANEL2, border=WARN, label_size=12, sub_size=9)
    add_block(s, Inches(9.75), Inches(5.45), Inches(1.5), Inches(0.55),
              "LM2596", "buck → 5 V", fill=PANEL2, border=WARN, label_size=12, sub_size=9)
    add_block(s, Inches(11.4), Inches(5.45), Inches(1.5), Inches(0.55),
              "ESP32", "VIN", fill=PANEL2, border=GOLD, label_size=12, sub_size=9)
    add_arrow(s, Inches(9.6), Inches(5.45) + Inches(0.55) / 2,
              Inches(9.75), Inches(5.45) + Inches(0.55) / 2, color=WARN)
    add_arrow(s, Inches(11.25), Inches(5.45) + Inches(0.55) / 2,
              Inches(11.4), Inches(5.45) + Inches(0.55) / 2, color=GOLD)
    add_text(s, Inches(8.2), Inches(6.15), Inches(4.8), Inches(0.5),
             "1 A automotive fuse on the +12 V lead protects against shorts.",
             size=10, color=MUTED)

    add_speaker_notes(s,
        "Cover the BOM and pinout. Show the prototype photo (insert). "
        "Briefly explain why the LM2596 is needed: ESP32's onboard regulator "
        "would dissipate too much heat at 12 V, so we step down to 5 V first.")


# ===========================================================================
# SLIDE 6 — SOFTWARE / ALGORITHM
# ===========================================================================
def slide_software():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 6, "Software / Algorithm", "Hikmatillo")

    # Left column: stack
    add_text(s, Inches(0.7), Inches(1.6), Inches(5.5), Inches(0.4),
             "Firmware Stack", size=18, bold=True, color=GOLD)
    add_bullets(s, Inches(0.7), Inches(2.05), Inches(5.5), Inches(2.5), [
        "PlatformIO + Arduino framework",
        "TinyGPS++  · NMEA parser",
        "Manual MPU-6500 I²C driver",
        "PubSubClient  · MQTT over TLS",
        "WiFiClientSecure  · TLS 1.2",
    ], size=14, line_spacing=1.3)

    # Key algorithms
    add_text(s, Inches(0.7), Inches(4.55), Inches(5.5), Inches(0.4),
             "Key Algorithms", size=18, bold=True, color=GOLD)
    add_bullets(s, Inches(0.7), Inches(5.0), Inches(5.5), Inches(2.0), [
        "Motion detection: |a| − 1 g  >  threshold",
        "Geofence: Haversine great-circle distance, 1 Hz",
        "GPS health: per-second byte rate vs. fix flag",
    ], size=14, line_spacing=1.3)

    # Right column: main loop flow
    add_text(s, Inches(7.0), Inches(1.6), Inches(5.8), Inches(0.4),
             "Main Loop  (every iteration)", size=18, bold=True, color=GOLD)

    steps = [
        ("1", "Pump GPS bytes → TinyGPS++"),
        ("2", "IMU sample @ 50 Hz → motion flag"),
        ("3", "Geofence check @ 1 Hz → breach event"),
        ("4", "Build telemetry JSON @ 1 Hz"),
        ("5", "Publish to MQTT topic (telemetry)"),
        ("6", "Update LEDs, MQTT keepalive"),
    ]
    yy = Inches(2.1); step_h = Inches(0.65); gap = Inches(0.12)
    for n, label in steps:
        x = Inches(7.0)
        # number bubble
        b = add_box(s, x, yy, Inches(0.6), step_h, fill=GOLD, line=GOLD)
        tf = b.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = n
        r.font.name = FONT; r.font.size = Pt(18); r.font.bold = True
        r.font.color.rgb = BG
        # label
        lb = add_box(s, x + Inches(0.7), yy, Inches(5.1), step_h,
                     fill=PANEL, line=GOLD, line_w=0.5)
        tf2 = lb.text_frame
        tf2.margin_left = Inches(0.15); tf2.vertical_anchor = MSO_ANCHOR.MIDDLE
        p2 = tf2.paragraphs[0]
        r2 = p2.add_run(); r2.text = label
        r2.font.name = FONT; r2.font.size = Pt(13); r2.font.color.rgb = TEXT
        yy += step_h + gap

    add_speaker_notes(s,
        "Six-step main loop runs continuously. GPS parsing is non-blocking. "
        "IMU sampled at 50 Hz. Geofence at 1 Hz only when a fix is valid. "
        "Telemetry JSON published over MQTT-TLS. LEDs and MQTT keepalive each "
        "loop iteration.")


# ===========================================================================
# SLIDE 7 — COMMUNICATION / IoT
# ===========================================================================
def slide_communication():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 7, "Communication / IoT", "Hikmatillo")

    # MQTT architecture diagram
    add_text(s, Inches(0.7), Inches(1.55), Inches(11.9), Inches(0.4),
             "MQTT Pub/Sub via HiveMQ Cloud (TLS)", size=18, bold=True, color=GOLD)

    # Three blocks: Device | Broker | Browser
    by = Inches(2.2); bh = Inches(1.3)
    bw = Inches(3.3); gap = Inches(0.6)
    total = bw * 3 + gap * 2
    sx = (SLIDE_W - total) / 2

    add_block(s, sx, by, bw, bh,
              "ESP32 Tracker", "WiFiClientSecure  ·  TLS  ·  port 8883",
              fill=PANEL, border=ACCENT, label_size=18, sub_size=11)
    add_block(s, sx + bw + gap, by, bw, bh,
              "HiveMQ Cloud", "Free-tier broker  ·  AWS · TLS",
              fill=PANEL2, border=GOLD, label_size=18, sub_size=11)
    add_block(s, sx + 2 * (bw + gap), by, bw, bh,
              "Browser Dashboard", "Paho-JS  ·  WSS  ·  port 8884",
              fill=PANEL, border=ACCENT, label_size=18, sub_size=11)

    # Arrows: device → broker (publish), broker → browser (subscribe)
    add_arrow(s, sx + bw, by + bh / 2,
              sx + bw + gap, by + bh / 2, color=GOLD, width=2)
    add_arrow(s, sx + 2 * bw + gap, by + bh / 2,
              sx + 2 * bw + 2 * gap, by + bh / 2, color=GOLD, width=2)

    add_text(s, sx, by + bh + Inches(0.05), bw, Inches(0.3),
             "publish", size=11, color=MUTED, align=PP_ALIGN.CENTER)
    add_text(s, sx + 2 * (bw + gap), by + bh + Inches(0.05), bw, Inches(0.3),
             "subscribe", size=11, color=MUTED, align=PP_ALIGN.CENTER)

    # Topics + sample payload
    add_text(s, Inches(0.7), Inches(4.2), Inches(6.0), Inches(0.4),
             "Topics", size=16, bold=True, color=GOLD)
    add_bullets(s, Inches(0.7), Inches(4.65), Inches(6.0), Inches(1.8), [
        "nightowls/tracker/telemetry  (1 Hz)",
        "nightowls/tracker/event  (on breach)",
    ], size=13, line_spacing=1.3)

    add_text(s, Inches(0.7), Inches(5.55), Inches(6.0), Inches(0.4),
             "Why MQTT over HTTP?", size=16, bold=True, color=GOLD)
    add_bullets(s, Inches(0.7), Inches(6.0), Inches(6.0), Inches(1.4), [
        "Persistent connection — no per-message handshake",
        "Pub/sub fan-out — many clients, one device",
        "Tiny on-wire footprint — fits ESP32 budgets",
    ], size=13, line_spacing=1.25)

    # JSON sample
    add_text(s, Inches(7.1), Inches(4.2), Inches(5.7), Inches(0.4),
             "Telemetry JSON", size=16, bold=True, color=GOLD)
    sample = (
        '{\n'
        '  "up": 154, "fix": 1, "sat": 9,\n'
        '  "lat": 41.328251, "lng": 69.427359,\n'
        '  "spd": 4.2, "hdg": 187.5,\n'
        '  "moving": 1, "inFence": 1,\n'
        '  "gpsRx": 12450, "gpsOk": 480,\n'
        '  "imu": 1,\n'
        '  "ax": -0.04, "ay": 0.02, "az": 1.00\n'
        '}'
    )
    box = add_box(s, Inches(7.1), Inches(4.65), Inches(5.7), Inches(2.35),
                  fill=PANEL2, line=GOLD, line_w=0.5)
    tf = box.text_frame
    tf.margin_left = Inches(0.15); tf.margin_right = Inches(0.15)
    tf.margin_top = Inches(0.1); tf.margin_bottom = Inches(0.1)
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = sample
    r.font.name = "Consolas"; r.font.size = Pt(12); r.font.color.rgb = GOOD

    add_speaker_notes(s,
        "The ESP32 publishes JSON telemetry once per second to one topic, "
        "and breach events to another. Both go to HiveMQ Cloud over TLS. "
        "The browser subscribes via secure WebSocket. We chose MQTT over "
        "REST because of the persistent connection and pub/sub fan-out.")


# ===========================================================================
# SLIDE 8 — KEY FEATURES / INNOVATIONS
# ===========================================================================
def slide_features():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 8, "Key Features / Innovations", "Sherzod")

    feats = [
        ("Live OpenStreetMap view",
         "Leaflet map with animated marker and 200-point trail polyline"),
        ("3-state GPS health pill",
         "LOCKED / SEARCHING / OFF, derived from NMEA byte rate at runtime"),
        ("Encrypted cloud transport",
         "TLS on both legs (8883 device, 8884 browser) — works on any network"),
        ("Network-portable demo",
         "HiveMQ Cloud broker — no LAN dependency, no daily IP updates"),
        ("Modular firmware",
         "Drop-in replace any sensor; clean separation of GPS / IMU / MQTT"),
        ("Sub-$25 BOM",
         "Off-the-shelf parts; no proprietary subscription"),
    ]
    cw = Inches(6.0); ch = Inches(1.35); gx = Inches(0.4); gy = Inches(0.25)
    x0 = Inches(0.55); y0 = Inches(1.7)
    for i, (head, sub) in enumerate(feats):
        col = i % 2
        row = i // 2
        x = x0 + col * (cw + gx)
        y = y0 + row * (ch + gy)
        card = add_box(s, x, y, cw, ch, fill=PANEL, line=GOLD)
        tf = card.text_frame
        tf.margin_left = Inches(0.18); tf.margin_right = Inches(0.18)
        tf.margin_top = Inches(0.1); tf.margin_bottom = Inches(0.1)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE; tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = head
        r.font.name = FONT; r.font.size = Pt(15); r.font.bold = True
        r.font.color.rgb = GOLD
        p2 = tf.add_paragraph()
        r2 = p2.add_run(); r2.text = sub
        r2.font.name = FONT; r2.font.size = Pt(12); r2.font.color.rgb = TEXT

    add_speaker_notes(s,
        "Highlight what makes this build different from a textbook tracker. "
        "The runtime GPS-health classification is original; the network-"
        "portable cloud demo is a deliberate engineering choice.")


# ===========================================================================
# SLIDE 9 — RESULTS & PERFORMANCE
# ===========================================================================
def slide_results():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 9, "Results & Performance", "Fozil")

    metrics = [
        ("Cold-start fix",     "30 – 60 s",   "open sky, NEO-6M default"),
        ("Position accuracy",  "≈ 3 – 5 m",   "with ≥ 6 satellites locked"),
        ("Telemetry rate",     "1 Hz",        "JSON published every second"),
        ("End-to-end latency", "≈ 200 ms",    "device → cloud → browser"),
        ("MQTT reconnect",     "≈ 3 s",       "after WiFi or broker drop"),
        ("Flash usage",        "70 %",        "917 KB / 1.31 MB"),
        ("RAM usage",          "14 %",        "47 KB / 320 KB"),
        ("BOM cost (est.)",    "< $25",       "excluding optional SIM800L"),
    ]
    cw = Inches(3.95); ch = Inches(1.05); gx = Inches(0.18); gy = Inches(0.18)
    cols = 3
    x0 = Inches(0.55); y0 = Inches(1.65)
    for i, (k, v, n) in enumerate(metrics):
        col = i % cols
        row = i // cols
        x = x0 + col * (cw + gx)
        y = y0 + row * (ch + gy)
        card = add_box(s, x, y, cw, ch, fill=PANEL, line=GOLD)
        tf = card.text_frame
        tf.margin_left = Inches(0.15); tf.margin_right = Inches(0.15)
        tf.margin_top = Inches(0.08); tf.margin_bottom = Inches(0.08)
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = k
        r.font.name = FONT; r.font.size = Pt(11); r.font.color.rgb = MUTED
        p2 = tf.add_paragraph()
        r2 = p2.add_run(); r2.text = v
        r2.font.name = FONT; r2.font.size = Pt(20); r2.font.bold = True
        r2.font.color.rgb = GOLD
        p3 = tf.add_paragraph()
        r3 = p3.add_run(); r3.text = n
        r3.font.name = FONT; r3.font.size = Pt(10); r3.font.color.rgb = TEXT

    # Note
    add_text(s, Inches(0.55), Inches(5.2), Inches(12.2), Inches(1.7),
             "Field-tested with the ESP32 mounted near a window in Tashkent.\n"
             "Dashboard rendered live throughout — no dropped telemetry frames "
             "across a continuous 30-minute session.\n"
             "Verified breach detection by walking outside the 50 m geofence.",
             size=14, color=TEXT)

    add_speaker_notes(s,
        "Replace any of these numbers with the actual measurements from your "
        "test session if they differ. Highlight that flash and RAM still have "
        "headroom for the SIM800L code path.")


# ===========================================================================
# SLIDE 10 — DEMO VIDEO
# ===========================================================================
def slide_demo():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 10, "Demo Video / Timelapse", "Fozil")

    # Video frame placeholder
    vw = Inches(8.5); vh = Inches(4.8)
    vx = Inches(0.7); vy = Inches(1.65)
    add_placeholder_image(s, vx, vy, vw, vh,
                          "Embed demo video here  ·  power-on → fix → moving → breach event")

    # Side notes
    add_text(s, vx + vw + Inches(0.3), Inches(1.65), Inches(3.5), Inches(0.4),
             "What the video shows", size=16, bold=True, color=GOLD)
    add_bullets(s, vx + vw + Inches(0.3), Inches(2.1), Inches(3.5), Inches(4.5), [
        "ESP32 boot sequence",
        "WiFi + MQTT connect",
        "First GPS fix acquired",
        "Live marker on the map",
        "Trail polyline as we move",
        "Geofence breach event",
        "Dashboard event log fires",
    ], size=13, line_spacing=1.35)

    add_text(s, Inches(0.7), Inches(6.55), Inches(11.9), Inches(0.4),
             "Tip:  in PowerPoint  →  Insert > Video > This Device  →  point to demo.mp4",
             size=11, color=MUTED, align=PP_ALIGN.CENTER)

    add_speaker_notes(s,
        "Play the demo video here. Have a fallback recording in case the "
        "live demo fails. Talk through what's happening as it plays.")


# ===========================================================================
# SLIDE 11 — CHALLENGES FACED
# ===========================================================================
def slide_challenges():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 11, "Challenges Faced", "Hikmatillo")

    chals = [
        ("SIM800L power dead-end",
         "The LX-2BUPS UPS module had no exposed battery-tap pad. "
         "Pivoted to a WiFi-only demo path; cellular deferred to future work."),
        ("Campus WiFi client isolation",
         "STAFF placed the laptop and ESP32 on different /24 subnets and blocked "
         "device-to-laptop TCP. Migrated to HiveMQ Cloud — both sides now make "
         "outbound connections, side-stepping the issue."),
        ("Snap-installed Mosquitto squatting on port 1883",
         "Apt mosquitto failed to start with a misleading PID-file error. "
         "Root cause: a snap mosquitto auto-running. Fixed by purging snap."),
        ("DHCP rotation broke hardcoded MQTT_HOST",
         "The laptop's IP changed daily on STAFF, breaking the firmware. "
         "Cloud broker has a fixed hostname — problem disappears."),
        ("MPU-6500 unexpected WHO_AM_I",
         "Returned 0x70 instead of the documented 0x68. Confirmed via I²C "
         "scan, kept the driver — sample data was valid."),
    ]
    yy = Inches(1.6)
    for head, body in chals:
        card = add_box(s, Inches(0.55), yy, Inches(12.25), Inches(1.0),
                       fill=PANEL, line=GOLD)
        tf = card.text_frame
        tf.margin_left = Inches(0.2); tf.margin_right = Inches(0.2)
        tf.margin_top = Inches(0.1); tf.margin_bottom = Inches(0.1)
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = head
        r.font.name = FONT; r.font.size = Pt(14); r.font.bold = True
        r.font.color.rgb = GOLD
        p2 = tf.add_paragraph()
        r2 = p2.add_run(); r2.text = body
        r2.font.name = FONT; r2.font.size = Pt(11); r2.font.color.rgb = TEXT
        yy += Inches(1.05)

    add_speaker_notes(s,
        "Be honest about what went wrong. Engineering judges value "
        "demonstrating debugging — not a perfect-first-try story. Each "
        "challenge here has a documented resolution.")


# ===========================================================================
# SLIDE 12 — FUTURE IMPROVEMENTS
# ===========================================================================
def slide_future():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 12, "Future Improvements", "Mirjalol")

    items = [
        ("SIM800L cellular fallback",
         "Auto-switch from WiFi → GSM when out of range; SMS breach alerts."),
        ("Anti-theft buzzer + remote arm",
         "Loud alarm triggered on breach; arm/disarm from the dashboard."),
        ("Trip recording & replay",
         "Persist tracks server-side; let the dashboard scrub past journeys."),
        ("OTA firmware updates",
         "Push new firmware over WiFi; no USB cable for field updates."),
        ("Mobile app + push notifications",
         "Native alerts on phone, instead of an open browser tab."),
        ("Proper TLS cert pinning",
         "Replace setInsecure() with the HiveMQ root CA pinned in firmware."),
    ]
    cw = Inches(6.0); ch = Inches(1.35); gx = Inches(0.4); gy = Inches(0.25)
    x0 = Inches(0.55); y0 = Inches(1.7)
    for i, (head, sub) in enumerate(items):
        col = i % 2
        row = i // 2
        x = x0 + col * (cw + gx)
        y = y0 + row * (ch + gy)
        card = add_box(s, x, y, cw, ch, fill=PANEL, line=GOLD)
        tf = card.text_frame
        tf.margin_left = Inches(0.18); tf.margin_right = Inches(0.18)
        tf.margin_top = Inches(0.1); tf.margin_bottom = Inches(0.1)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE; tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = head
        r.font.name = FONT; r.font.size = Pt(15); r.font.bold = True
        r.font.color.rgb = GOLD
        p2 = tf.add_paragraph()
        r2 = p2.add_run(); r2.text = sub
        r2.font.name = FONT; r2.font.size = Pt(12); r2.font.color.rgb = TEXT

    add_speaker_notes(s,
        "Six concrete next steps. They're feasible follow-ons, not vague "
        "wishes. Mention which one is highest-priority if asked.")


# ===========================================================================
# SLIDE 13 — SKILLS GAINED
# ===========================================================================
def slide_skills():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 13, "Skills Gained", "Mirjalol")

    groups = [
        ("Embedded Systems", [
            "C++ on ESP32 (Arduino + PlatformIO)",
            "I²C and UART protocol-level work",
            "Real-time loop scheduling at 50 Hz",
        ]),
        ("Networking & IoT", [
            "MQTT pub/sub + retained vs. live messages",
            "TLS configuration on both ESP32 and the browser",
            "Debugging asymmetric / isolated WiFi networks",
        ]),
        ("Frontend Engineering", [
            "Leaflet maps with animated overlays",
            "Eclipse Paho MQTT JS over WebSockets",
            "Responsive dark-theme dashboard",
        ]),
        ("Linux & DevOps", [
            "Mosquitto config + systemd drop-ins",
            "ufw / AppArmor diagnostics",
            "Snap vs. apt package conflicts",
        ]),
        ("Hardware", [
            "Power regulation (LM2596 buck)",
            "GND-bus discipline, signal integrity",
            "PCB-less prototyping at scale",
        ]),
        ("Engineering Discipline", [
            "Iteration: Blynk → Mosquitto → HiveMQ Cloud",
            "Knowing when to defer (SIM800L) vs. push",
            "Honest debugging logs over polished claims",
        ]),
    ]
    cw = Inches(4.0); ch = Inches(1.65); gx = Inches(0.18); gy = Inches(0.18)
    x0 = Inches(0.55); y0 = Inches(1.65)
    for i, (head, items) in enumerate(groups):
        col = i % 3
        row = i // 3
        x = x0 + col * (cw + gx)
        y = y0 + row * (ch + gy)
        card = add_box(s, x, y, cw, ch, fill=PANEL, line=GOLD)
        tf = card.text_frame
        tf.margin_left = Inches(0.15); tf.margin_right = Inches(0.15)
        tf.margin_top = Inches(0.08); tf.margin_bottom = Inches(0.08)
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = head
        r.font.name = FONT; r.font.size = Pt(13); r.font.bold = True
        r.font.color.rgb = GOLD
        for it in items:
            pp = tf.add_paragraph()
            pp.line_spacing = 1.15
            rr = pp.add_run()
            rr.text = "• " + it
            rr.font.name = FONT; rr.font.size = Pt(10.5)
            rr.font.color.rgb = TEXT

    add_speaker_notes(s,
        "Each member can speak to the area where they contributed most. "
        "Mention any new tool or technique you'd carry forward.")


# ===========================================================================
# SLIDE 14 — CONCLUSION
# ===========================================================================
def slide_conclusion():
    s = prs.slides.add_slide(BLANK); add_bg(s)
    add_section_header(s, 14, "Conclusion", "All members")

    add_text(s, Inches(0.7), Inches(1.7), Inches(11.9), Inches(0.5),
             "What we built", size=20, bold=True, color=GOLD)
    add_bullets(s, Inches(0.7), Inches(2.2), Inches(11.9), Inches(2.0), [
        "A working WiFi-based real-time vehicle tracker on the ESP32.",
        "A live web dashboard with map, trail, breach alerts, GPS health.",
        "End-to-end TLS-secured cloud telemetry via HiveMQ Cloud.",
    ], size=16, line_spacing=1.35)

    add_text(s, Inches(0.7), Inches(4.3), Inches(11.9), Inches(0.5),
             "Where it goes next", size=20, bold=True, color=GOLD)
    add_bullets(s, Inches(0.7), Inches(4.8), Inches(11.9), Inches(1.5), [
        "Cellular fallback (SIM800L), anti-theft alarm, OTA updates, mobile app.",
        "Hardening: cert pinning, persistent trip recording, multi-vehicle support.",
    ], size=16, line_spacing=1.35)

    # Thank-you band
    band = add_box(s, Inches(0.7), Inches(6.3), Inches(11.9), Inches(0.85),
                   fill=PANEL2, line=GOLD)
    tf = band.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "Thank you  ·  Questions?"
    r.font.name = FONT; r.font.size = Pt(28); r.font.bold = True
    r.font.color.rgb = GOLD

    add_speaker_notes(s,
        "Wrap up with the deliverable, the path forward, and invite "
        "questions. Stay confident on the engineering tradeoffs — they're "
        "all defensible.")


# ---------------------------------------------------------------------------
# Build all slides
# ---------------------------------------------------------------------------
slide_title()
slide_problem()
slide_objectives()
slide_system_overview()
slide_hardware()
slide_software()
slide_communication()
slide_features()
slide_results()
slide_demo()
slide_challenges()
slide_future()
slide_skills()
slide_conclusion()

prs.save(OUT)
print(f"Wrote {OUT}")
print(f"Slides: {len(prs.slides)}")
