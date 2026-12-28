#!/usr/bin/env python3
"""Положение солнца и длина тени. Время солнечное, рефракция не учтена.
Пример: python3 sun.py --lat 43.2 --height 12
"""
import argparse, math

def sun(lat, day, hour):
    """Возвращает высоту и азимут (от севера по часовой) в градусах."""
    p = math.radians(lat)
    d = math.radians(23.44) * math.sin(2 * math.pi * (284 + day) / 365)
    h = math.radians(15 * (hour - 12))
    alt = math.asin(math.sin(p) * math.sin(d) + math.cos(p) * math.cos(d) * math.cos(h))
    e = -math.cos(d) * math.sin(h)
    n = math.cos(p) * math.sin(d) - math.sin(p) * math.cos(d) * math.cos(h)
    return math.degrees(alt), math.degrees(math.atan2(e, n)) % 360

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--lat", type=float, required=True, help="широта, юг со знаком минус")
    a.add_argument("--height", type=float, default=10, help="высота препятствия, м")
    o = a.parse_args()
    if not -90 <= o.lat <= 90:
        a.error("широта должна быть от -90 до 90")
    for name, day in (("21 марта", 80), ("21 июня", 172), ("21 декабря", 355)):
        print(f"\n{name}\nчас  высота  азимут  тень от {o.height:g} м")
        for hour in range(6, 21, 2):
            alt, az = sun(o.lat, day, hour)
            if alt > 1:
                print(f"{hour:>3}  {alt:5.1f}°  {az:5.0f}°  {o.height / math.tan(math.radians(alt)):6.1f} м")
