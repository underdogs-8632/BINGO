#!/usr/bin/env python3
"""Generates the ten project graphics as SVG files in docs/graphics/.
   python3 tools/make_graphics.py"""
import os, textwrap
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'graphics')
INK, GREY, TEAL, TEAL_L = '#13232e', '#5b6b76', '#1f7a8c', '#e3f1f4'
AMB, AMB_L, RED, RED_L, GRN, GRN_L, PANEL = '#b26a00', '#fdf1dc', '#b3261e', '#fbe9e7', '#2e7d32', '#e6f4e7', '#f3f6f8'
BLUE, PURP = '#1a56b0', '#6a3fa0'


class G:
    def __init__(s, w, h, title, sub='', tag=''):
        s.w, s.h, s.e = w, h, []
        s.e.append(f'<rect width="{w}" height="{h}" fill="#ffffff"/>')
        s.text(30, 42, title, 24, weight='bold')
        if sub: s.text(30, 66, sub, 13.5, fill=GREY)
        if tag:
            tw = len(tag) * 7.2 + 24
            s.e.append(f'<rect x="{w-30-tw}" y="22" width="{tw}" height="26" rx="13" fill="{AMB_L}" stroke="{AMB}"/>')
            s.text(w - 30 - tw / 2, 40, tag, 12, anchor='middle', fill=AMB, weight='bold')

    def text(s, x, y, t, size=12.5, anchor='start', weight='normal', fill=INK, mono=False, rot=None):
        fam = 'DejaVu Sans Mono, Consolas, monospace' if mono else 'Helvetica, Arial, DejaVu Sans, sans-serif'
        tr = f' transform="rotate({rot} {x} {y})"' if rot is not None else ''
        s.e.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" text-anchor="{anchor}" '
                   f'font-weight="{weight}" fill="{fill}"{tr}>{escape(str(t))}</text>')

    def para(s, x, y, t, width, size=12, fill=INK, lh=None, anchor='start'):
        lh = lh or size * 1.35
        n = 0
        for block in str(t).split('\n'):
            for ln in textwrap.wrap(block, max(8, int(width / (size * 0.54)))) or ['']:
                s.text(x, y + n * lh, ln, size, fill=fill, anchor=anchor); n += 1
        return y + n * lh

    def rect(s, x, y, w, h, fill='#fff', stroke=INK, r=8, sw=1.5, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        s.e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def box(s, x, y, w, h, title, body='', fill='#fff', stroke=TEAL, size=13.5, bsize=11.5, dash=None, tfill=INK, top=False):
        s.rect(x, y, w, h, fill, stroke, dash=dash)
        s.text(x + w / 2, y + (20 if body or top else h / 2 + 5), title, size, 'middle', 'bold', tfill)
        if body: s.para(x + w / 2, y + 38, body, w - 14, bsize, GREY, anchor='middle')

    def line(s, pts, color=INK, sw=1.8, dash=None, arrow=False, both=False):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        m = f' marker-end="url(#a{color[1:]})"' if arrow or both else ''
        m += f' marker-start="url(#b{color[1:]})"' if both else ''
        s.e.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{color}" '
                   f'stroke-width="{sw}" stroke-linejoin="round"{d}{m}/>')

    def arrow(s, pts, label='', color=INK, dash=None, lpos=None, lsize=11, both=False, sw=1.8):
        s.line(pts, color, sw, dash, True, both)
        if label:
            (x1, y1), (x2, y2) = pts[0], pts[1] if len(pts) == 2 else pts[len(pts) // 2]
            lx, ly = lpos or ((x1 + x2) / 2, (y1 + y2) / 2 - 6)
            for i, ln in enumerate(label.split('\n')):
                s.text(lx, ly + i * (lsize + 2), ln, lsize, 'middle', fill=color)

    def dot(s, x, y, r=3.5, color=INK):
        s.e.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')

    def circle(s, x, y, r, fill='#fff', stroke=INK, sw=1.5):
        s.e.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def num(s, x, y, n, color=TEAL):
        s.circle(x, y, 13, color, color); s.text(x, y + 5, n, 14, 'middle', 'bold', '#fff')

    def raw(s, x): s.e.append(x)

    def scale(s, x, y, k=1.0, label=True):
        """simple platform-scale illustration; (x,y) = left of platform top"""
        s.rect(x, y, 170 * k, 16 * k, '#cfd8dc', INK, 3)
        s.rect(x + 8 * k, y + 16 * k, 154 * k, 10 * k, '#90a4ae', INK, 2)
        s.rect(x + 150 * k, y - 120 * k, 9 * k, 120 * k, '#b0bec5', INK, 2)
        s.rect(x + 122 * k, y - 160 * k, 66 * k, 42 * k, '#263238', INK, 4)
        s.rect(x + 128 * k, y - 154 * k, 54 * k, 18 * k, '#0b3d2e', '#0b3d2e', 2)
        s.text(x + 155 * k, y - 140 * k, '52.6', 12 * k, 'middle', 'bold', '#7CFC9A', mono=True)
        for i in range(3):  # feed bags
            s.rect(x + (18 + i * 8) * k, y - (22 + i * 20) * k, 96 * k, 20 * k, '#e8d5a8', '#8d6e3a', 6)
        if label: s.text(x + 66 * k, y - 28 * k, 'FEED', 10 * k, 'middle', fill='#8d6e3a', weight='bold')

    def phone(s, x, y, w=250, h=470):
        s.rect(x, y, w, h, '#1c262d', '#1c262d', 28)
        s.rect(x + 9, y + 9, w - 18, h - 18, '#fff', '#fff', 20)
        s.rect(x + w / 2 - 30, y + 14, 60, 8, '#1c262d', '#1c262d', 4)

    def save(s, name):
        colors = {INK, GREY, TEAL, AMB, RED, GRN, BLUE, PURP}
        defs = ''.join(
            f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
            f'<marker id="b{c[1:]}" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M10,0 L0,5 L10,10 z" fill="{c}"/></marker>' for c in sorted(colors))
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, name), 'w') as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" width="{s.w}" height="{s.h}">'
                    f'<defs>{defs}</defs>' + '\n'.join(s.e) + '</svg>\n')


# ------------------------------------------------------------------ G01
def g01():
    g = G(1300, 640, 'Graphic 1 – From manual weighing to a smart IoT weighing machine',
          'The weighing machine itself is not replaced. A small sealed module listens to it and reports for the attendant.', 'CONCEPT')
    for i, (ttl, col, fill) in enumerate([('TODAY – manual and trust-based', RED, RED_L), ('WITH THE SMART MODULE – automatic', GRN, GRN_L)]):
        x = 30 + i * 630
        g.rect(x, 90, 610, 520, PANEL, '#d5dde2', 12)
        g.rect(x, 90, 610, 34, fill, col, 12); g.text(x + 305, 113, ttl, 14, 'middle', 'bold', col)
    # left
    g.scale(70, 330)
    steps = ['Attendant loads feed', 'Reads the display', 'Writes / phones the number', 'Films the display as proof', 'Owner checks videos by hand']
    for i, t in enumerate(steps):
        y = 150 + i * 62
        g.num(330, y + 20, i + 1, RED); g.box(355, y, 260, 40, t, fill='#fff', stroke=RED, size=12.5)
        if i < 4: g.arrow([(485, y + 40), (485, y + 62)], color=RED)
    g.para(60, 490, 'Weak points: numbers can be mis-read or mis-reported, videos take time, nothing is totalled, '
           'a missed feeding is noticed late, and nobody is told when no weighing happens at all.', 560, 12.5, GREY)
    # right
    g.scale(690, 330)
    g.rect(860, 196, 74, 52, TEAL_L, TEAL, 6); g.text(897, 218, 'SMART', 11, 'middle', 'bold', TEAL); g.text(897, 233, 'MODULE', 11, 'middle', 'bold', TEAL)
    g.line([(878, 191), (878, 180), (850, 180), (850, 190)], TEAL, 2.5); g.text(905, 186, 'data cable', 10.5, fill=TEAL)
    for cx, cy, r in [(1010, 215, 22), (1040, 205, 28), (1072, 217, 20)]: g.circle(cx, cy, r, '#fff', TEAL)
    g.rect(1000, 213, 82, 26, '#fff', '#fff', 0); g.line([(992, 237), (1090, 237)], TEAL); g.text(1041, 228, 'Internet', 12, 'middle', 'bold', TEAL)
    g.arrow([(936, 222), (986, 222)], color=TEAL)
    g.phone(1130, 140, 120, 220)
    g.rect(1142, 175, 96, 74, GRN_L, GRN, 6)
    for i, t in enumerate(['Feed recorded', '52.6 kg', '8:35 AM', 'SCALE-01 #157']):
        g.text(1190, 192 + i * 15, t, 10 if i != 1 else 13, 'middle', 'bold' if i < 2 else 'normal')
    g.arrow([(1094, 222), (1128, 222)], color=TEAL)
    auto = ['Weight is read 10 times a second', 'Stable weight detected automatically', 'Date, time, machine ID and record ID added',
            'Stored on the device first, then uploaded', 'Phone notification + permanent spreadsheet row',
            'No button, no app, no video for the attendant']
    for i, t in enumerate(auto):
        g.circle(686, 406 + i * 30, 9, GRN, GRN); g.text(686, 410 + i * 30, '✓', 11, 'middle', 'bold', '#fff')
        g.text(704, 411 + i * 30, t, 13)
    g.box(1010, 400, 240, 170, 'Still not proven', 'A weight on the scale is not feed in the pond. Section 2 of the blueprint adds a '
          'camera at the feed store and a weekly stock count to close that gap.', AMB_L, AMB, 13, 11.5)
    g.save('G01-before-after.svg')


