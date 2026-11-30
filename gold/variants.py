"""Alternative gold-rate card designs (samples for the page owner to choose from).

  python3 variants.py YYYY-MM-DD OUTDIR
Renders A_patrika.png, B_raat.png, C_crimson_en.png, D_board_en.png for that day's
recorded rate. gold.py keeps the current design until a style is chosen.
"""
import datetime, pathlib, sys

from playwright.sync_api import sync_playwright

import gold as G

NM = G.HERE.parent / "rashifal/node_modules/@fontsource"
RED, RED_D, BLUE, NAVY = "#C8102E", "#9E0B23", "#003893", "#0C1838"
URL = "facebook.com/chitokhabarnepal"


def ff():
    out = []
    for fam, pkg, weights, subs in (("Mukta", "mukta", (500, 700, 800), ("devanagari", "latin")),
                                     ("Inter", "inter", (500, 600, 700, 800), ("latin",)),
                                     ("Dot", "dotgothic16", (400,), ("latin",))):
        for w in weights:
            for s in subs:
                f = NM / pkg / "files" / f"{pkg}-{s}-{w}-normal.woff2"
                if f.exists():
                    out.append(f"@font-face{{font-family:{fam};font-weight:{w};src:url('{f.as_uri()}') format('woff2');}}")
    return "\n".join(out)


