#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460): a usina em corte com
turbina girando, medidor de latão e tanque-bateria enchendo. Dia sintético
de exemplo rotulado, valores reais da demo."""
import math
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 820, 460
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_R = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"


def fonte(tam, negrito=True):
    return ImageFont.truetype(SERIF if negrito else SERIF_R, tam)


def turbina(d, cx, cy, raio, angulo):
    for k in range(3):
        a = angulo + k * 2 * math.pi / 3
        ponta = (cx + raio * math.cos(a), cy + raio * math.sin(a))
        lado = (cx + raio * 0.55 * math.cos(a + 0.55), cy + raio * 0.55 * math.sin(a + 0.55))
        d.polygon([(cx, cy), ponta, lado], fill=(201, 138, 45), outline=(138, 95, 28))
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=(23, 63, 58), outline=(138, 95, 28), width=3)


def cena(quadro=0, total=12):
    img = Image.new("RGB", (W, H), (18, 43, 39))
    d = ImageDraw.Draw(img)
    # parede de tijolos da usina
    d.rectangle([34, 26, W - 34, H - 26], fill=(246, 240, 221), outline=(110, 81, 50), width=4)
    for y in range(54, H - 30, 28):
        d.line([(38, y), (W - 38, y)], fill=(214, 196, 172), width=2)
    for x in range(92, W - 40, 58):
        d.line([(x, 30), (x, H - 30)], fill=(224, 210, 188), width=2)
    d.text((58, 44), "ARA 922 · Energia", font=fonte(29), fill=(23, 63, 58))
    d.text((58, 82), "usina em corte — dia sintético de exemplo, simulação rotulada",
           font=fonte(16, False), fill=(93, 106, 88))
    d.rectangle([W - 252, 44, W - 50, 76], fill=(201, 138, 45), outline=(138, 95, 28), width=2)
    d.text((W - 238, 52), "SIMULAÇÃO ROTULADA", font=fonte(13), fill=(43, 29, 8))
    # três salas do corte
    salas = [(58, 122, 300, 356), (318, 122, 542, 356), (560, 122, 762, 356)]
    for x0, y0, x1, y1 in salas:
        d.rectangle([x0, y0, x1, y1], fill=(255, 252, 240), outline=(138, 95, 28), width=3)
    d.text((179, 134), "SALA DAS TURBINAS", font=fonte(14), fill=(138, 95, 28), anchor="ma")
    turbina(d, 140, 222, 58, quadro * 0.52)
    turbina(d, 238, 222, 42, -quadro * 0.34)
    d.text((179, 306), "17.980 kWh gerados", font=fonte(18), fill=(23, 63, 58), anchor="ma")
    d.text((179, 330), "solar 3.900 · eólica 6.520 · hidro 7.560",
           font=fonte(11.5, False), fill=(93, 106, 88), anchor="ma")
    # medidor de latão
    d.text((430, 134), "MEDIDOR DE LATÃO", font=fonte(14), fill=(138, 95, 28), anchor="ma")
    d.pieslice([350, 168, 510, 328], 180, 360, fill=(255, 248, 226), outline=(138, 95, 28), width=4)
    for frac in (0, 0.25, 0.5, 0.75, 1.0):
        a = math.pi * (1 - frac)
        d.line([(430 + 66 * math.cos(a), 248 - 66 * math.sin(a)),
                (430 + 76 * math.cos(a), 248 - 76 * math.sin(a))], fill=(138, 95, 28), width=3)
    ang = math.pi * (1 - 0.932) + 0.02 * math.sin(quadro * 1.3)  # 93,2% de autossuficiência
    d.line([(430, 248), (430 + 64 * math.cos(ang), 248 - 64 * math.sin(ang))],
           fill=(160, 61, 42), width=5)
    d.ellipse([422, 240, 438, 256], fill=(138, 95, 28))
    d.text((430, 292), "93,2% autossuficiência", font=fonte(17), fill=(23, 63, 58), anchor="ma")
    d.text((430, 318), "pico de carga 985 kW às 19h", font=fonte(13, False),
           fill=(93, 106, 88), anchor="ma")
    # tanque-bateria enchendo ao longo dos quadros
    d.text((661, 134), "TANQUE-BATERIA", font=fonte(14), fill=(138, 95, 28), anchor="ma")
    d.rounded_rectangle([622, 164, 700, 312], radius=10, fill=(233, 226, 201),
                        outline=(110, 81, 50), width=4)
    nivel = 0.5 - 0.385 * (quadro / (total - 1))  # SOC 300 -> 69 kWh de 600
    y_nivel = 312 - 148 * nivel
    d.rectangle([626, y_nivel, 696, 308], fill=(201, 138, 45))
    d.text((661, 322), "SOC final 69,0 kWh", font=fonte(15), fill=(23, 63, 58), anchor="ma")
    d.text((58, H - 58), "bateria de 600 kWh entregou 557,0 kWh · déficit 568,0 kWh · 667,2 kg CO2",
           font=fonte(15), fill=(138, 95, 28))
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    quadros = [cena(i) for i in range(12)]
    quadros[5].save(os.path.join(RAIZ, "assets", "print.png"))
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=180, loop=0)
    print("assets/print.png e assets/demo.gif gerados (820x460)")


if __name__ == "__main__":
    main()