# ------------------------------------------------------------------ G02
def g02():
    g = G(1400, 760, 'Graphic 2 – Complete system architecture',
          'Solid arrows = data. Dashed = power. Option A (serial port) is the preferred integration; Option B is the fallback.', 'ARCHITECTURE')
    g.rect(30, 90, 800, 640, PANEL, '#d5dde2', 12); g.text(46, 114, 'AT THE FARM', 12.5, weight='bold', fill=GREY)
    g.rect(850, 90, 300, 640, PANEL, '#d5dde2', 12); g.text(866, 114, 'CLOUD (free tier)', 12.5, weight='bold', fill=GREY)
    g.rect(1170, 90, 200, 640, PANEL, '#d5dde2', 12); g.text(1186, 114, 'OWNER, anywhere', 12.5, weight='bold', fill=GREY)
    g.box(50, 140, 180, 70, 'Platform + load cells', 'existing, untouched', '#fff', INK)
    g.box(50, 250, 180, 86, 'Weighing indicator', 'existing display unit with its own power and battery', '#fff', INK)
    g.arrow([(140, 210), (140, 250)], 'mV signal', INK, lpos=(180, 234))
    # module
    g.rect(290, 130, 330, 400, '#fff', TEAL, 12, 2.5); g.text(455, 154, 'SMART MODULE (IP65 box)', 14, 'middle', 'bold', TEAL)
    g.box(306, 170, 140, 60, 'MAX3232', 'RS-232 to 3.3 V', TEAL_L)
    g.box(306, 250, 140, 60, 'HX711 (Option B)', 'load-cell ADC', '#fff', GREY, dash='5 4')
    g.box(466, 170, 140, 140, 'ESP32', 'stable-weight detector, record IDs, Wi-Fi, uploader task', TEAL_L)
    g.box(306, 330, 140, 60, 'DS3231 clock', 'time without internet', TEAL_L)
    g.box(466, 330, 140, 60, 'Flash queue', 'offline record store', TEAL_L)
    g.box(306, 410, 300, 50, 'LEDs + buzzer', 'beep = recorded, attendant may unload', TEAL_L)
    g.box(306, 472, 300, 46, '12 V in  >  fuse, TVS  >  5 V buck', '', AMB_L, AMB, 12)
    g.arrow([(230, 285), (270, 285), (270, 200), (306, 200)], 'Option A\nRS-232 text', TEAL, lpos=(258, 172))
    g.arrow([(140, 336), (140, 380), (270, 380), (270, 280), (306, 280)], 'Option B: load-cell cable moved to the module', GREY, '5 4', lpos=(160, 398))
    g.arrow([(446, 200), (466, 200)], color=TEAL); g.arrow([(446, 280), (466, 280)], color=GREY, dash='5 4')
    g.arrow([(446, 360), (466, 300), ], color=TEAL); g.arrow([(536, 310), (536, 330)], color=TEAL, both=True)
    g.box(660, 170, 150, 86, '4G Wi-Fi router', 'SIM inside. Or the farm’s existing broadband Wi-Fi', '#fff', BLUE)
    g.arrow([(606, 213), (660, 213)], 'Wi-Fi', BLUE)
    g.box(50, 580, 150, 60, 'Mains 230 V', '', '#fff', AMB)
    g.box(250, 580, 190, 60, '12 V mini DC UPS', 'rides through power cuts', AMB_L, AMB)
    g.arrow([(200, 610), (250, 610)], color=AMB, dash='6 4')
    g.arrow([(345, 580), (345, 548), (455, 548), (455, 518)], '12 V', AMB, '6 4', lpos=(400, 542))
    g.arrow([(440, 610), (735, 610), (735, 256)], '12 V', AMB, '6 4', lpos=(590, 604))
    g.box(480, 650, 330, 60, 'Optional: 4G camera at feed store / scale', 'independent evidence of what left the store', '#fff', PURP, 12.5)
    # cloud
    g.box(870, 150, 260, 96, 'Google Apps Script web app', 'checks token, rejects duplicates, matches feeding slot, raises alerts', '#fff', BLUE)
    g.arrow([(810, 200), (870, 200)], 'HTTPS POST\n(JSON)', BLUE, lpos=(840, 176))
    g.box(870, 290, 260, 110, 'Google Sheet = database', 'Records, Sessions, Devices, Schedule, Stock. Permanent, exportable, free', GRN_L, GRN)
    g.arrow([(1000, 246), (1000, 290)], color=BLUE, both=True)
    g.box(870, 450, 260, 90, 'Timers', 'every 15 min: device offline? feeding missed? 8:30 pm: daily summary', '#fff', BLUE)
    g.arrow([(1000, 450), (1000, 400)], color=BLUE)
    g.box(870, 600, 260, 70, 'Telegram Bot API', 'free push to any country', TEAL_L, TEAL)
    g.arrow([(1000, 540), (1000, 600)], color=BLUE)
    g.line([(1130, 198), (1150, 198), (1150, 620)], BLUE); g.arrow([(1150, 620), (1132, 620)], color=BLUE)
    g.phone(1205, 150, 130, 240)
    g.rect(1217, 190, 106, 60, GRN_L, GRN, 6); g.text(1270, 212, 'Feed recorded', 10.5, 'middle', 'bold'); g.text(1270, 232, '52.6 kg', 14, 'middle', 'bold')
    g.rect(1217, 262, 106, 96, TEAL_L, TEAL, 6); g.text(1270, 282, 'Dashboard', 10.5, 'middle', 'bold')
    for i, hgt in enumerate([30, 44, 22, 50, 38]): g.rect(1230 + i * 17, 346 - hgt, 11, hgt, TEAL, TEAL, 1)
    g.arrow([(1130, 635), (1270, 635), (1270, 392)], 'notifications', TEAL, lpos=(1262, 655))
    g.arrow([(1130, 345), (1180, 345), (1180, 310), (1203, 310)], 'web page', GRN, lpos=(1168, 372))
    g.box(1190, 470, 160, 120, 'Owner also enters', 'feed purchases and weekly stock counts, so weighed feed can be reconciled with the store', AMB_L, AMB, 12.5, 11)
    g.save('G02-system-architecture.svg')


