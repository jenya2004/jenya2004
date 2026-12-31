#!/usr/bin/env python3
"""Планшеты: одно содержание, шесть одежд. Правила: references/boards.md

  python3 boards.py content.json --style A --out листы/     HTML; если есть node и playwright, ещё PDF и PNG
  python3 boards.py content.json --style all --out листы/    все шесть, чтобы сравнить

Содержание (образец examples/boards.json): {"project", "size": [594, 841], "sheets": [{
  "word": "Земля", "claim": "до восьми слов", "lead": "1–2 фразы", "color": "#c8902c", "deep": "#3a2a12",
  "texture": "картинка фона, можно без неё", "layout": "tall" если здание высокое,
  "hero": {"src", "kind": "photo|drawing", "cap", "pos": "50% 30%"}, "numbers": [["432 м", "до острия"]],
  "figs": [{"src", "kind", "cap", "w": 1..12 колонок}], "table": [["Этажей", "100"]], "notes": [["Риск", "ответ"]] }]}
Чертёж (drawing) никогда не обрезается. Фото обрезается по "pos". Пути к картинкам считаются от файла содержания.
"""
import argparse, base64, html, json, mimetypes, re, shutil, subprocess, sys
from pathlib import Path

STYLES = {"A": "Четыре книги", "B": "Белая галерея", "C": "Вечер", "D": "Макет на столе", "E": "Горизонт", "F": "Газета"}
MIN_PT, WORDS, CLAIM = 14, 150, 8
FONTS = "https://fonts.googleapis.com/css2?family=Golos+Text:wght@400;500;700;900&family=Sofia+Sans+Extra+Condensed:wght@700;900&family=Literata:opsz,wght@7..72,400;7..72,600&family=Geologica:wght@200;400;600&family=Playfair+Display:wght@800;900&family=PT+Serif:ital,wght@0,400;0,700;1,400&display=swap"

