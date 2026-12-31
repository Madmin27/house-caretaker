"""Draws the two wiring diagrams of the test chassis. The pin numbers come from firmware/src/pins.h, so drawing and firmware cannot disagree.
python3 docs/make_test_chassis.py [folder] [en|tr]"""
import re, sys
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / 'firmware/src/pins.h').read_text().split('#ifdef TEST_CHASSIS')[1].split('#else')[0]
P = {k: int(v) for k, v in re.findall(r'(PIN_\w+) = (\d+)', src)}
# Header J1 of the ESP32-S3-DevKitC-1, from the antenna down to the USB sockets (docs.espressif.com, user guide v1.1)
J1 = ['3V3', '3V3', 'RST', 4, 5, 6, 7, 15, 16, 17, 18, 8, 3, 46, 9, 10, 11, 12, 13, 14, '5V', 'GND']
RED, BLACK, BLUE, GREEN, ORANGE, PURPLE, GREY = '#d3222a', '#1c1c1c', '#1f6fd1', '#17864b', '#c96a06', '#7b3fb5', '#8a8f94'

W = {
 'en': dict(cell='Cell', charger='Type-C charger', charger2='only while switched off', fuse='5 A fuse', switch='Switch', servo='Servos', servo2='left, then right', conv='MP1584, 5 V', div='47 kΩ + 10 kΩ', topin='middle to pin {} of the ESP32',
            to5='OUT+ to pin 5V', togb='OUT− to the blue rail', data='DATA to the 1 kΩ pair', rail3='Red rail', rail3b='for the sensors only', railg='Blue rail', mics='Both microphones',
            bat='Battery', batb='between 47 k and 10 k', data1='Data wire', data1b='of the servos', i2c='Three lasers', i2cb='and tilt sensor', front='Front laser', sl='Left floor laser', sr='Right floor laser', conv5='MP1584 OUT+', conv5b='never with USB',
            antenna='antenna', usb='USB sockets', k='1 kΩ', power='Power: battery to servos and 5 V', signals='ESP32: every wire is on this one row of pins'),
 'tr': dict(cell='Pil', charger='Type-C şarj kartı', charger2='yalnız anahtar kapalıyken', fuse='5 A sigorta', switch='Anahtar', servo='Servolar', servo2='önce sol, sonra sağ', conv='MP1584, 5 V', div='47K + 10K direnç', topin='ortası ESP32 pin {}',
            to5='OUT+ → 5V pini', togb='OUT− → mavi hat', data='DATA → iki adet 1K', rail3='Kırmızı hat', rail3b='yalnız sensörler için', railg='Mavi hat', mics='İki mikrofon',
            bat='Pil ölçümü', batb='47K ile 10K arası', data1='Veri kablosu', data1b='servoların', i2c='Üç lazer', i2cb='ve eğim sensörü', front='Ön lazer', sl='Sol zemin lazeri', sr='Sağ zemin lazeri', conv5='MP1584 OUT+', conv5b='USB ile birlikte ASLA',
            antenna='anten', usb='USB girişleri', k='1K', power='Güç: pilden servolara ve 5 volta', signals='ESP32: bütün kablolar bu tek sırada'),
}


class Svg:
    def __init__(s, w, h, label): s.w, s.h, s.label, s.a = w, h, label, []
    def box(s, x, y, w, h, fill='#fff', stroke=BLACK, r=8, sw=1.6): s.a.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def wire(s, pts, c, sw=4): s.a.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"/>')
    def dot(s, x, y, c, r=5): s.a.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
    def text(s, x, y, t, size=13, c=BLACK, anchor='middle', bold=False): s.a.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{anchor}" font-weight="{700 if bold else 400}">{escape(str(t))}</text>')
    def out(s): return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" role="img" aria-label="{escape(s.label)}" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif">'
                        f'<rect width="{s.w}" height="{s.h}" rx="12" fill="#fff"/>{"".join(s.a)}</svg>\n')


def power(t):
    d = Svg(400, 680, t['power']); L, R = 60, 340
    for i, x in enumerate((40, 210)):                                   # two cells in series
        d.box(x, 24, 144, 40, '#e8f0fa', BLUE, 6); d.box(x + 144, 35, 7, 18, '#c9ccd0', GREY, 2, 1)
        d.text(x + 72, 49, f'{t["cell"]} {i + 1}', 15, bold=True); d.text(x + 13, 50, '−', 18, bold=True); d.text(x + 131, 50, '+', 18, RED, bold=True)
    d.wire([(191, 44), (210, 44)], ORANGE); d.dot(200, 44, ORANGE)
    d.wire([(40, 44), (20, 44), (20, 104), (L, 104), (L, 122)], BLACK); d.wire([(200, 44), (200, 122)], ORANGE); d.wire([(361, 44), (380, 44), (380, 104), (R, 104), (R, 122)], RED)
    d.box(30, 122, 340, 62, '#f3f3f1'); d.text(200, 170, 'BMS 2S 4 A', 16, bold=True)
    for x, n, c in ((L, 'B−', BLACK), (200, 'BM', ORANGE), (R, 'B+', RED)): d.text(x, 141, n, 14, c, bold=True)
    d.text(L, 176, 'P−', 14, bold=True); d.text(R, 176, 'P+', 14, RED, bold=True)
    d.wire([(L, 184), (L, 632)], BLACK); d.wire([(R, 184), (R, 278)], RED)
    def mid(y, h, a, lines, fill='#fff'):
        d.wire([(L, y + 24), (110, y + 24)], BLACK); d.wire([(290, y + 24), (R, y + 24)], RED); d.dot(L, y + 24, BLACK); d.dot(R, y + 24, RED)
        d.box(110, y, 180, h, fill); d.text(200, y + 21, a, 15, bold=True)
        for i, q in enumerate(lines): d.text(200, y + 40 + 19 * i, q, 13)
    mid(206, 52, t['charger'], [t['charger2']], '#fff6df')
    d.box(R - 14, 278, 28, 46, '#ffe3e3', RED, 6); d.wire([(R, 284), (R, 318)], RED, 2); d.text(R - 24, 306, t['fuse'], 15, anchor='end', bold=True)
    d.wire([(R, 324), (R, 350)], RED); d.dot(R, 350, RED); d.wire([(R, 350), (R + 20, 374)], RED); d.dot(R, 380, RED); d.text(R - 24, 371, t['switch'], 15, anchor='end', bold=True)
    d.wire([(R, 380), (R, 632)], RED)
    mid(406, 74, t['servo'], [t['servo2'], t['data']], '#e9f5ee')
    mid(502, 74, t['conv'], [t['to5'], t['togb']], '#e8f0fa')
    mid(608, 52, t['div'], [t['topin'].format(P['PIN_BATTERY'])])
    return d.out()