# ------------------------------------------------------------------ G03
def g03():
    g = G(1500, 960, 'Graphic 3 – Electronics and circuit connections',
          'Every wire matches hardware/netlist.md. Standard module pinouts are used; the indicator side (dashed) must be verified on your machine.',
          'WIRING SCHEMATIC – PROVISIONAL')
    P12, P5, P3, GND = RED, AMB, '#b26a00', INK
    # power chain
    g.text(40, 110, 'POWER', 13, weight='bold', fill=GREY)
    xs = [40, 190, 340, 520, 700]
    names = [('J1  DC IN', '12 V from adapter / mini UPS (9–24 V ok)'), ('F1  polyfuse', 'resettable 1.1 A, 30 V'),
             ('D1  SS34', 'Schottky: blocks reversed polarity'), ('D2 SMBJ15A + C1', 'TVS clamps surges; 470 µF / 25 V'),
             ('U1  buck module', 'MP1584EN or LM2596, pre-set to 5.1 V')]
    for x, (t, b) in zip(xs, names): g.box(x, 122, 140 if x < 500 else 160, 74, t, b, AMB_L, AMB, 12.5, 10.5)
    for a, b in [(180, 190), (330, 340), (480, 520), (680, 700)]: g.arrow([(a, 159), (b, 159)], color=P12, sw=2.2)
    g.text(500, 140, '+12V_P', 10, 'middle', fill=P12, weight='bold')
    g.arrow([(860, 159), (930, 159)], color=P5, sw=2.2); g.text(895, 150, '+5V', 10.5, 'middle', fill=P5, weight='bold')
    g.box(930, 122, 130, 74, 'C2  470 µF / 10 V', 'holds the rail during Wi-Fi bursts', AMB_L, AMB, 12, 10.5)
    # ESP32
    ex, ey, ew, eh = 620, 290, 260, 560
    g.rect(ex, ey, ew, eh, TEAL_L, TEAL, 10, 2.5); g.text(ex + ew / 2, ey + 28, 'U5  ESP32 DevKit V1 (30-pin)', 14, 'middle', 'bold', TEAL)
    g.text(ex + ew / 2, ey + 46, 'plugged into two 15-pin sockets', 11, 'middle', fill=GREY)
    L = [('VIN (5 V in)', 80), ('GND', 120), ('GPIO16  RX2', 190), ('GPIO17  TX2', 230), ('GPIO32', 330), ('GPIO33', 370), ('GPIO34 (ADC)', 470)]
    R = [('3V3 (out)', 80), ('GND', 120), ('GPIO21  SDA', 190), ('GPIO22  SCL', 230), ('GPIO25', 310), ('GPIO26', 350), ('GPIO27', 390), ('GPIO14', 470)]
    for t, dy in L: g.dot(ex, ey + dy, 4, TEAL); g.text(ex + 10, ey + dy + 4, t, 11.5, mono=True)
    for t, dy in R: g.dot(ex + ew, ey + dy, 4, TEAL); g.text(ex + ew - 10, ey + dy + 4, t, 11.5, 'end', mono=True)
    # 5V to VIN
    g.line([(995, 196), (995, 240), (560, 240), (560, ey + 80)], P5, 2.2); g.arrow([(560, ey + 80), (ex - 2, ey + 80)], color=P5, sw=2.2)
    g.line([(110, 196), (110, 250), (540, 250), (540, ey + 120), (ex, ey + 120)], GND, 2.2); g.text(125, 244, 'GND (common 0 V, one star point at J1)', 10.5, fill=GND)
    # MAX3232 + DB9
    g.box(330, 440, 170, 130, 'U2  MAX3232 module', '', '#fff', TEAL, 12.5, top=True)
    for t, dy in [('R1OUT', 50), ('T1IN', 90)]: g.text(492, 440 + dy + 4, t, 10.5, 'end', mono=True)
    for t, dy in [('R1IN', 50), ('T1OUT', 90)]: g.text(338, 440 + dy + 4, t, 10.5, mono=True)
    g.text(415, 562, 'VCC = 3V3, GND', 10, 'middle', fill=GREY)
    g.arrow([(500, 490), (580, 490), (580, ey + 190), (ex - 2, ey + 190)], color=BLUE)
    g.arrow([(ex, ey + 230), (600, ey + 230), (600, 530), (502, 530)], color=BLUE, dash='5 4')
    g.rect(40, 420, 200, 170, '#fff', INK, 8, 1.5, '6 4'); g.text(140, 442, 'J2  to weighing indicator', 12.5, 'middle', 'bold')
    g.text(140, 458, '(DB9 or screw terminal)', 10.5, 'middle', fill=GREY)
    for t, dy in [('Indicator TXD', 70), ('Indicator RXD (optional)', 110), ('Signal GND', 150)]: g.text(52, 420 + dy + 4, t, 11, mono=True); g.dot(240, 420 + dy, 4)
    g.arrow([(240, 490), (328, 490)], '±5…12 V', BLUE, lpos=(284, 482), lsize=10)
    g.arrow([(330, 530), (242, 530)], color=BLUE, dash='5 4')
    g.line([(240, 570), (290, 570), (290, 610), (540, 610)], GND, 2.2); g.dot(540, 610)
    g.line([(540, ey + 120), (540, 880)], GND, 2.2)
    g.para(40, 606, 'Which DB9 pin carries TXD (2 or 3) differs between makes. Find the pin that idles at −5 to −12 V against pin 5 with a multimeter before connecting.', 235, 10.5, RED)
    # HX711
    g.rect(330, 650, 170, 130, '#fff', GREY, 8, 1.5, '6 4'); g.text(415, 672, 'U4  HX711 module', 12.5, 'middle', 'bold')
    g.text(415, 688, 'OPTION B ONLY', 10.5, 'middle', fill=RED, weight='bold')
    for t, dy in [('DOUT', 60), ('SCK', 100)]: g.text(492, 650 + dy + 4, t, 10.5, 'end', mono=True)
    for t, dy in [('A+', 60), ('A−', 85), ('E+ / E−', 112)]: g.text(338, 650 + dy + 4, t, 10.5, mono=True)
    g.arrow([(500, 710), (590, 710), (590, ey + 330), (ex - 2, ey + 330)], color=PURP, dash='5 4')
    g.arrow([(ex, ey + 370), (606, ey + 370), (606, 750), (502, 750)], color=PURP, dash='5 4')
    g.rect(40, 660, 200, 110, '#fff', GREY, 8, 1.5, '6 4'); g.text(140, 682, 'J3  load cell (4-wire)', 12.5, 'middle', 'bold')
    for t, dy in [('SIG+', 50), ('SIG−', 75), ('EXC+ / EXC−', 98)]: g.text(52, 660 + dy + 4, t, 11, mono=True)
    g.arrow([(240, 710), (328, 710)], color=PURP, dash='5 4'); g.arrow([(240, 735), (328, 735)], color=PURP, dash='5 4'); g.arrow([(328, 762), (242, 758)], color=PURP, dash='5 4')
    # Vin sense
    g.box(330, 820, 170, 70, 'R7 100k / R8 22k', '+12V_P divider, C5 100 nF to GND: 12 V reads 2.16 V', '#fff', AMB, 12, 10)
    g.arrow([(500, 855), (575, 855), (575, ey + 470), (ex - 2, ey + 470)], color=AMB)
    # right side: 3V3 rail
    rx = 1000
    g.line([(ex + ew, ey + 80), (960, ey + 80), (960, 900)], P3, 2.2); g.text(966, ey + 72, '+3V3', 10.5, fill=P3, weight='bold')
    g.line([(ex + ew, ey + 120), (940, ey + 120), (940, 915)], GND, 2.2)
    g.text(950, 935, 'GND and +3V3 rails continue to U2, U3, U4 and the LED / buzzer returns', 10.5, 'middle', fill=GREY)
    g.box(rx + 40, 440, 200, 120, 'U3  DS3231 RTC module', 'CR2032 backup cell. VCC = 3V3. Module carries the I²C pull-ups', '#fff', TEAL, 12.5, 10.5)
    g.arrow([(ex + ew, ey + 190), (rx + 38, ey + 190)], 'SDA', BLUE, both=True, lpos=(990, ey + 184), lsize=10)
    g.arrow([(ex + ew, ey + 230), (rx + 38, ey + 230)], 'SCL', BLUE, lpos=(990, ey + 224), lsize=10)
    g.text(rx + 250, 480, 'J6: spare I²C header', 10.5, fill=GREY); g.text(rx + 250, 495, '(OLED display, later)', 10.5, fill=GREY)
    for i, (pin, col, name, dy) in enumerate([('25', GRN, 'D3 green  “weighing / recorded”', 310), ('26', AMB, 'D4 yellow  “internet / queue”', 350),
                                               ('27', RED, 'D5 red  “fault”', 390)]):
        y = ey + dy
        g.line([(ex + ew, y), (rx + 40, y)], col); g.rect(rx + 40, y - 11, 62, 22, '#fff', INK, 3); g.text(rx + 71, y + 4, '330 Ω', 10.5, 'middle')
        g.line([(rx + 102, y), (rx + 130, y)], col)
        g.raw(f'<path d="M{rx+130},{y-10} L{rx+130},{y+10} L{rx+148},{y} z" fill="{col}" stroke="{INK}"/>'); g.line([(rx + 148, y - 10), (rx + 148, y + 10)], INK, 2)
        g.line([(rx + 148, y), (rx + 175, y)], GND); g.text(rx + 180, y + 4, 'GND   ' + name, 10.5)
    by = ey + 470
    g.line([(ex + ew, by), (rx + 40, by)], PURP); g.rect(rx + 40, by - 11, 56, 22, '#fff', INK, 3); g.text(rx + 68, by + 4, '1 kΩ', 10.5, 'middle')
    g.line([(rx + 96, by), (rx + 130, by)], PURP)
    g.box(rx + 130, by - 34, 110, 68, 'Q1 BC547', 'B in, E to GND, C to buzzer −', '#fff', INK, 12, 10)
    g.box(rx + 290, by - 34, 150, 68, 'BZ1 active buzzer 5 V', '+ to +5V, − to Q1 collector', '#fff', INK, 12, 10)
    g.line([(rx + 240, by), (rx + 290, by)], PURP)
    g.box(rx + 40, 820, 400, 80, 'Decoupling', '100 nF ceramic at each module’s VCC pin; 10 µF on +3V3 near U2/U3. '
          'ESP32 strapping pins (0, 2, 5, 12, 15) are deliberately left unused.', PANEL, GREY, 12, 10.5)
    g.box(1120, 122, 340, 150, 'Legend', '', '#fff', GREY, 12.5, top=True)
    for i, (c, t, d) in enumerate([(P12, '12 V (protected)', None), (P5, '5 V / 3.3 V rails', None), (GND, 'Ground', None),
                                   (BLUE, 'Serial / I²C data', None), (PURP, 'Option B and optional signals', '5 4')]):
        g.line([(1136, 166 + i * 21), (1186, 166 + i * 21)], c, 2.2, d); g.text(1196, 170 + i * 21, t, 11)
    g.save('G03-circuit-connections.svg')