BASE = """
@page{size:VAR_Wmm VAR_Hmm;margin:0}*{box-sizing:border-box;margin:0;min-width:0;min-height:0}
body{background:#8d8f90;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.sheet{position:relative;width:VAR_Wmm;height:VAR_Hmm;overflow:hidden;break-after:page;display:grid;gap:7mm;padding:22mm;
 grid-template-rows:auto minmax(0,var(--h)) minmax(0,1fr);font:400 7mm/1.4 'Golos Text',sans-serif;color:var(--ink);background:var(--bg)}
h1{font-weight:900;font-size:25mm;line-height:1.02;letter-spacing:-.02em;text-wrap:balance}
h1 .q{display:inline-block}
.lead{max-width:56ch;font-size:8.6mm;line-height:1.35;margin-top:4mm}
figure{display:flex;flex-direction:column;gap:2mm}figure .im{flex:1;position:relative}
figure img{position:absolute;inset:0;width:100%;height:100%;display:block}
.photo img{object-fit:cover}.drawing img{object-fit:contain}
.pad .im{background:#fff}.pad img{inset:3mm;width:calc(100% - 6mm);height:calc(100% - 6mm)}
figcaption{font-size:6mm;line-height:1.25}
.low{display:grid;grid-template-columns:repeat(12,1fr);gap:7mm;grid-auto-rows:minmax(0,1fr)}
.text{display:flex;flex-direction:column;gap:5mm;font-size:8mm;line-height:1.35}
.nums b,h1{font-variant-numeric:lining-nums}.nums b{display:block;font-weight:900;font-size:21mm;line-height:.95;white-space:nowrap}.nums span{font-size:7mm;margin-top:1.5mm;line-height:1.25;display:block}
table{border-collapse:collapse;width:100%}td{border-top:.35mm solid currentColor;padding:1.5mm 0;vertical-align:top}td+td{text-align:right;font-weight:700;padding-left:3mm}
.notes p b{color:var(--hot)}.dg{font:inherit;font-family:'Golos Text'}
.tall{grid-template-rows:minmax(0,1fr);grid-template-columns:minmax(0,1fr) minmax(0,1.08fr)}.tall .side{display:grid;grid-template-rows:auto minmax(0,1fr);gap:9mm}.tall .low{grid-template-columns:repeat(6,1fr);grid-template-rows:minmax(0,1fr);grid-auto-rows:auto}.tall .hero{margin:-22mm -22mm -22mm 0;height:auto}.tall .hero figcaption{position:absolute;right:22mm;bottom:12mm;background:var(--d);color:#fff;padding:1.5mm 3mm;margin:0;z-index:2}.tall .hero{position:relative}
.tall .nums{display:flex;flex-direction:column;gap:8mm;margin-top:10mm}.tall .nums b{font-size:26mm}
"""
CSS = {
"A": """.sheet{--ink:#fff;--bg:var(--c);--hot:inherit;padding:22mm 22mm 22mm 78mm;--h:52%}
.sheet::before{content:'';position:absolute;inset:0;background:var(--tex) center/cover;opacity:.32;mix-blend-mode:multiply}
.sheet>*{position:relative}.spine{position:absolute;left:0;top:0;bottom:0;width:58mm;background:var(--d);color:#fff;font-family:'Sofia Sans Extra Condensed';font-weight:900}
.spine .no{position:absolute;top:20mm;left:0;right:0;text-align:center;font-size:38mm;line-height:1}
.spine .word{position:absolute;bottom:20mm;left:50%;font-size:46mm;line-height:.8;transform-origin:0 0;transform:rotate(-90deg) translate(0,-50%);text-transform:uppercase;white-space:nowrap}
.spine .pr{position:absolute;top:76mm;left:50%;font:700 6mm/1 'Golos Text';transform-origin:0 0;transform:rotate(-90deg) translate(-100%,-50%);white-space:nowrap}
.sheet.dark-ink{--ink:var(--d)}.hero{margin-right:-22mm}.hero figcaption{margin-right:22mm}.nums{display:flex;gap:14mm;margin-top:6mm}""",
"B": """.sheet{--ink:#111;--bg:#fff;--hot:#d5402b;--h:54%;padding:24mm}
header{display:grid;grid-template-columns:auto 1fr;column-gap:14mm;align-items:start}.no{font-weight:900;font-size:104mm;line-height:.74;letter-spacing:-.06em;grid-row:1/3}.pr{display:none}
.word{color:var(--hot);font-weight:700;font-size:7mm}h1{font-size:21mm}header .lead{margin-top:4mm}
.mid{display:grid;grid-template-columns:104mm 1fr;gap:7mm}.nums{background:var(--hot);color:#fff;padding:9mm 8mm;display:flex;flex-direction:column;justify-content:space-between}.nums b{font-size:17mm}.tall .nums{padding:10mm}.tall .nums b{font-size:24mm}.tall .hero{margin:-24mm -24mm -24mm 0}.tall header{column-gap:9mm}""",
"C": """.sheet{--ink:#dfe5ea;--bg:#0d151d;--hot:#f2bd6a;--h:54%;padding:0 22mm 22mm;grid-template-rows:minmax(0,var(--h)) auto minmax(0,1fr)}
h1,.nums b{font-family:Literata,serif;font-weight:600;color:var(--hot)}h1{font-size:27mm;letter-spacing:-.01em}
.mid{order:-1;margin:0 -22mm;position:relative}.hero{height:100%}.hero.photo .im{-webkit-mask:linear-gradient(#000 72%,transparent);mask:linear-gradient(#000 72%,transparent)}.hero.drawing{padding:22mm 22mm 0}.hero figcaption{position:absolute;right:22mm;bottom:3mm}
.nums{display:flex;gap:18mm;margin-top:6mm}.nums b{font-size:17mm}.no,.word,.pr{display:none}.drawing img{filter:invert(1) hue-rotate(180deg) brightness(1.15);mix-blend-mode:screen}.tall{padding:22mm;grid-template-rows:minmax(0,1fr)}.tall .hero.photo .im{-webkit-mask:linear-gradient(90deg,transparent,#000 30%);mask:linear-gradient(90deg,transparent,#000 30%)}.tall .hero figcaption{background:none}.pad .im{background:none}""",
"D": """.sheet{--ink:#1c2226;--bg:color-mix(in oklab,var(--c) 34%,#fff);--hot:color-mix(in oklab,var(--c) 18%,#a83208);--h:54%;font-family:Geologica,sans-serif;font-weight:400}
header{display:grid;grid-template-columns:1.25fr 1fr;gap:3mm 12mm}.word{font-weight:200;font-size:48mm;line-height:.95;letter-spacing:-.04em;grid-column:1/-1}h1{font-size:12.5mm;font-weight:600;line-height:1.14;letter-spacing:0}header .lead{font-size:7.4mm;margin:0}.tall header{display:block}.tall .word{margin-bottom:6mm}.tall header .lead{margin-top:5mm}.tall .nums b{font-size:27mm}.no,.pr{display:none}
.mid{display:grid;grid-template-columns:1fr 98mm;gap:9mm}.nums{align-self:end;display:grid;gap:7mm}.nums b{font-weight:200;color:var(--hot);font-size:20mm}
.drawing img{mix-blend-mode:multiply}.pad .im{background:none}td,.text{font-weight:400}""",
"E": """.sheet{--ink:#fff;--bg:var(--d);--hot:color-mix(in oklab,var(--c) 60%,#fff);--h:55%;grid-template-rows:minmax(0,var(--h)) auto minmax(0,1fr);padding:0 20mm 20mm}
.mid{order:-1;margin:0 -20mm;position:relative;background:color-mix(in oklab,var(--c) 72%,#fff);overflow:hidden}.mid::before{content:'';position:absolute;right:9%;top:9%;height:88%;aspect-ratio:1;border-radius:50%;background:#ffe9a8;opacity:.75}
.word{position:absolute;z-index:2;left:18mm;top:15mm;font:900 112mm/.82 'Sofia Sans Extra Condensed';text-transform:uppercase;color:var(--d);letter-spacing:-.01em}
.hero{position:absolute;right:20mm;top:12mm;bottom:0;width:58%;gap:0}.hero img{object-position:50% 100%}.hero.drawing img{mix-blend-mode:multiply}.hero figcaption{position:absolute;right:0;top:0;z-index:3;background:var(--d);color:#fff;padding:1mm 3mm}
h1{font:900 23mm/.95 'Sofia Sans Extra Condensed';letter-spacing:0}header{display:grid;grid-template-columns:1.1fr 1fr;gap:12mm;align-items:end}.no,.pr{display:none}
.nums{position:absolute;left:20mm;bottom:12mm;display:flex;gap:16mm;color:var(--d)}.nums b{font:900 30mm/.85 'Sofia Sans Extra Condensed'}.pad .im{background:#fff}""",
"F": """.sheet{--ink:#151412;--bg:#f1efe9;--hot:#c22a1c;--h:50%;font-family:'PT Serif',serif;gap:6mm}
.pr{font:900 40mm/1 'Playfair Display';text-align:center;grid-column:1/-1;border-bottom:1.1mm solid;padding-bottom:4mm}.sheet:not(:first-child) .pr{font-size:17mm;text-align:left}
.strip{display:flex;justify-content:space-between;border-bottom:.35mm solid;padding:1.5mm 0;font-size:5.2mm;margin-bottom:5mm;font-weight:700}.no,.word{display:none}
h1{font:900 24mm/1.03 'Playfair Display';letter-spacing:-.01em}header .lead{margin-top:4mm}.photo img{filter:grayscale(1) contrast(1.12)}.drawing img{filter:grayscale(1);mix-blend-mode:multiply}.pad .im{background:none}
.mid{display:grid;grid-template-columns:1fr 92mm;gap:8mm}.nums{border-left:.35mm solid;padding-left:7mm;display:flex;flex-direction:column;gap:7mm}.nums b{font:900 19mm/1 'Playfair Display';color:var(--hot)}
.low{border-top:1.1mm solid;padding-top:5mm}figcaption{font-style:italic}"""}