def signals(t):
    row, top, X = 28, 52, 262
    d = Svg(400, top + 22 * row + 60, t['signals'])
    y = lambda p: top + J1.index(p) * row + row // 2
    d.box(X, 14, 128, d.h - 28, '#23262b', '#23262b', 10); d.box(X + 34, 6, 60, 30, '#c9ccd0', GREY, 4); d.text(X + 64, 26, t['antenna'], 13)
    for i, p in enumerate(J1):
        yy = top + i * row + row // 2; used = p in P.values() or p in ('5V', 'GND') or i == 0
        d.box(X + 6, yy - 6, 12, 12, '#e0b64a' if used else '#5a5f66', 'none', 2, 0); d.text(X + 26, yy + 5, p, 15 if used else 13, '#fff' if used else '#9aa1a9', 'start', used)
    d.text(X + 64, d.h - 40, t['usb'], 13, '#fff'); d.box(X + 14, d.h - 32, 40, 24, '#c9ccd0', GREY, 4); d.box(X + 74, d.h - 32, 40, 24, '#c9ccd0', GREY, 4)
    def panel(y0, y1, a, b='', fill='#fff', stroke=BLACK):
        d.box(8, y0, 146, y1 - y0, fill, stroke); m = (y0 + y1) / 2
        d.text(81, m + (5 if not b else -3), a, 14, bold=True)
        if b: d.text(81, m + 14, b, 13)
    def line(p, c, name=''):
        yy = y(p); d.wire([(154, yy), (X + 12, yy)], c)
        if name: d.box(172, yy - 9, 62, 18, '#fff', c, 5, 1.4); d.text(203, yy + 4.5, name, 13, c, bold=True)
    panel(y('3V3') - 14, y('3V3') + 28, t['rail3'], t['rail3b'], '#ffe9e9', RED); line('3V3', RED, '3V3')
    panel(y(P['PIN_MIC_SCK']) - 12, y(P['PIN_MIC_SD']) + 11, t['mics'], 'INMP441', '#f4eefa', PURPLE)
    for k, n in (('PIN_MIC_SCK', 'SCK'), ('PIN_MIC_WS', 'WS'), ('PIN_MIC_SD', 'SD')): line(P[k], PURPLE, n)
    yb = y(P['PIN_BATTERY']); panel(yb - 11, yb + 32, t['bat'], t['batb'], '#fff3e4', ORANGE); line(P['PIN_BATTERY'], ORANGE)
    a, b = y(P['PIN_BUS_TX']), y(P['PIN_BUS_RX']); m = (a + b) / 2; panel(a - 10, b + 14, t['data1'], t['data1b'], '#e9f5ee', GREEN)
    d.wire([(154, m), (165, m), (165, a), (X + 12, a)], GREEN); d.wire([(165, m), (165, b), (X + 12, b)], GREEN)
    for q in (a, b): d.box(178, q - 10, 50, 20, '#f4dfb8', '#9a7430', 6, 1.4); d.text(203, q + 5, t['k'], 13, bold=True)
    panel(y(P['PIN_SDA']) - 12, y(P['PIN_SCL']) + 12, t['i2c'], t['i2cb'], '#e8f0fa', BLUE); line(P['PIN_SDA'], BLUE, 'SDA'); line(P['PIN_SCL'], BLUE, 'SCL')
    for k, n in (('PIN_XSHUT_FRONT', 'front'), ('PIN_XSHUT_LEFT', 'sl'), ('PIN_XSHUT_RIGHT', 'sr')):
        yy = y(P[k]); panel(yy - 12, yy + 12, t[n], fill='#e8f0fa', stroke=BLUE); line(P[k], BLUE, 'XSHUT')
    yy = y('5V'); panel(yy - 12, yy + 12, t['conv5'], '', '#ffe9e9', RED); line('5V', RED, '5 V')
    yy = y('GND'); panel(yy - 12, yy + 12, t['railg'], '', '#ececec', BLACK); line('GND', BLACK, 'GND')
    d.text(81, d.h - 22, '5 V: ' + t['conv5b'], 13, RED, bold=True)
    return d.out()


if __name__ == '__main__':
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'docs/images'; lang = sys.argv[2] if len(sys.argv) > 2 else 'en'
    for name, f in (('power', power), ('signals', signals)): (folder / f'test-chassis-{name}.svg').write_text(f(W[lang]))