# ------------------------------------------------------------------ G04
def g04():
    g = G(1300, 800, 'Graphic 4 – ESP32 pin-to-pin wiring',
          'Board drawn from above, USB socket at the bottom. Pin order is that of the common 30-pin “DOIT DevKit V1”; check the silk-screen of yours.', 'VERIFY PIN ORDER ON YOUR BOARD')
    bx, by, bw, bh = 520, 110, 260, 640
    g.rect(bx, by, bw, bh, '#1c262d', INK, 10)
    g.rect(bx + 60, by + 14, 140, 110, '#b0bec5', INK, 4); g.text(bx + 130, by + 74, 'ESP-WROOM-32', 12, 'middle', 'bold')
    g.rect(bx + 100, by + bh - 40, 60, 40, '#cfd8dc', INK, 3); g.text(bx + 130, by + bh - 14, 'USB', 11, 'middle', 'bold')
    left = ['EN', 'VP 36', 'VN 39', 'D34', 'D35', 'D32', 'D33', 'D25', 'D26', 'D27', 'D14', 'D12', 'D13', 'GND', 'VIN']
    right = ['D23', 'D22', 'TX0', 'RX0', 'D21', 'D19', 'D18', 'D5', 'TX2 17', 'RX2 16', 'D4', 'D2', 'D15', 'GND', '3V3']
    use_l = {'D34': (AMB, 'Supply-voltage sense: 100k/22k divider from +12V_P'), 'D32': (PURP, 'HX711 DOUT  (Option B)'),
             'D33': (PURP, 'HX711 SCK  (Option B)'), 'D25': (GRN, 'Green LED via 330 Ω'), 'D26': (AMB, 'Yellow LED via 330 Ω'),
             'D27': (RED, 'Red LED via 330 Ω'), 'D14': (PURP, 'Buzzer driver: 1 kΩ to BC547 base'), 'GND': (INK, 'Ground rail'),
             'VIN': (RED, '+5 V from buck converter')}
    use_r = {'D22': (BLUE, 'DS3231 SCL'), 'D21': (BLUE, 'DS3231 SDA'), 'TX2 17': (BLUE, 'MAX3232 T1IN  (only if indicator is polled)'),
             'RX2 16': (BLUE, 'MAX3232 R1OUT  = weight data from indicator'), 'GND': (INK, 'Ground rail'),
             '3V3': (AMB, '+3.3 V out to MAX3232, DS3231, HX711'),
             'D23': (GREY, 'reserved: SPI MOSI (RFID / SD later)'), 'D19': (GREY, 'reserved: SPI MISO'), 'D18': (GREY, 'reserved: SPI SCK'),
             'D5': (GREY, 'reserved: SPI CS (strapping pin)'), 'D4': (GREY, 'reserved: RFID reset')}
    for i in range(15):
        y = by + 150 + i * 31
        for side, names, use in (('l', left, use_l), ('r', right, use_r)):
            n = names[i]; x = bx if side == 'l' else bx + bw
            col, desc = use.get(n, ('#90a4ae', ''))
            g.circle(x, y, 7, '#ffd54f', INK)
            g.text(x + (16 if side == 'l' else -16), y + 4, n, 11.5, 'start' if side == 'l' else 'end', 'bold', '#fff', mono=True)
            if desc:
                res = col == GREY
                if side == 'l':
                    g.line([(x - 8, y), (x - 70, y)], col, 2.2, '4 4' if res else None)
                    g.rect(x - 480, y - 13, 410, 26, '#fff', col, 5, 1.3); g.text(x - 470, y + 4, desc, 11.5, fill=GREY if res else INK)
                else:
                    g.line([(x + 8, y), (x + 70, y)], col, 2.2, '4 4' if res else None)
                    g.rect(x + 70, y - 13, 410, 26, '#fff', col, 5, 1.3); g.text(x + 80, y + 4, desc, 11.5, fill=GREY if res else INK)
    g.para(40, 132, 'Not used on purpose: D12, D2, D15, D5 (boot-strapping pins: a load here can stop the board starting), '
           'TX0/RX0 (USB programming), D35/VP/VN (input-only, spare).', 440, 11.5, GREY)
    g.para(820, 132, 'All logic is 3.3 V. Never feed 5 V or RS-232 levels into a GPIO: the MAX3232 is what makes the indicator’s ±12 V safe.', 440, 11.5, RED)
    g.save('G04-esp32-pinout.svg')