def en_num(n):
    s = str(int(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ",".join(parts + [tail])
    return s


def footer(follow="दिनहुँ सुनचाँदीको भाउका लागि फलो गर्नुहोस्", bg=RED, fg="#fff"):
    return (f'<div style="margin-top:auto;background:{bg};color:{fg};padding:20px 56px;display:flex;justify-content:space-between;align-items:center;font-family:Mukta">'
            f'<div><div style="font-size:30px;font-weight:800;line-height:1.15">छिटो खबर</div>'
            f'<div style="font-size:19px;font-weight:500;opacity:.9;line-height:1.2">{URL}</div></div>'
            f'<div style="font-size:24px;font-weight:500">{follow}</div></div>')


def data(day):
    i, st = G.info(day), G.stats(day)
    t = st["today"]; g10, s10 = G.per10(t["gold"], t["silver"])
    d = datetime.date.fromisoformat(day)
    b = G.bs(d)
    BS_EN = ["Baisakh", "Jestha", "Asar", "Shrawan", "Bhadra", "Asoj", "Kartik", "Mangsir", "Poush", "Magh", "Falgun", "Chaitra"]
    return dict(i=i, st=st, gold=t["gold"], silver=t["silver"], g10=g10, s10=s10, dg=st["dg"], ds=st["ds"],
                date_en=d.strftime("%A, %d %b %Y").replace(" 0", " "), bs_en=f"{BS_EN[b.month-1]} {b.day}, {b.year}")


def ne_change(d, unit="रु"):
    if d is None: return ""
    return f"{'▲' if d > 0 else '▼'} {unit} {G.ne(abs(d))} {'बढ्यो' if d > 0 else 'घट्यो'}" if d else "हिजोकै भाउ"


def en_change(d):
    if d is None: return ""
    return f"{'▲' if d > 0 else '▼'} Rs {en_num(abs(d))} {'up' if d > 0 else 'down'} from yesterday" if d else "Same as yesterday"


# ---------- A: Patrika — newspaper front page, Nepali ----------
def A(x):
    head = ("सुनको भाउ तोलामा रु " + G.ne(abs(x["dg"])) + (" ले बढ्यो" if x["dg"] > 0 else " ले घट्यो")) if x["dg"] else "सुनको भाउ आज स्थिर"
    rows = []
    tr = x["st"]["trend"]
    for k, (dd, v) in enumerate(reversed(tr)):
        prev = dict(tr).get(sorted(d for d, _ in tr if d < dd)[-1]) if any(d < dd for d, _ in tr) else None
        ch = "" if prev is None else (f'<span style="color:{"#147A3D" if v > prev else RED}">{"▲" if v > prev else "▼"} {G.ne(abs(v - prev))}</span>' if v != prev else "—")
        bd = G.bs(datetime.date.fromisoformat(dd))
        wd = G.WEEKDAYS[datetime.date.fromisoformat(dd).weekday()]
        rows.append(f'<div style="display:grid;grid-template-columns:1.3fr 1fr .8fr;padding:12px 0;border-top:1px solid #D9D4CB;font-size:26px;{"font-weight:800" if k == 0 else "font-weight:500"}">'
                    f'<span>{G.MONTHS[bd.month-1]} {str(bd.day).translate(G.DIGITS)}, {wd}</span><span>रु {G.ne(v)}</span><span style="text-align:right">{ch}</span></div>')
    return f"""<div class="root" style="background:#FFFFFF;font-family:Mukta;color:#111">
<div style="padding:40px 56px 0">
<div style="display:flex;justify-content:space-between;align-items:flex-end">
<div style="font-size:64px;font-weight:800;color:{RED};line-height:1">छिटो खबर</div>
<div style="text-align:right;font-size:24px;font-weight:700;line-height:1.3">{x['i']['weekday']}<br><span style="font-weight:500;color:#555">{x['i']['date']}</span></div></div>
<div style="height:8px;background:#111;margin-top:18px"></div><div style="height:2px;background:#111;margin-top:4px"></div>
<div style="margin-top:30px;display:inline-block;background:{RED};color:#fff;font-size:24px;font-weight:700;padding:4px 14px">सुनचाँदी बजार</div>
<div style="font-size:78px;font-weight:800;line-height:1.1;margin-top:14px;letter-spacing:-1px">{head}</div>
<div style="display:grid;grid-template-columns:1.5fr 1fr;gap:0;margin-top:28px;border-top:2px solid #111;border-bottom:2px solid #111">
<div style="padding:22px 28px 22px 0;border-right:1px solid #111">
<div style="font-size:26px;font-weight:700">छापावाल सुन · प्रतितोला</div>
<div style="font-size:112px;font-weight:800;line-height:1.05;color:{RED}">रु {G.ne(x['gold'])}</div>
<div style="font-size:24px;font-weight:500;color:#444">प्रति १० ग्राम रु {G.ne(x['g10'])}</div></div>
<div style="padding:22px 0 22px 28px">
<div style="font-size:26px;font-weight:700">चाँदी · प्रतितोला</div>
<div style="font-size:72px;font-weight:800;line-height:1.15">रु {G.ne(x['silver'])}</div>
<div style="font-size:24px;font-weight:500;color:#444">{ne_change(x['ds'])}</div>
<div style="font-size:22px;font-weight:500;color:#444">प्रति १० ग्राम रु {G.ne(x['s10'])}</div></div></div>
<div style="font-size:26px;font-weight:800;margin-top:26px;margin-bottom:6px">पछिल्ला कारोबार दिनको सुनको भाउ</div>
{''.join(rows[:7])}
</div>
{footer()}
</div>"""


# ---------- B: Raat — deep navy + gold, Nepali, line chart ----------
def B(x):
    tr = x["st"]["trend"]; vals = [v for _, v in tr]
    lo, hi = min(vals), max(vals); W, H, P = 968, 250, 30
    pts = [(P + k * (W - 2 * P) / (len(vals) - 1), H - P - (0 if hi == lo else (v - lo) / (hi - lo)) * (H - 2 * P)) for k, v in enumerate(vals)]
    poly = " ".join(f"{a:.0f},{b:.0f}" for a, b in pts)
    dots = "".join(f'<circle cx="{a:.0f}" cy="{b:.0f}" r="{9 if k == len(pts)-1 else 6}" fill="{"#F2C14E" if k == len(pts)-1 else NAVY}" stroke="#F2C14E" stroke-width="3"/>' for k, (a, b) in enumerate(pts))
    labels = "".join(f'<div style="flex:1;text-align:center">{str(G.bs(datetime.date.fromisoformat(d)).day).translate(G.DIGITS)} गते</div>' for d, _ in tr)
    up = x["dg"] and x["dg"] > 0
    return f"""<div class="root" style="background:{NAVY};font-family:Mukta;color:#F4F1EA">
<div style="height:12px;background:{RED}"></div>
<div style="padding:46px 56px 0">
<div style="display:flex;justify-content:space-between;align-items:center">
<div style="font-size:28px;font-weight:800;color:#fff">छिटो खबर</div>
<div style="font-size:24px;font-weight:500;color:#B9C2D9">{x['i']['weekday']}, {x['i']['date']}</div></div>
<div style="font-size:40px;font-weight:700;margin-top:56px;color:#B9C2D9">आज छापावाल सुन प्रतितोला</div>
<div style="font-size:150px;font-weight:800;line-height:1;color:#F2C14E;letter-spacing:-2px;margin-top:8px">रु {G.ne(x['gold'])}</div>
<div style="display:flex;gap:16px;align-items:center;margin-top:20px">
<div style="background:{"#1E6B3F" if up else RED};color:#fff;font-size:28px;font-weight:700;padding:6px 18px;border-radius:999px">{ne_change(x['dg'])}</div>
<div style="font-size:26px;color:#B9C2D9">प्रति १० ग्राम रु {G.ne(x['g10'])}</div></div>
<div style="height:1px;background:#2B3A66;margin:44px 0 34px"></div>
<div style="display:flex;justify-content:space-between;align-items:baseline">
<div style="font-size:34px;font-weight:700">चाँदी <span style="font-size:24px;color:#B9C2D9;font-weight:500">प्रतितोला</span></div>
<div style="font-size:64px;font-weight:800;color:#D9DEE8">रु {G.ne(x['silver'])}</div></div>
<div style="display:flex;justify-content:space-between;font-size:24px;color:#B9C2D9"><span>प्रति १० ग्राम रु {G.ne(x['s10'])}</span><span>{ne_change(x['ds'])}</span></div>
<div style="font-size:26px;font-weight:700;margin-top:44px;color:#B9C2D9">पछिल्ला कारोबार दिन</div>
<svg width="{W}" height="{H}" style="display:block;margin-top:6px" aria-hidden="true"><polyline points="{poly}" fill="none" stroke="#F2C14E" stroke-width="5" stroke-linejoin="round"/>{dots}</svg>
<div style="display:flex;font-size:20px;color:#8E9AB8;padding:0 {P - 30}px">{labels}</div>
</div>
{footer()}
</div>"""


def week_c(x):
    out = []
    tr = x["st"]["trend"]
    for k, (d, v) in enumerate(tr):
        dd = datetime.date.fromisoformat(d)
        last = k == len(tr) - 1
        out.append(f'<div style="flex:1;padding:18px 6px;text-align:center;border-radius:6px;background:{"#fff" if last else RED_D};color:{RED if last else "#fff"}">'
                   f'<div style="font-size:18px;font-weight:700;opacity:.85">{dd.strftime("%a").upper()} {dd.day}</div>'
                   f'<div style="font-size:22px;font-weight:800;margin-top:2px">{v/1000:,.1f}k</div></div>')
    return "".join(out)


# ---------- C: Crimson — big number, English ----------
def C(x):
    return f"""<div class="root" style="background:{RED};font-family:Inter;color:#fff">
<div style="padding:52px 64px 0">
<div style="display:flex;justify-content:space-between;align-items:center">
<div style="font-family:Mukta;font-size:34px;font-weight:800">छिटो खबर</div>
<div style="font-size:22px;font-weight:600;letter-spacing:2px;opacity:.9">GOLD &amp; SILVER TODAY</div></div>
<div style="height:3px;background:#fff;opacity:.35;margin-top:22px"></div>
<div style="font-size:26px;font-weight:600;margin-top:96px;opacity:.9">{x['date_en']} · {x['bs_en']}</div>
<div style="font-size:30px;font-weight:700;margin-top:34px;letter-spacing:1px">FINE GOLD · PER TOLA</div>
<div style="font-size:168px;font-weight:800;line-height:1;letter-spacing:-6px;margin-top:6px;font-feature-settings:'tnum' 1">Rs {en_num(x['gold'])}</div>
<div style="display:inline-block;background:{RED_D};font-size:30px;font-weight:700;padding:10px 20px;margin-top:26px;border-radius:6px">{en_change(x['dg'])}</div>
<div style="display:grid;grid-template-columns:1fr 1fr;margin-top:70px;border-top:3px solid rgba(255,255,255,.35)">
<div style="padding:30px 30px 0 0;border-right:3px solid rgba(255,255,255,.35)">
<div style="font-size:24px;font-weight:700;letter-spacing:1px;opacity:.9">SILVER · PER TOLA</div>
<div style="font-size:76px;font-weight:800;letter-spacing:-2px">Rs {en_num(x['silver'])}</div>
<div style="font-size:24px;font-weight:600;opacity:.9">{en_change(x['ds']).replace(' from yesterday', '')}</div></div>
<div style="padding:30px 0 0 34px">
<div style="font-size:24px;font-weight:700;letter-spacing:1px;opacity:.9">PER 10 GRAMS</div>
<div style="font-size:38px;font-weight:800;margin-top:12px">Gold Rs {en_num(x['g10'])}</div>
<div style="font-size:38px;font-weight:800;margin-top:6px">Silver Rs {en_num(x['s10'])}</div></div></div>
<div style="font-size:24px;font-weight:700;letter-spacing:1px;opacity:.9;margin-top:84px">GOLD · LAST TRADING DAYS</div>
<div style="display:flex;gap:10px;margin-top:14px">{week_c(x)}</div>
</div>
{footer(bg="#FFFFFF", fg=RED)}
</div>"""


# ---------- D: Pasal board — jewellery-shop LED rate board, English ----------
def D(x):
    def row(label, sub, val, ch=""):
        return (f'<div style="display:flex;justify-content:space-between;align-items:center;padding:34px 30px;border-bottom:2px dashed #2A2A2A">'
                f'<div><div style="font-family:Inter;font-size:30px;font-weight:700;color:#EDEDED;letter-spacing:1px">{label}</div>'
                f'<div style="font-family:Inter;font-size:20px;font-weight:600;color:#8A8A8A;letter-spacing:1px">{sub}</div></div>'
                f'<div style="text-align:right"><div style="font-family:Dot;font-size:92px;color:#FF3B2F;text-shadow:0 0 14px rgba(255,59,47,.55);line-height:1">{val.replace(",", '<span style="font-family:Inter;font-weight:800;font-size:60px;margin:0 2px">,</span>')}</div>'
                f'<div style="font-family:Inter;font-size:20px;font-weight:600;color:#9A9A9A;margin-top:6px">{ch}</div></div></div>')
    return f"""<div class="root" style="background:{RED};font-family:Inter;color:#fff;padding:36px 36px 0">
<div style="background:#0D0D0D;border-radius:14px;padding:40px 0 14px;box-shadow:inset 0 0 0 6px #1B1B1B">
<div style="display:flex;justify-content:space-between;align-items:baseline;padding:0 30px">
<div style="font-size:46px;font-weight:800;letter-spacing:2px">TODAY'S RATE</div>
<div style="font-family:Mukta;font-size:36px;font-weight:700;color:#F2C14E">आजको भाउ</div></div>
<div style="font-size:22px;font-weight:600;color:#9A9A9A;padding:6px 30px 14px;letter-spacing:1px">{x['date_en'].upper()} · {x['bs_en'].upper()}</div>
<div style="height:3px;background:#FF3B2F;opacity:.6;margin:0 30px"></div>
{row("FINE GOLD", "24K · PER TOLA", en_num(x['gold']), en_change(x['dg']))}
{row("FINE GOLD", "PER 10 GRAMS", en_num(x['g10']))}
{row("SILVER", "PER TOLA", en_num(x['silver']), en_change(x['ds']))}
{row("SILVER", "PER 10 GRAMS", en_num(x['s10']))}
<div style="font-size:20px;font-weight:600;color:#8A8A8A;padding:18px 30px 14px;letter-spacing:1px">RATES IN NEPALI RUPEES · FENEGOSIDA</div>
</div>
<div style="margin:auto -36px 0">{footer(bg=RED)}</div>
</div>"""


def render(day, outdir):
    x = data(day)
    out = pathlib.Path(outdir); out.mkdir(parents=True, exist_ok=True)
    base = "<!doctype html><html><head><meta charset='utf-8'><style>" + ff() + \
           "body{margin:0}*{box-sizing:border-box}.root{width:1080px;height:1350px;display:flex;flex-direction:column;overflow:hidden}</style></head><body>"
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for name, fn in (("A_patrika", A), ("B_raat", B), ("C_crimson_en", C), ("D_board_en", D)):
            f = out / f"_{name}.html"; f.write_text(base + fn(x) + "</body></html>", encoding="utf-8")
            pg.goto(f.as_uri()); pg.evaluate("document.fonts.ready")
            sh = pg.evaluate("Math.max(...[...document.querySelector('.root').children].map(e=>e.getBoundingClientRect().bottom))")
            pg.screenshot(path=str(out / f"{name}.png"), clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
            f.unlink()
            print(name, "content bottom", round(sh))
        b.close()


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2])