e = html.escape
def nb(t): return re.sub(r"(?<!\S)(\S{1,2}) ", "\\1\u00a0", e(t))            # предлог не висит в конце строки
def uri(p, root):
    f = (root / p).resolve()
    if not f.is_file(): sys.exit(f"нет картинки: {f}")
    return f"data:{mimetypes.guess_type(f.name)[0] or 'image/png'};base64,{base64.b64encode(f.read_bytes()).decode()}"
def fig(f, root, cls="", style=""):
    k = f.get("kind", "photo"); pad = " pad" if k == "drawing" and not cls else ""
    pos = f' style="object-position:{e(f["pos"])}"' if f.get("pos") and k == "photo" else ""
    return f'<figure class="{cls} {k}{pad}" style="{style}"><div class="im"><img src="{uri(f["src"], root)}" alt="{e(f.get("cap", ""))}"{pos}></div>' + (f'<figcaption>{nb(f["cap"])}</figcaption>' if f.get("cap") else "") + "</figure>"
def lum(h): c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; c = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]; return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]

def sheet(s, i, n, st, J, root):
    nums = '<div class="nums">' + "".join(f"<div><b>{e(a).replace('°', '<i class=dg>°</i>')}</b><span>{nb(b)}</span></div>" for a, b in s.get("numbers", [])) + "</div>" if s.get("numbers") else ""
    text = '<div class="text notes" style="grid-column:span %d">' % s.get("text_w", 4)
    if s.get("table"): text += "<table>" + "".join(f"<tr><td>{nb(a)}</td><td>{e(b)}</td></tr>" for a, b in s["table"]) + "</table>"
    text += "".join(f"<p><b>{nb(a)}.</b> {nb(b)}</p>" for a, b in s.get("notes", [])) + "</div>"
    low = "".join(fig(f, root, "", f"grid-column:span {f.get('w', 4)}") for f in s.get("figs", [])) + (text if s.get("table") or s.get("notes") else "")
    strip = f'<div class="strip"><span>№ {i}. {e(s["word"])}</span><span>{e(J.get("place", ""))}</span><span>{i} из {n}</span></div>' if st == "F" else ""
    head = f'<h1>{nb(s["claim"])}</h1><p class="lead">{nb(s.get("lead", ""))}</p>'
    hero = fig(s["hero"], root, "hero"); word = f'<div class="word">{e(s["word"])}</div>'; pr = f'<div class="pr">{e(J["project"])}</div>'; no = f'<div class="no">{i}</div>'
    c, d = s.get("color", "#b58c50"), s.get("deep", "#2a2118"); ink = " dark-ink" if st == "A" and 1.05 / (lum(c) + .05) < 3 else ""
    body = {"A": f'<div class="spine">{no}{word}{pr}</div><header>{head}{nums}</header>{hero}',
            "B": f'<header>{no}<div>{word}{head}</div></header><div class="mid">{nums or "<i></i>"}{hero}</div>',
            "C": f'<div class="mid">{hero}</div><header>{head}{nums}</header>',
            "D": f'<header>{word}{head}</header><div class="mid">{hero}{nums}</div>',
            "E": f'<div class="mid">{word}{hero}{nums}</div><header>{head}</header>',
            "F": f'<header>{pr}{strip}{head}</header><div class="mid">{hero}{nums}</div>'}[st]
    if s.get("layout") == "tall" and st != "E":                                      # высокое здание: герой во всю высоту листа справа
        sp = body[:body.index("</div><header>") + 6] if st == "A" else ""
        w0 = {"A": "", "B": "", "C": "", "D": word, "F": pr + strip}[st]; hd = f"<header>{no}<div>{word}{head}</div></header>" if st == "B" else f"<header>{w0}{head}</header>"
        body = f'{sp}<div class="side"><div>{hd}{nums}</div><div class="low">{low}</div></div>{hero}'; ink += " tall"; low = None
    tex = f"--tex:url({uri(s['texture'], root)});" if s.get("texture") and st == "A" else "--tex:none;"
    return f'<section class="sheet{ink}" style="--c:{c};--d:{d};{tex}">{body}{"" if low is None else f'<div class="low">{low}</div>'}</section>'