# ------------------------------------------------------------------ G05
def g05():
    g = G(1300, 890, 'Graphic 5 – PCB component placement (carrier board, 100 × 80 mm, 2-layer)',
          'Top view. Modules plug into header sockets so a failed part is swapped in the field without soldering.', 'LAYOUT CONCEPT – NOT A FABRICATION FILE')
    ox, oy, k = 60, 110, 8.6  # mm to px
    def mm(x, y, w, h, title, body='', fill='#fff', stroke=TEAL, dash=None, size=11.5):
        g.box(ox + x * k, oy + y * k, w * k, h * k, title, body, fill, stroke, size, 10, dash)
    g.rect(ox, oy, 100 * k, 80 * k, '#e8f3ea', GRN, 10, 2.5)
    for hx, hy in [(4, 4), (96, 4), (4, 76), (96, 76)]: g.circle(ox + hx * k, oy + hy * k, 1.6 * k, '#fff', INK);
    g.text(ox + 9 * k, oy + 5 * k, 'M3 mounting holes ×4', 10, fill=GREY)
    mm(34, 10, 30, 54, 'U5 ESP32 DevKit', '2 × 15-pin female sockets, 2.54 mm. Antenna end towards the top edge: keep copper and wiring clear of the top 10 mm', TEAL_L)
    g.rect(ox + 38 * k, oy + 1.5 * k, 22 * k, 7 * k, '#fff', RED, 4, 1.2, '4 3'); g.text(ox + 49 * k, oy + 5.8 * k, 'antenna keep-out', 10, 'middle', fill=RED)
    mm(4, 10, 26, 20, 'U1 buck module', 'MP1584EN, 5.1 V', AMB_L, AMB)
    mm(4, 34, 12, 12, 'C1', '470µ 25V', AMB_L, AMB); mm(18, 34, 12, 12, 'C2', '470µ 10V', AMB_L, AMB)
    mm(4, 50, 26, 12, 'F1  D1  D2', 'fuse, SS34, TVS', AMB_L, AMB)
    mm(68, 10, 28, 18, 'U2 MAX3232', '4-pin socket', '#fff', BLUE)
    mm(68, 31, 28, 18, 'U3 DS3231', '4-pin socket + CR2032', '#fff', BLUE)
    mm(68, 52, 28, 12, 'U4 HX711', 'Option B socket', '#fff', GREY, '5 4')
    mm(34, 66, 30, 6, 'D3 D4 D5 + R  ·  Q1  BZ1', '', '#fff', PURP, size=10.5)
    for x, w, t, c in [(10, 14, 'J1 12 V IN', AMB), (26, 20, 'J2 SCALE RS-232', BLUE), (48, 22, 'J3 LOAD CELL (opt.)', GREY), (72, 18, 'J4 LED/BUZZ ext.', PURP)]:
        g.rect(ox + x * k, oy + 73 * k, w * k, 6 * k, '#cfd8dc', c, 3, 2); g.text(ox + (x + w / 2) * k, oy + 77 * k, t, 10, 'middle', 'bold')
    g.text(ox + 50 * k, oy + 80 * k + 20, 'Bottom edge = all screw terminals (5.08 mm pitch), facing the cable glands', 12, 'middle', fill=GREY)
    g.line([(ox, oy + 80 * k + 34), (ox + 100 * k, oy + 80 * k + 34)], INK, 1.2, both=True); g.text(ox + 50 * k, oy + 80 * k + 50, '100 mm', 11, 'middle')
    x0 = ox + 100 * k + 40
    g.text(x0, 130, 'Layout rules', 14, weight='bold')
    rules = ['2-layer FR-4, 1.6 mm, 1 oz copper, HASL finish',
             'Bottom layer: unbroken ground plane',
             'Power tracks 1.0 mm (12 V, 5 V); signals 0.3 mm',
             'Power parts on the left, radio on top, connectors at the bottom: noisy buck converter stays away from the load-cell input',
             'HX711 input pair routed together, short, guarded by ground, far from U1',
             'All external lines enter through screw terminals next to their protection parts',
             'Test pads: +12V_P, +5V, +3V3, GND, RX2, SDA, SCL',
             'Conformal-coat the finished board (not the sockets or terminals) against fog and dust',
             'Silk-screen every terminal with its signal name and polarity']
    y = 154
    for r in rules:
        g.dot(x0 + 5, y - 4, 3, TEAL); y = g.para(x0 + 16, y, r, 290, 11.5) + 7
    g.save('G05-pcb-placement.svg')


# ------------------------------------------------------------------ G06
def g06():
    g = G(1300, 720, 'Graphic 6 – Enclosure and installation on the weighing machine',
          'IP65 polycarbonate box, cables enter only from below, mounted beside the indicator and out of the loading path.', 'INSTALLATION CONCEPT')
    # scale side view
    g.rect(30, 90, 560, 600, PANEL, '#d5dde2', 12); g.text(46, 114, 'ON THE MACHINE', 12.5, weight='bold', fill=GREY)
    g.rect(80, 560, 330, 26, '#cfd8dc', INK, 3); g.rect(95, 586, 300, 16, '#90a4ae', INK, 2)
    g.rect(380, 250, 16, 310, '#b0bec5', INK, 2)
    g.rect(330, 170, 130, 82, '#263238', INK, 6); g.rect(342, 182, 106, 34, '#0b3d2e', '#0b3d2e', 3)
    g.text(395, 207, '52.6', 22, 'middle', 'bold', '#7CFC9A', mono=True); g.text(395, 240, 'existing indicator', 10.5, 'middle', fill='#fff')
    g.rect(420, 300, 120, 150, TEAL_L, TEAL, 8, 2.5); g.text(480, 330, 'SMART', 13, 'middle', 'bold', TEAL); g.text(480, 347, 'MODULE', 13, 'middle', 'bold', TEAL)
    for i, c in enumerate([GRN, '#f2a541', RED]): g.circle(455 + i * 25, 375, 7, c, INK)
    g.line([(396, 330), (420, 330)], INK, 5); g.text(374, 334, 'clamp', 9.5, 'end', fill=GREY)
    g.line([(440, 252), (440, 290), (562, 290), (562, 472), (455, 472), (455, 450)], BLUE, 3); g.text(452, 280, 'RS-232 cable in conduit', 10.5, fill=BLUE)
    g.line([(505, 450), (505, 540), (530, 540), (530, 640)], AMB, 3); g.text(452, 530, 'drip loop', 10.5, fill=AMB)
    g.text(490, 660, '12 V from UPS', 10.5, fill=AMB)
    for i in range(3): g.rect(110 + i * 10, 535 - i * 24, 190, 24, '#e8d5a8', '#8d6e3a', 7)
    g.text(215, 505, 'FEED', 12, 'middle', 'bold', '#8d6e3a')
    g.para(60, 140, 'Height: LEDs at eye level (about 1.4 m). Never on the platform or touching it: anything resting on the platform changes the reading.', 250, 11.5, GREY)
    # box detail
    g.rect(610, 90, 660, 600, PANEL, '#d5dde2', 12); g.text(626, 114, 'INSIDE THE BOX (about 158 × 90 × 60 mm)', 12.5, weight='bold', fill=GREY)
    bx, by, bw, bh = 680, 150, 330, 400
    g.rect(bx, by, bw, bh, '#eceff1', INK, 14, 3)
    for cx, cy in [(bx + 16, by + 16), (bx + bw - 16, by + 16), (bx + 16, by + bh - 16), (bx + bw - 16, by + bh - 16)]: g.circle(cx, cy, 6, '#90a4ae', INK)
    g.rect(bx + 30, by + 40, bw - 60, 250, '#e8f3ea', GRN, 6, 2); g.text(bx + bw / 2, by + 150, 'carrier PCB', 13, 'middle', 'bold', GRN)
    g.text(bx + bw / 2, by + 170, 'on 4 stand-offs, terminals downwards', 10.5, 'middle', fill=GREY)
    g.rect(bx + 110, by + 50, 110, 60, TEAL_L, TEAL, 4); g.text(bx + 165, by + 85, 'ESP32 (antenna up)', 10.5, 'middle')
    for i, c in enumerate([GRN, '#f2a541', RED]): g.circle(bx + 60 + i * 26, by + 320, 8, c, INK)
    g.text(bx + 150, by + 325, 'LEDs behind clear lid', 10.5)
    g.rect(bx + 40, by + 345, 70, 26, '#fff', GREY, 4); g.text(bx + 75, by + 363, 'silica gel', 10, 'middle')
    g.circle(bx + bw - 60, by + 340, 14, '#fff', INK); g.text(bx + bw - 60, by + 370, 'vent plug', 10, 'middle')
    for i, (t, c) in enumerate([('12 V', AMB), ('RS-232', BLUE), ('spare', GREY)]):
        x = bx + 70 + i * 95
        g.rect(x - 14, by + bh - 4, 28, 30, '#455a64', INK, 3); g.line([(x, by + bh + 26), (x, by + bh + 70)], c, 5 if c != GREY else 0.1)
        g.text(x, by + bh + 88, t, 11, 'middle', fill=c, weight='bold')
    notes = [('PG7 / PG9 cable glands', 'on the bottom face only; unused holes fitted with blanking plugs'),
             ('Clear or light-grey lid', 'LEDs visible without drilling; grey box reflects summer sun'),
             ('Breather vent (M12)', 'equalises pressure so fog is not sucked in past the gland seals'),
             ('Silica-gel sachet', 'replace every 6 months'),
             ('Strain relief', 'glands grip the cable jacket; cables in 16 mm flexible conduit where feet and trolleys pass'),
             ('Shade', 'mount out of direct sun and rain; a small tin hood is enough'),
             ('Label', 'machine ID and “wait for the beep” pictogram for attendants')]
    y = 160
    for t, b in notes:
        g.text(1035, y, t, 12, weight='bold'); y = g.para(1035, y + 16, b, 220, 11, GREY) + 12
    g.save('G06-enclosure-installation.svg')


