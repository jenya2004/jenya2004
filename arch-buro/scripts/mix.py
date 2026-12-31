#!/usr/bin/env python3
"""Случайные тройки для изобретателя: концепция × здание × источник вне архитектуры.

  python3 mix.py [--seed 7] [--n 12]
  python3 mix.py --forms [--seed 7] [--n 12]   пары операций формы × источник

Одинаковый seed даёт одинаковый набор, поэтому удачный бросок можно повторить.
"""
import argparse, random, re
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "references"
OUT = """термитник: тяга и ночная прохлада|шишка: сама открывается от сухости|кость: материал только там, где сила|раковина: кривизна вместо толщины|корни мангра: пропускают воду и держат берег|осиное гнездо: лёгкие слои воздуха|кактус: рёбра дают себе тень|лист лотоса: вода уносит грязь|пчелиный рой: свод из висящих тел|дюна: форму лепит ветер
корзина: прочность из тонких прутьев|кимоно: крой из прямых полос без отходов|лодка: рёбра и обшивка|веер: складывается вокруг одной точки|юрта: собирается за часы и дышит|шов кинцуги: ремонт виден и красив|мост из верёвок: каждый год плетут заново|парус: ткань работает от ветра|бочка: клёпки держит обруч|ковёр: рамка, поле, центр
рынок: порядок без стен|фуга: одна тема на разных голосах|приливы: место меняется два раза в день|театр кукол: тень больше предмета|чайная церемония: путь важнее комнаты|караван: дом из остановок|библиотечная карточка: след прежних людей|перекрёсток: встреча без приглашения|колодец: общая нужда собирает людей|сад камней: пустота как главное""".replace("\n", "|").split("|")

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--seed", type=int, default=None); a.add_argument("--n", type=int, default=12)
    a.add_argument("--forms", action="store_true", help="скрещивать операции формы из inspiration.md"); o = a.parse_args()
    if not 1 <= o.n <= 30: a.error("--n от 1 до 30")
    if o.forms:
        F = re.findall(r"^(\d+)\. \*\*(.+?)\*\*\. .*Платит:", (R / "inspiration.md").read_text(encoding="utf-8"), re.M)
        seed = o.seed if o.seed is not None else random.randrange(10**6); r = random.Random(seed)
        P = [(x, y) for i, x in enumerate(F) for y in F[i + 1:]]
        print(f"seed {seed}. Ведёт первая операция, вторая ей служит или спорит.\n")
        for i, ((x, y), s) in enumerate(zip(r.sample(P, o.n), r.sample(OUT, o.n)), 1):
            if r.random() < .5: x, y = y, x
            print(f"{i}. {x[1]} [{x[0]}]  ×  {y[1].lower()} [{y[0]}]  ×  {s}")
        return
    C = re.findall(r"^(\d+)\. \*\*(.+?)\*\*", (R / "concepts.md").read_text(encoding="utf-8"), re.M)
    B = re.findall(r"^(\d+)\. \*\*(.+?)\*\*.*?Урок: (.+)$", (R / "buildings.md").read_text(encoding="utf-8"), re.M)
    seed = o.seed if o.seed is not None else random.randrange(10**6); r = random.Random(seed)
    print(f"seed {seed}. Бери у каждого действие, а не внешний вид.\n")
    for i, (c, b, s) in enumerate(zip(r.sample(C, o.n), r.sample(B, o.n), r.sample(OUT, o.n)), 1):
        print(f"{i}. [{c[0]}] {c[1]}  ×  {b[1]} ({b[2].rstrip('.')})  ×  {s}")

if __name__ == "__main__": main()