def content(J):
    """Проверка содержания до вёрстки"""
    bad = []
    for i, s in enumerate(J["sheets"], 1):
        if len(s["claim"].split()) > CLAIM: bad.append(f"лист {i}: заголовок длиннее {CLAIM} слов")
        if len(s["claim"].split()) < 3: bad.append(f"лист {i}: «{s['claim']}» это тема, нужно утверждение")
        if len(s.get("numbers", [])) > 3: bad.append(f"лист {i}: больше трёх чисел")
        if len(s.get("figs", [])) > 6: bad.append(f"лист {i}: больше шести малых рисунков")
        w = sum(len(str(x).split()) for x in [s.get("lead", "")] + [t for q in s.get("notes", []) for t in q] + [f.get("cap", "") for f in s.get("figs", [])])
        if w > WORDS: bad.append(f"лист {i}: {w} слов, предел {WORDS}")
    return bad

PROBE = r"""
const {chromium}=require('playwright'),[f,out,W,H,min]=process.argv.slice(1),mm=96/25.4;
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:Math.ceil(W*mm),height:Math.ceil(H*mm)},deviceScaleFactor:.75});await p.goto('file://'+f,{waitUntil:'load'});await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
const R=await p.evaluate(([mm,min])=>{const o=[];document.querySelectorAll('.sheet').forEach((s,i)=>{const n='лист '+(i+1)+': ',S=s.getBoundingClientRect(),A=S.width*S.height;
 const h=s.querySelector('.hero .im').getBoundingClientRect(),q=h.width*h.height/A;o.push(['info',n+'герой '+Math.round(q*100)+' % листа']);if(q<.25)o.push(['bad',n+'герой меньше четверти листа']);
 for(const im of s.querySelectorAll('img'))if(!im.naturalWidth)o.push(['bad',n+'картинка не загрузилась']);
 for(const f of s.querySelectorAll('.low figure .im')){const r=f.getBoundingClientRect();if(r.height<28*mm)o.push(['bad',n+'малый рисунок ниже 28 мм'])}
 const w=document.createTreeWalker(s,4);let t,m=99;while(t=w.nextNode()){if(!t.data.trim())continue;const e=t.parentElement,c=getComputedStyle(e);if(c.display=='none'||!e.offsetParent&&c.position!='absolute')continue;const r=document.createRange();r.selectNodeContents(t);const b=r.getBoundingClientRect();if(!b.width)continue;m=Math.min(m,parseFloat(c.fontSize)*.75);
  if(b.left<S.left-1||b.right>S.right+1||b.top<S.top-parseFloat(c.fontSize)*.2||b.bottom>S.bottom-4*mm)o.push(['bad',n+'текст выходит за край: '+t.data.slice(0,30)]);
  const box=e.closest('.text,.nums,header');if(box&&!e.closest('.no')){const B=box.getBoundingClientRect();if(b.bottom>B.bottom+parseFloat(c.fontSize)*.3||b.right>B.right+3)o.push(['bad',n+'текст не влез в блок: '+t.data.slice(0,30)])}}
 o.push(['info',n+'самый мелкий текст '+m.toFixed(1)+' пт']);if(m<min)o.push(['bad',n+'текст мельче '+min+' пт'])});return o},[mm,+min]);
await p.pdf({path:out+'.pdf',width:W+'mm',height:H+'mm',printBackground:true,preferCSSPageSize:true});const L=await p.$$('.sheet');for(let i=0;i<L.length;i++)await L[i].screenshot({path:out+'-'+(i+1)+'.png'});
console.log(JSON.stringify(R));await b.close()})().catch(e=>{console.error(e.message);process.exit(3)})"""

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("content"); a.add_argument("--style", default="B"); a.add_argument("--out", default="."); o = a.parse_args()
    src = Path(o.content).resolve(); J = json.loads(src.read_text(encoding="utf-8")); out = Path(o.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    S = list(STYLES) if o.style == "all" else [x for x in o.style.upper()]
    if any(x not in STYLES for x in S): a.error("стиль: " + ", ".join(f"{k} {v}" for k, v in STYLES.items()))
    fail = content(J); [print("СОДЕРЖАНИЕ", x) for x in fail]
    for st in S:
        w, h = J.get("size", [594, 841]); w, h = (max(w, h), min(w, h)) if st == "E" else (min(w, h), max(w, h)); n = len(J["sheets"]); k = min(w, h) / 594
        css = (BASE.replace("VAR_W", str(w)).replace("VAR_H", str(h)) + CSS[st]); css = css if abs(k - 1) < .01 else re.sub(r"(?<![\w#])(-?\d*\.?\d+)mm", lambda m: f"{float(m[1]) * k:.3f}mm" if m[1] not in (str(w), str(h)) else m[0], css)
        f = out / f"{src.stem}-{st}.html"; f.write_text(f'<!DOCTYPE html><html lang="ru"><meta charset="utf-8"><title>{e(J["project"])}</title><link rel="stylesheet" href="{FONTS}"><style>{css}</style><body>' + "".join(sheet(s, i, n, st, J, src.parent) for i, s in enumerate(J["sheets"], 1)) + "</body></html>", encoding="utf-8")
        print(f"\n{st} «{STYLES[st]}»: {f}")
        r = subprocess.run(["node", "-e", PROBE, str(f), str(f.with_suffix("")), str(w), str(h), str(MIN_PT * k)], capture_output=True, text=True) if shutil.which("node") else None
        if not r or r.returncode: print("  PDF не сделан: нет node с playwright. Откройте HTML в браузере и напечатайте в PDF.", (r.stderr[:200] if r else "")); continue
        for t, m in json.loads(r.stdout): print("  " + ("ИСПРАВИТЬ " if t == "bad" else "") + m); fail += [m] if t == "bad" else []
    print("\nИтог:", "замечаний нет" if not fail else f"замечаний {len(fail)}"); return bool(fail)

if __name__ == "__main__": sys.exit(main())