# ------------------------------------------------------------------ G07
def g07():
    g = G(1400, 900, 'Graphic 7 – Stable-weight detection: event lifecycle and decision flow',
          'Implemented in firmware/src/StableDetector.h and proven by firmware/test/test_host.cpp. Default thresholds shown; all are settings.', 'TESTED LOGIC')
    # chart
    cx, cy, cw, ch = 60, 110, 760, 250
    g.rect(cx, cy, cw, ch, PANEL, '#d5dde2', 8)
    pts = [(0, 0), (2, 0), (2.5, 25.2), (3.1, 37.8), (3.7, 49.1), (4.3, 52.4), (4.9, 52.6), (12, 52.6), (12.6, 52.6), (13.2, 78.4), (20, 78.4), (20.8, 0), (25, 0)]
    X = lambda t: cx + 50 + t * (cw - 80) / 25; Y = lambda w: cy + ch - 36 - w * (ch - 70) / 90
    for w in (0, 30, 60, 90): g.line([(X(0), Y(w)), (X(25), Y(w))], '#d5dde2', 1); g.text(X(0) - 8, Y(w) + 4, w, 10, 'end', fill=GREY)
    g.text(cx + 14, cy + 18, 'kg', 10.5, fill=GREY); g.text(X(25), cy + ch - 10, 'seconds', 10.5, 'end', fill=GREY)
    g.rect(X(4.9), Y(56), X(7.9) - X(4.9), Y(49) - Y(56), GRN_L, GRN, 2, 1); g.rect(X(13.2), Y(82), X(16.2) - X(13.2), Y(75) - Y(82), GRN_L, GRN, 2, 1)
    g.line([(X(t), Y(w)) for t, w in pts], TEAL, 2.8)
    for t, w, lab, col in [(7.9, 52.6, 'NEW  52.6 kg  (beep)', GRN), (16.2, 78.4, 'ADD  52.6 → 78.4 kg', GRN), (22.8, 0, 'REMOVED: session = 78.4 kg', BLUE)]:
        g.circle(X(t), Y(w), 6, col, '#fff'); g.text(X(t) + (8 if w else 0), Y(w) - 12, lab, 11, 'start' if w else 'end', weight='bold', fill=col)
    g.text(X(4.9), Y(56) - 22, 'spread ≤ 0.2 kg for 3 s', 10.5, fill=GRN)
    for t0, t1, lab in [(0, 2, 'IDLE'), (2, 4.9, 'LOADING'), (4.9, 7.9, 'STABILIZING'), (7.9, 12.6, 'RECORDED'), (16.2, 20, 'RECORDED')]:
        g.text((X(t0) + X(t1)) / 2, cy + ch - 10, lab, 9.5, 'middle', fill=GREY)
    # rules
    g.box(850, 110, 520, 250, 'Thresholds (for a 0.1 kg-division scale)', '', '#fff', GREY, 13, top=True)
    rules = [('Sampling', 'every frame the indicator sends (about 10 per second)'), ('Spike filter', 'median of 3 samples'),
             ('Session starts', 'weight above 2.0 kg'), ('Stable', 'max − min ≤ 0.2 kg for 3 s and at least 6 samples'),
             ('Recorded value', 'mean of the stable window, rounded to 0.1 kg'), ('Re-arm', 'change of more than 1.0 kg or 2 % (3 samples in a row)'),
             ('Empty', '≤ 0.5 kg (or negative) for 2 s, or a stable residue under 2 kg'), ('Never settles', 'after 90 s: flagged average, once')]
    for i, (a, b) in enumerate(rules):
        g.text(866, 162 + i * 25, a, 11.5, weight='bold'); g.text(980, 162 + i * 25, b, 11.5, fill=GREY)
    # state machine
    sy = 430
    S = {'IDLE': (80, sy + 60), 'LOADING': (380, sy + 60), 'STABILIZING': (700, sy + 60), 'RECORDED': (1040, sy + 60)}
    for n, (x, y) in S.items():
        g.rect(x, y, 200, 70, TEAL_L if n != 'RECORDED' else GRN_L, TEAL if n != 'RECORDED' else GRN, 35, 2.5); g.text(x + 100, y + 32, n, 15, 'middle', 'bold')
    g.text(180, sy + 110, 'scale empty', 10.5, 'middle', fill=GREY); g.text(480, sy + 110, 'weight moving', 10.5, 'middle', fill=GREY)
    g.text(800, sy + 110, 'inside tolerance, timing', 10.5, 'middle', fill=GREY); g.text(1140, sy + 110, 'latched: no more records', 10.5, 'middle', fill=GREY)
    g.arrow([(280, sy + 85), (380, sy + 85)], 'weight > 2 kg\nopen session', TEAL, lpos=(330, sy + 62))
    g.arrow([(580, sy + 85), (700, sy + 85)], 'spread ≤ tol\nfor 0.5 s', TEAL, lpos=(640, sy + 62))
    g.arrow([(800, sy + 60), (800, sy + 20), (480, sy + 20), (480, sy + 60)], 'spread exceeded: restart the 3 s timer', AMB, lpos=(640, sy + 12))
    g.arrow([(900, sy + 85), (1040, sy + 85)], 'stable 3 s', GRN, lpos=(970, sy + 76))
    g.arrow([(1140, sy + 130), (1140, sy + 200), (480, sy + 200), (480, sy + 132)], 'weight leaves the latched value by more than the re-arm band  (feed added or removed)', AMB, lpos=(810, sy + 192))
    g.arrow([(1240, sy + 95), (1320, sy + 95), (1320, sy + 300), (180, sy + 300), (180, sy + 132)], 'empty for 2 s  →  emit REMOVED, close session', BLUE, lpos=(750, sy + 292))
    g.arrow([(430, sy + 130), (430, sy + 250), (230, sy + 250), (230, sy + 132)], 'empty before any record: close silently (bump, cleaning)', GREY, '5 4', lpos=(330, sy + 268), lsize=10)
    # decision at latch
    g.box(960, sy + 222, 330, 62, 'On every “stable 3 s”', 'one of the four cases below', '#fff', GRN, 12.5, 11)
    dy = sy + 340
    cases = [('First stable weight of the session', 'NEW record + long beep', GRN), ('Higher than latched by > re-arm band', 'ADD record, same session', GRN),
             ('Lower, but not empty', 'PARTIAL record, peak kept', AMB), ('Back within re-arm band of latched', 'No record (bump / lean)', GREY)]
    for i, (a, b, c) in enumerate(cases):
        x = 60 + i * 328
        g.box(x, dy, 308, 64, a, b, '#fff', c, 12, 11.5)
    g.para(60, dy + 92, 'Why duplicates cannot happen: a record is only possible on the transition into RECORDED, and that state can only be left by a real change '
           'of weight. The feed quantity of a session is its peak stable weight, so intermediate pauses while stacking bags, loads left for hours, and loads '
           'lifted and replaced all count once. After a power cut the latched weight is restored from flash and the same rules continue.', 1280, 12, GREY)
    g.save('G07-stable-weight-algorithm.svg')


