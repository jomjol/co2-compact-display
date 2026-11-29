#!/usr/bin/env python3
"""Zeichnet den Verdrahtungsplan (Schaltplan mit Pinbelegung) als PNG."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.lines import Line2D

C = {'3v3': '#d62728', '5v': '#e67e00', 'gnd': '#222222', 'spi': '#1f5fbf', 'i2c': '#1f9d3a', 'io': '#8e44ad'}

fig, ax = plt.subplots(figsize=(16, 9.6), dpi=130)
ax.set_xlim(0, 16); ax.set_ylim(0, 9.8); ax.axis('off')
fig.patch.set_facecolor('white')


def box(x0, y0, x1, y1, title, sub='', fc='#eef2f7', ec='#345', ty=None):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle='round,pad=0,rounding_size=0.12',
                                fc=fc, ec=ec, lw=1.8, zorder=2))
    ty = y1 + 0.32 if ty is None else ty
    ax.text((x0 + x1) / 2, ty, title, ha='center', va='center', fontsize=12, fontweight='bold', color='#123')
    if sub:
        ax.text((x0 + x1) / 2, ty - 0.3, sub, ha='center', va='center', fontsize=9, color='#456')


def wire(x0, x1, y, col, label=None, lab_dy=0.14):
    ax.plot([x0, x1], [y, y], color=C[col], lw=2.6, solid_capstyle='round', zorder=3)
    ax.plot([x0, x1], [y, y], 'o', color=C[col], ms=4.5, zorder=4)
    if label:
        ax.text((x0 + x1) / 2, y + lab_dy, label, ha='center', va='bottom', fontsize=9, color=C[col], fontweight='bold')


def pin_in(x, y, text, side):
    ha = 'left' if side == 'l' else 'right'
    dx = 0.14 if side == 'l' else -0.14
    ax.text(x + dx, y, text, ha=ha, va='center', fontsize=10, family='monospace', zorder=5)


def gnd_symbol(x, y):
    ax.plot([x, x], [y, y - 0.12], color=C['gnd'], lw=2.2, zorder=3)
    for i, w in enumerate((0.22, 0.14, 0.07)):
        ax.plot([x - w, x + w], [y - 0.12 - i * 0.07] * 2, color=C['gnd'], lw=2.2, zorder=3)


# ---------------- ESP32 ----------------
EX0, EX1 = 6.6, 9.4
box(EX0, 1.25, EX1, 8.85, 'ESP32 DevKit', 'ESP32-WROOM-32 · 3,3-V-Logik', fc='#e8f3ec', ec='#1c5', ty=9.35)
ax.text((EX0 + EX1) / 2, 0.95, 'USB (5 V) = Spannungsversorgung', ha='center', fontsize=9, color=C['5v'], fontweight='bold')

# ---------------- Display ----------------
DX0, DX1 = 0.6, 3.5
box(DX0, 3.3, DX1, 8.85, 'GC9A01 Rund-Display', '1,28" · 240×240 · SPI', ty=9.35)
left = [(8.2, '3V3', 'VCC', '3v3', '3,3 V'), (7.5, 'GND', 'GND', 'gnd', 'GND'),
        (6.7, 'GPIO18', 'SCL', 'spi', 'SCLK'), (6.0, 'GPIO23', 'SDA', 'spi', 'MOSI'),
        (5.3, 'GPIO5', 'CS', 'spi', 'CS'), (4.6, 'GPIO16', 'DC', 'spi', 'DC'),
        (3.9, 'GPIO17', 'RST', 'spi', 'RST')]
for y, esp, disp, col, lab in left:
    wire(DX1, EX0, y, col, lab)
    pin_in(DX1, y, disp, 'r')
    pin_in(EX0, y, esp, 'l')
ax.text(2.05, 3.05, 'Pin-Reihenfolge im Plan nach Verdrahtung,\nnicht nach Platinenbeschriftung', ha='center', va='top',
        fontsize=8, color='#666', style='italic')

# ---------------- SCD30 ----------------
SX0, SX1 = 12.4, 15.4
box(SX0, 5.5, SX1, 8.85, 'SCD30', 'CO₂ · Temperatur · rel. Feuchte · I²C 0x61', ty=9.35)
right_scd = [(8.2, '3V3', 'VDD', '3v3', '3,3 V'), (7.5, 'GND', 'GND', 'gnd', 'GND'),
             (6.7, 'GPIO21', 'SDA', 'i2c', 'I²C SDA'), (6.0, 'GPIO22', 'SCL', 'i2c', 'I²C SCL')]
for y, esp, p, col, lab in right_scd:
    wire(EX1, SX0, y, col, lab)
    pin_in(EX1, y, esp, 'r')
    pin_in(SX0, y, p, 'l')
ax.text((SX0 + SX1) / 2 + 0.0, 5.7, 'SEL offen (I²C) · RDY/PWM frei', ha='center', va='bottom', fontsize=8,
        color='#666', style='italic', zorder=5)

# ---------------- Taster ----------------
BX0, BX1 = 12.4, 15.4
box(BX0, 4.15, BX1, 5.2, '', fc='#fbeeee', ec='#a33')
ax.text((BX0 + BX1) / 2, 4.97, 'Taster', ha='center', va='center', fontsize=11, fontweight='bold', color='#123', zorder=5)
ax.text((BX0 + BX1) / 2, 4.38, '6×6 mm Tact-Switch', ha='center', va='center', fontsize=8.5, color='#456', zorder=5)
wire(EX1, BX0, 4.6, 'io', 'Eingang, Pull-up intern')
pin_in(EX1, 4.6, 'GPIO4', 'r')
ax.plot([BX1, BX1 + 0.55], [4.6, 4.6], color=C['gnd'], lw=2.6, zorder=3)
gnd_symbol(BX1 + 0.55, 4.6)
ax.text(BX1 - 0.14, 4.6, '2', ha='right', va='center', fontsize=10, family='monospace', zorder=5)
pin_in(BX0, 4.6, '1', 'l')

# ---------------- WS2812 ----------------
LX0, LX1 = 12.4, 15.4
box(LX0, 1.6, LX1, 3.95, '', fc='#fffbe6', ec='#a82')
ax.text((LX0 + LX1) / 2, 3.68, 'WS2812', ha='center', va='center', fontsize=11, fontweight='bold', color='#123', zorder=5)
ax.text((LX0 + LX1) / 2, 1.8, 'Warn-LED (rot ab 1400 ppm)', ha='center', va='center', fontsize=8.5, color='#456', zorder=5)
# GPIO13 -> 330 Ohm -> DIN
wire(EX1, LX0, 3.7, 'io')
ax.add_patch(Rectangle((10.35, 3.7 - 0.13), 1.0, 0.26, fc='white', ec=C['io'], lw=2, zorder=5))
ax.text(10.85, 3.7, '330 Ω', ha='center', va='center', fontsize=8.5, zorder=6)
ax.text(10.85, 3.7 + 0.32, 'Daten', ha='center', va='bottom', fontsize=9, color=C['io'], fontweight='bold')
pin_in(EX1, 3.7, 'GPIO13', 'r')
pin_in(LX0, 3.7, 'DIN', 'l')
wire(EX1, LX0, 3.0, '5v', '5 V (VIN)')
pin_in(EX1, 3.0, 'VIN', 'r')
pin_in(LX0, 3.0, 'VDD', 'l')
wire(EX1, LX0, 2.3, 'gnd', 'GND')
pin_in(EX1, 2.3, 'GND', 'r')
pin_in(LX0, 2.3, 'GND', 'l')

# ---------------- Legende und Hinweise ----------------
leg = [Line2D([0], [0], color=C['3v3'], lw=3, label='3,3 V'), Line2D([0], [0], color=C['5v'], lw=3, label='5 V'),
       Line2D([0], [0], color=C['gnd'], lw=3, label='GND'), Line2D([0], [0], color=C['spi'], lw=3, label='SPI (Display)'),
       Line2D([0], [0], color=C['i2c'], lw=3, label='I²C (SCD30)'), Line2D([0], [0], color=C['io'], lw=3, label='GPIO (Taster, LED)')]
ax.legend(handles=leg, loc='lower left', bbox_to_anchor=(0.0, 0.0), ncol=3, frameon=True, fontsize=9, title='Leitungen')
ax.text(15.9, 0.15,
        'Empfehlung: 100 µF Elko zwischen 5 V und GND nahe der WS2812.\nAlle GPIO-Signale mit 3,3 V; Masse aller Baugruppen gemeinsam.',
        ha='right', va='bottom', fontsize=8.5, color='#555')
ax.text(0.2, 9.65, 'Verdrahtungsplan · CO₂-Rundanzeige (ESP32 + GC9A01 + SCD30 + Taster + WS2812)', fontsize=15,
        fontweight='bold', color='#123', va='center')

fig.savefig('schaltplan.png', bbox_inches='tight', facecolor='white')
print('ok')