# ------------------------------------------------------------------ G08
def g08():
    g = G(1400, 760, 'Graphic 8 – Internet communication and automatic notification flow',
          'Store first, upload second, delete only after the server confirms. A lost connection or lost reply can delay a record but not lose or double it.', 'DATA FLOW')
    lanes = [('ESP32 – weighing task', 60), ('ESP32 – flash queue', 300), ('ESP32 – uploader task', 540), ('Apps Script', 800), ('Google Sheet', 1030), ('Telegram → phone', 1230)]
    for t, x in lanes:
        g.box(x, 100, 150, 44, t, '', TEAL_L, TEAL, 11.5); g.line([(x + 75, 144), (x + 75, 720)], '#b8c4cc', 1.5, '5 5')
    c = {t: x + 75 for t, x in lanes}; W, Q, U, A, S, T = [c[t] for t, _ in lanes]
    def msg(y, a, b, label, col=INK, dash=None):
        g.arrow([(a, y), (b, y)], '', col, dash); g.text((a + b) / 2, y - 7, label, 11, 'middle', fill=col)
    g.text(30, 178, 'NORMAL', 11, weight='bold', fill=GRN, rot=None)
    msg(190, W, Q, '1. append record #157 (JSON line)', GRN)
    msg(225, Q, U, '2. oldest un-acknowledged line', GRN)
    msg(260, U, A, '3. HTTPS POST  {token, device, rec}', GRN)
    msg(295, A, S, '4. already have SCALE-01-000157?  no → add row', GRN)
    msg(330, A, T, '5. sendMessage “Feed Measurement Recorded”', GRN)
    msg(365, A, U, '6. {"ok":true}', GRN, '5 4')
    msg(400, U, Q, '7. advance pointer (acknowledge)', GRN)
    g.line([(30, 425), (1370, 425)], '#d5dde2', 1)
    g.text(30, 448, 'NO INTERNET', 11, weight='bold', fill=RED)
    msg(465, W, Q, 'records keep being appended (about 3000 fit)', RED)
    msg(500, U, A, 'POST fails / times out', RED); g.text(A - 40, 496, '✕', 16, fill=RED, weight='bold')
    g.box(U - 110, 515, 220, 44, 'retry: 15 s, 30 s … max 5 min', '', RED_L, RED, 11)
    g.text(Q, 590, 'yellow LED blinks = records waiting', 10.5, 'middle', fill=AMB)
    g.line([(30, 610), (1370, 610)], '#d5dde2', 1)
    g.text(30, 633, 'REPLY LOST', 11, weight='bold', fill=AMB)
    msg(650, U, A, 'same record sent again', AMB); msg(680, A, S, 'UID exists → ignore, no second message', AMB); msg(708, A, U, '{"ok":true}', AMB, '5 4')
    g.box(1010, 440, 360, 150, 'Watchdogs on the server', 'Heartbeat from the device every 15 min. Timer every 15 min: no heartbeat for 40 min → “offline” alert; '
          'feeding slot passed with no weighing → “missed feeding” alert. 8:30 pm → daily summary with totals and stock check.', '#fff', BLUE, 12.5, 11)
    g.save('G08-communication-flow.svg')


# ------------------------------------------------------------------ G09
def g09():
    g = G(1300, 720, 'Graphic 9 – What arrives on the phone',
          'Left: Telegram messages exactly as the backend formats them. Right: the web dashboard served by the same Apps Script.', 'MOCK-UP WITH SAMPLE DATA')
    g.phone(60, 100, 330, 590)
    g.rect(69, 109, 312, 54, TEAL, TEAL, 0); g.text(90, 142, 'Fish Farm Scale Bot', 15, weight='bold', fill='#fff')
    def bubble(y, lines, h, fill='#fff', stroke='#d5dde2'):
        g.rect(82, y, 276, h, fill, stroke, 10, 1)
        for i, (t, b) in enumerate(lines): g.text(94, y + 20 + i * 17, t, 11.5 if not b else 12, weight='bold' if b else 'normal')
    bubble(176, [('🐟 Fish Farm – Feed Measurement Recorded', 1), ('Date: 17 November 2026', 0), ('Time: 8:35 AM', 0), ('Stable weight: 52.6 kg', 1),
                 ('Machine ID: SCALE-01', 0), ('Record ID: 000157', 0), ('Feeding: Morning (Attendant A)', 0), ('Status: Successfully recorded', 0),
                 ('Today so far: 52.6 kg in 1 load(s)', 0)], 168, GRN_L, GRN)
    bubble(354, [('⏰ Missed feeding?', 1), ('No feed was weighed for “Afternoon”', 0), ('(due 13:00 ± 60 min, Attendant A).', 0)], 66, AMB_L, AMB)
    bubble(430, [('🔴 SCALE-01 has been offline for 42 min', 1), ('(power or internet). Weighings are still', 0), ('stored on the device.', 0)], 66, RED_L, RED)
    bubble(506, [('📊 Fish Farm – feed summary 17 Nov 2026', 1), ('Today: 228.4 kg in 3 load(s), 1 flagged', 0), ('Last 7 days: 1,540.2 kg', 0), ('This month: 3,912.6 kg', 0),
                 ('Feed store should now hold about 1,121.6 kg', 0), ('• Attendant A: 131.0 kg  • B: 97.4 kg', 0)], 118)
    # dashboard
    dx = 470
    g.rect(dx, 100, 780, 590, PANEL, '#d5dde2', 14)
    g.text(dx + 24, 136, 'Fish Farm – feed weighed', 18, weight='bold')
    for i, (a, b, cc) in enumerate([('Today', '228.4 kg', '3 loads'), ('Last 7 days', '1,540.2 kg', '21 loads'), ('This month', '3,912.6 kg', '52 loads')]):
        x = dx + 24 + i * 248
        g.rect(x, 152, 236, 76, '#fff', '#d5dde2', 10, 1); g.text(x + 14, 174, a, 11, fill=GREY); g.text(x + 14, 202, b, 21, weight='bold'); g.text(x + 14, 220, cc, 11, fill=GREY)
    g.rect(dx + 24, 242, 732, 44, '#fff', '#d5dde2', 10, 1)
    g.text(dx + 38, 269, '🟢 SCALE-01 – last seen 20:25, signal −61 dBm, 0 records waiting, scale link OK, supply 12.1 V', 11.5)
    g.text(dx + 24, 312, "Today's loads", 13, weight='bold')
    g.rect(dx + 24, 322, 732, 150, '#fff', '#d5dde2', 10, 1)
    cols = [0, 80, 150, 260, 380, 480]
    for j, hname in enumerate(['Time', 'kg', 'Feeding', 'Attendant', 'Status', 'Check']): g.text(dx + 38 + cols[j], 344, hname, 11, weight='bold', fill=GREY)
    data = [('08:35:10', '78.4', 'Morning', 'Attendant A', 'CLOSED', ''), ('13:04:41', '52.6', 'Afternoon', 'Attendant A', 'CLOSED', ''),
            ('17:48:02', '97.4', 'Evening', 'Attendant B', 'CLOSED', 'feed taken off and put back'), ('22:10:00', '—', '', '', '', '')]
    for i, r in enumerate(data[:3]):
        y = 370 + i * 32; g.line([(dx + 34, y - 18), (dx + 746, y - 18)], '#e6ebee', 1)
        for j, v in enumerate(r): g.text(dx + 38 + cols[j], y, v, 12, weight='bold' if j == 1 else 'normal', fill=RED if j == 5 else INK)
    g.text(dx + 24, 500, 'Last 14 days (kg per day)', 13, weight='bold')
    g.rect(dx + 24, 510, 480, 160, '#fff', '#d5dde2', 10, 1)
    vals = [210, 224, 198, 231, 0, 219, 226, 215, 240, 222, 208, 229, 233, 228]
    for i, v in enumerate(vals):
        x = dx + 44 + i * 32; hgt = v * 0.5
        g.rect(x, 648 - hgt, 20, max(hgt, 2), TEAL if v else RED, TEAL if v else RED, 2); g.text(x + 10, 663, 4 + i, 9.5, 'middle', fill=GREY)
    g.text(dx + 44 + 4 * 32 + 10, 640, '0', 10, 'middle', fill=RED, weight='bold')
    g.rect(dx + 520, 510, 236, 160, '#fff', '#d5dde2', 10, 1); g.text(dx + 534, 534, 'Feed store reconciliation', 12, weight='bold')
    g.para(dx + 534, 556, 'Expected in store now: 1,121.6 kg\nLast count differed from expected by −38.0 kg', 210, 11.5)
    g.para(dx + 534, 612, 'A negative difference means feed left the store without being weighed, or weighed feed never left.', 210, 10.5, GREY)
    g.save('G09-phone-notification-dashboard.svg')


# ------------------------------------------------------------------ G10
def g10():
    g = G(1400, 800, 'Graphic 10 – Assembly and field installation, step by step', 'Each step has a pass criterion. Do not move on until it is met.', 'BUILD SEQUENCE')
    steps = [('Identify the indicator', 'Photograph the label, rear connectors and inside. Find the serial port or the menu item that enables it.', 'PASS: model, port type and baud rate written down'),
             ('Bench prototype', 'ESP32 + MAX3232 + DS3231 on a breadboard, powered from USB. Flash the firmware.', 'PASS: “status” answers on the serial monitor'),
             ('Sniff the scale', 'Connect GND and the TXD pin only. Type “sniff on”, load and unload the scale.', 'PASS: weights on screen match the display'),
             ('Backend', 'Create the Google Sheet, paste Code.gs, run setup(), deploy, create the Telegram bot.', 'PASS: “test” command produces a phone message'),
             ('Tune and soak-test', 'Run the 12 test cases in the build guide for 3 days beside the scale.', 'PASS: no duplicates, no missed weighings'),
             ('Build the board', 'Solder the carrier PCB (or strip-board), fit modules, set the buck converter to 5.1 V BEFORE plugging the ESP32.', 'PASS: 5.1 V and 3.3 V measured'),
             ('Box it', 'Mount PCB on stand-offs, fit glands downwards, silica gel, label terminals.', 'PASS: lid closed, LEDs visible'),
             ('Install', 'Clamp beside the indicator, conduit for cables, drip loops, UPS and router in the feed store.', 'PASS: three test weighings arrive on the phone'),
             ('Hand over', 'Show attendants: load, wait for the beep and green light, unload. Nothing else.', 'PASS: each attendant does it unaided')]
    for i, (t, b, p) in enumerate(steps):
        x = 40 + (i % 3) * 450; y = 100 + (i // 3) * 228
        g.rect(x, y, 430, 208, PANEL, '#d5dde2', 12)
        g.num(x + 28, y + 30, i + 1); g.text(x + 52, y + 36, t, 15, weight='bold')
        yy = g.para(x + 20, y + 66, b, 250, 12, GREY)
        g.rect(x + 14, y + 164, 402, 30, GRN_L, GRN, 6, 1); g.text(x + 24, y + 184, p, 11, fill=GRN, weight='bold')
        ix, iy = x + 300, y + 60
        if i == 0:
            g.rect(ix, iy, 100, 64, '#263238', INK, 6); g.rect(ix + 8, iy + 8, 84, 24, '#0b3d2e', '#0b3d2e', 2); g.text(ix + 50, iy + 26, '52.6', 14, 'middle', 'bold', '#7CFC9A', mono=True)
            g.rect(ix + 30, iy + 42, 40, 14, '#90a4ae', INK, 3); g.text(ix + 50, iy + 82, 'RS-232?', 10.5, 'middle', fill=RED, weight='bold')
        elif i in (1, 5):
            g.rect(ix, iy, 100, 80, '#e8f3ea', GRN, 4); g.rect(ix + 30, iy + 8, 40, 60, TEAL_L, TEAL, 3)
            g.rect(ix + 6, iy + 10, 18, 22, AMB_L, AMB, 2); g.rect(ix + 76, iy + 10, 18, 22, '#fff', BLUE, 2); g.rect(ix + 76, iy + 40, 18, 22, '#fff', BLUE, 2)
        elif i == 2:
            g.rect(ix, iy, 100, 70, '#102027', INK, 4)
            for j, s_ in enumerate(['ST,GS,+ 52.6kg', 'ST,GS,+ 52.6kg', 'US,GS,+ 31.2kg']): g.text(ix + 6, iy + 20 + j * 16, s_, 8.5, fill='#7CFC9A', mono=True)
        elif i == 3:
            g.rect(ix, iy, 100, 80, '#fff', GRN, 4)
            for r in range(1, 5): g.line([(ix, iy + r * 16), (ix + 100, iy + r * 16)], '#c8d6cd', 1)
            for cc in (33, 66): g.line([(ix + cc, iy), (ix + cc, iy + 80)], '#c8d6cd', 1)
            g.rect(ix, iy, 100, 16, GRN_L, GRN, 2, 1)
        elif i == 4:
            for j in range(3): g.rect(ix + j * 8, iy + 50 - j * 18, 80, 18, '#e8d5a8', '#8d6e3a', 5)
            g.text(ix + 50, iy + 92, '× 12 cases', 10.5, 'middle', fill=GREY)
        elif i == 6:
            g.rect(ix + 10, iy, 80, 76, '#eceff1', INK, 8, 2)
            for j, cc in enumerate([GRN, '#f2a541', RED]): g.circle(ix + 30 + j * 20, iy + 26, 5, cc, INK)
            for j in range(2): g.rect(ix + 28 + j * 30, iy + 76, 14, 12, '#455a64', INK, 2)
        elif i == 7:
            g.scale(ix - 10, iy + 78, 0.5, False); g.rect(ix + 90, iy + 20, 22, 28, TEAL_L, TEAL, 3)
        else:
            g.circle(ix + 50, iy + 34, 30, GRN_L, GRN, 3); g.text(ix + 50, iy + 44, '♪', 28, 'middle', fill=GRN); g.text(ix + 50, iy + 86, 'beep = done', 10.5, 'middle', fill=GRN, weight='bold')
    g.save('G10-assembly-installation.svg')


def index():
    """Single self-contained page: every SVG embedded as a data URI, so the
    file works when opened on its own (phone, email, chat attachment)."""
    import base64
    files = sorted(f for f in os.listdir(OUT) if f.endswith('.svg'))
    parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width, initial-scale=1">'
             '<title>Smart feed scale graphics</title><style>'
             'body{font-family:system-ui,sans-serif;margin:0;padding:16px;background:#f3f6f8;color:#13232e}'
             'h1{font-size:20px;max-width:1400px;margin:8px auto 4px}p{max-width:1400px;margin:0 auto 16px;color:#5b6b76}'
             'nav{max-width:1400px;margin:0 auto 16px;display:flex;flex-wrap:wrap;gap:6px}'
             'nav a{background:#fff;border:1px solid #d5dde2;border-radius:6px;padding:4px 10px;color:#1f7a8c;text-decoration:none;font-size:14px}'
             'figure{max-width:1400px;margin:0 auto 24px}'
             'img{width:100%;height:auto;display:block;background:#fff;border:1px solid #d5dde2;border-radius:10px}'
             '</style></head><body><h1>Smart fish-feed weighing system: the ten graphics</h1>'
             '<p>This page is self-contained. Tap a graphic to open it full size.</p><nav>']
    parts += [f'<a href="#g{i+1}">{i+1}</a>' for i in range(len(files))]
    parts.append('</nav>')
    for i, f in enumerate(files):
        b64 = base64.b64encode(open(os.path.join(OUT, f), 'rb').read()).decode()
        uri = 'data:image/svg+xml;base64,' + b64
        parts.append(f'<figure id="g{i+1}"><a href="{uri}" target="_blank"><img src="{uri}" alt="Graphic {i+1}"></a></figure>')
    parts.append('</body></html>')
    with open(os.path.join(OUT, 'index.html'), 'w') as fh:
        fh.write('\n'.join(parts))


if __name__ == '__main__':
    for f in (g01, g02, g03, g04, g05, g06, g07, g08, g09, g10): f()
    index()
    print('wrote', len(os.listdir(OUT)), 'files to', os.path.normpath(OUT))
