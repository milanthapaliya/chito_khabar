"""छिटो खबर — daily foreign exchange rate card (Nepal Rastra Bank rates).

  python3 forex.py info [YYYY-MM-DD]
      Nepal-time date info and file paths (defaults to today in Nepal).

  python3 forex.py check DAY
      Validates data/DAY.json (all needed currencies present, buy < sell, sane spreads,
      INR at 160/160.15, Gulf and HKD pegs against USD, moves vs the previous day < 5%).
      Prints problems and exits non-zero if any. A failed check usually means a number
      was copied wrongly: fetch the NRB data again.

  python3 forex.py build DAY
      Runs check, then renders images/DAY.png (1080x1350), images/DAY.jpg (Instagram)
      and captions/DAY.txt.

data/DAY.json, copied exactly from the NRB API
(https://www.nrb.org.np/api/forex/v1/rates?from=<yesterday>&to=<today>&per_page=10&page=1):
  {"date": "2026-12-01", "published_on": "2026-12-01 00:00:47",
   "rates": [{"iso3": "USD", "unit": 1, "buy": "147.39", "sell": "147.99"}, ...],
   "prev_date": "2026-11-30", "prev_rates": [...same shape...]}
Fonts come from rashifal/node_modules (run npm install in rashifal/).
"""
import datetime, html, json, pathlib, subprocess, sys

import nepali_datetime as nd

HERE = pathlib.Path(__file__).resolve().parent
FONTS = HERE.parent / "rashifal/node_modules/@fontsource"
NPT = datetime.timezone(datetime.timedelta(hours=5, minutes=45))
RED, BLUE = "#C8102E", "#003893"
WEEKDAYS = ["सोमबार", "मंगलबार", "बुधबार", "बिहीबार", "शुक्रबार", "शनिबार", "आइतबार"]
MONTHS = ["बैशाख", "जेठ", "असार", "साउन", "भदौ", "असोज", "कात्तिक",
          "मंसिर", "पुस", "माघ", "फागुन", "चैत"]
DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")
NAMES = {
    "USD": "अमेरिकी डलर", "INR": "भारतीय रुपैयाँ", "EUR": "युरो", "GBP": "बेलायती पाउन्ड",
    "CHF": "स्विस फ्र्याङ्क", "AUD": "अस्ट्रेलियन डलर", "CAD": "क्यानेडियन डलर",
    "SGD": "सिंगापुर डलर", "JPY": "जापानी येन", "CNY": "चिनियाँ युआन", "SAR": "साउदी रियाल",
    "QAR": "कतारी रियाल", "THB": "थाई भाट", "AED": "युएई दिराम", "MYR": "मलेसियन रिङ्गिट",
    "KRW": "कोरियन वन", "SEK": "स्विडिस क्रोना", "DKK": "डेनिस क्रोन",
    "HKD": "हङकङ डलर", "KWD": "कुवेती दिनार", "BHD": "बहराइनी दिनार", "OMR": "ओमानी रियाल",
}
# shown on the card under the USD headline (migrant-worker and student destinations first)
CARD = ["INR", "EUR", "GBP", "AUD", "JPY", "KRW", "SAR", "QAR", "AED", "MYR"]
FLAGS = FONTS.parent / "flag-icons/flags/1x1"  # rashifal/node_modules/flag-icons (npm install in rashifal/)
FLAG_CC = {"USD": "us", "INR": "in", "EUR": "eu", "GBP": "gb", "AUD": "au", "JPY": "jp", "KRW": "kr",
           "SAR": "sa", "QAR": "qa", "AED": "ae", "MYR": "my", "KWD": "kw", "CAD": "ca", "CHF": "ch",
           "SGD": "sg", "CNY": "cn", "THB": "th", "SEK": "se", "DKK": "dk", "HKD": "hk", "BHD": "bh", "OMR": "om"}


def flag(k, size=38):
    f = FLAGS / f"{FLAG_CC.get(k, 'xx')}.svg"
    if not f.exists():
        sys.exit(f"flag missing for {k}: run npm install in rashifal/ (needs flag-icons)")
    return (f'<img src="{f.as_uri()}" style="width:{size}px;height:{size}px;border-radius:50%;'
            f'box-shadow:0 0 0 1px rgba(0,0,0,.12);object-fit:cover;display:block">')


# fixed pegs to USD: currency units per 1 USD
PEGS = {"SAR": 3.75, "AED": 3.6725, "QAR": 3.64, "OMR": 0.3845, "BHD": 0.376, "HKD": 7.8}


def ne(x):
    return str(x).translate(DIGITS)


def info(day=None):
    g = datetime.date.fromisoformat(day) if day else datetime.datetime.now(NPT).date()
    b = nd.date.from_datetime_date(g)
    d = g.isoformat()
    return {
        "gregorian": d,
        "yesterday": (g - datetime.timedelta(days=1)).isoformat(),
        "bs": f"{b.year}-{b.month:02d}-{b.day:02d}",
        "weekday": WEEKDAYS[g.weekday()],
        "date_ne": f"{MONTHS[b.month - 1]} {b.day}, {b.year}",
        "data_file": f"data/{d}.json",
        "image_file": f"images/{d}.png",
        "jpeg_file": f"images/{d}.jpg",
        "caption_file": f"captions/{d}.txt",
        "api_url": f"https://www.nrb.org.np/api/forex/v1/rates?from={(g - datetime.timedelta(days=1)).isoformat()}&to={d}&per_page=10&page=1",
    }


def table(rates):
    return {r["iso3"]: {"unit": int(r["unit"]), "buy": float(r["buy"]), "sell": float(r["sell"])} for r in rates}


def load(day):
    c = json.loads((HERE / info(day)["data_file"]).read_text(encoding="utf-8"))
    return c, table(c["rates"]), table(c.get("prev_rates", []))


def check(day):
    c, t, p = load(day)
    errs = []
    if c.get("date") != day:
        errs.append(f"date in file is {c.get('date')}, expected {day}")
    for k in ["USD"] + CARD:
        if k not in t:
            errs.append(f"missing {k}")
    for k, r in t.items():
        if not (0 < r["buy"] < r["sell"]):
            errs.append(f"{k}: buy {r['buy']} not below sell {r['sell']}")
        elif (r["sell"] - r["buy"]) / r["buy"] > 0.012:
            errs.append(f"{k}: spread too wide ({r['buy']} / {r['sell']})")
        if k in p and p[k]["unit"] == r["unit"] and abs(r["sell"] / p[k]["sell"] - 1) > 0.05:
            errs.append(f"{k}: moved more than 5% since {c.get('prev_date')} ({p[k]['sell']} -> {r['sell']})")
    if "INR" in t and (t["INR"]["unit"], t["INR"]["buy"], t["INR"]["sell"]) != (100, 160.0, 160.15):
        errs.append(f"INR should be 100 = 160.00 / 160.15, got {t['INR']}")
    if "USD" in t:
        for k, per in PEGS.items():
            if k in t:
                implied = t["USD"]["buy"] / per * t[k]["unit"]
                if abs(t[k]["buy"] / implied - 1) > 0.01:
                    errs.append(f"{k}: {t[k]['buy']} does not fit the USD peg (expected about {implied:.2f})")
    if not p:
        errs.append("no prev_rates: include yesterday's rates so the change can be shown")
    return errs


def money(x):
    return f"{x:,.2f}"  # English digits: easier to read at a glance


def en(x):
    return f"{x:,.2f}"


def dual(x):
    """English number with the same number in Nepali digits underneath."""
    return (f'<div style="line-height:1"><div>{en(x)}</div>'
            f'<div class="nep">{ne(en(x))}</div></div>')


def change_html(k, t, p, big=False):
    if k not in p or p[k]["unit"] != t[k]["unit"]:
        return ""
    d = round(t[k]["sell"] - p[k]["sell"], 2)
    if abs(d) < 0.005:
        return f'<span class="ch flat">–</span>' if not big else '<span class="pill flat">आज स्थिर</span>'
    up = d > 0
    cls = "up" if up else "down"
    if big:
        word = "बढ्यो" if up else "घट्यो"
        return f'<span class="pill {cls}">{"▲" if up else "▼"} हिजोभन्दा Rs {money(abs(d))} (रु {ne(money(abs(d)))}) ले {word}</span>'
    return (f'<span class="ch {cls}" style="line-height:1"><div>{"▲" if up else "▼"} {en(abs(d))}</div>'
            f'<div class="nep" style="font-size:17px">{ne(en(abs(d)))}</div></span>')


def font_faces():
    out = []
    for w in (400, 500, 700, 800):
        for sub in ("devanagari", "latin"):
            f = FONTS / f"mukta/files/mukta-{sub}-{w}-normal.woff2"
            if f.exists():
                out.append(f"@font-face{{font-family:Mukta;font-weight:{w};"
                           f"src:url('{f.as_uri()}') format('woff2');}}")
    for w in (500, 700, 800):
        f = FONTS / f"inter/files/inter-latin-{w}-normal.woff2"
        if f.exists():
            out.append(f"@font-face{{font-family:Inter;font-weight:{w};"
                       f"src:url('{f.as_uri()}') format('woff2');}}")
    return "\n".join(out)


def build_html(day):
    """Design "A — flags table" (approved 2026-12-14)."""
    c, t, p = load(day)
    i = info(day)
    esc = html.escape
    GRID = "grid-template-columns:52px 1fr 160px 160px 120px"

    def chg(k):
        if k not in p or p[k]["unit"] != t[k]["unit"]:
            return "flat", ""
        d = round(t[k]["sell"] - p[k]["sell"], 2)
        if abs(d) < 0.005:
            return "flat", "–"
        return ("up" if d > 0 else "down"), f'{"▲" if d > 0 else "▼"} {en(abs(d))}'

    def two(x, bold):
        return (f'<div class="num" style="font-weight:{800 if bold else 500}">{en(x)}'
                f'<div class="nep">{ne(en(x))}</div></div>')

    rows = []
    for k in CARD:
        r = t[k]
        cls, txt = chg(k)
        unit = (f'<span class="u">{r["unit"]}</span> ') if r["unit"] != 1 else ""
        rows.append(f'<div class="row" style="{GRID}"><div>{flag(k)}</div>'
                    f'<div class="nm">{unit}{esc(NAMES[k])} <span class="code">{k}</span></div>'
                    f'{two(r["buy"], False)}{two(r["sell"], True)}<div class="ch {cls}">{txt}</div></div>')
    usd = t["USD"]
    cls, _ = chg("USD")
    if cls == "flat":
        pill = '<span class="pill flat">हिजोकै दर कायम</span>'
    else:
        d = abs(round(usd["sell"] - p["USD"]["sell"], 2))
        word = "बढ्यो" if cls == "up" else "घट्यो"
        pill = (f'<span class="pill {cls}">{"▲" if cls == "up" else "▼"} हिजोभन्दा Rs {en(d)} '
                f'({ne(en(d))}) ले {word}</span>')
    return f"""<!doctype html><html lang="ne"><head><meta charset="utf-8"><style>
{font_faces()}
body{{margin:0}}
.root{{width:1080px;height:1350px;box-sizing:border-box;background:#F7F4EE;font-family:Mukta,sans-serif;color:#1C1C1C;display:flex;flex-direction:column}}
.inter,.num,.ch,.u,.code{{font-family:Inter,sans-serif;font-variant-numeric:tabular-nums}}
.row{{display:grid;align-items:center;padding:0 22px;height:66px;border-top:1px solid #ECE6DB}}
.nm{{font-size:27px;font-weight:700}} .u{{color:#8A847A;font-size:20px;font-weight:500}}
.code{{font-size:15px;color:#8A847A;letter-spacing:1px;font-weight:600}}
.num{{text-align:right;font-size:26px;line-height:1}}
.nep{{font-family:Mukta,sans-serif;font-size:18px;font-weight:500;color:#8A847A;margin-top:3px}}
.ch{{text-align:right;font-size:19px;font-weight:700}}
.up{{color:{RED}}} .down{{color:{BLUE}}} .flat{{color:#8A847A}}
.pill{{display:inline-block;font-size:24px;font-weight:700;padding:4px 18px;border-radius:999px;color:#fff}}
.pill.up{{background:{RED};color:#fff}} .pill.down{{background:{BLUE};color:#fff}} .pill.flat{{background:#8A847A;color:#fff}}
</style></head><body><div class="root">
<div style="height:12px;background:{RED}"></div><div style="height:4px;background:{BLUE}"></div>
<div style="padding:28px 56px 0"><div style="font-size:26px;font-weight:800;color:{RED};line-height:1.2">छिटो खबर</div>
<div style="font-size:74px;font-weight:800;line-height:1.05;letter-spacing:-1px">आजको विदेशी मुद्रा दर</div>
<div style="font-size:26px;font-weight:500;color:#555049;margin-top:4px">{esc(i['weekday'])}, {esc(i['date_ne'])} · नेपाल राष्ट्र बैंकद्वारा निर्धारित</div></div>
<div style="margin:18px 56px 0;background:{BLUE};color:#fff;border-radius:8px;padding:18px 30px;display:flex;justify-content:space-between;align-items:center">
 <div style="display:flex;gap:20px;align-items:center">{flag('USD', 72)}<div><div style="font-size:30px;font-weight:700">1 अमेरिकी डलर</div>
 <div style="font-size:26px;opacity:.85">खरिद <b class="inter">Rs {en(usd['buy'])}</b> (रु {ne(en(usd['buy']))})</div></div></div>
 <div style="text-align:right"><div style="font-size:22px;opacity:.85">बिक्री</div>
 <div class="inter" style="font-size:72px;font-weight:800;line-height:1;letter-spacing:-1px">Rs {en(usd['sell'])}</div>
 <div style="font-size:26px;font-weight:700;opacity:.8">रु {ne(en(usd['sell']))}</div></div></div>
<div style="margin:12px 56px 0;text-align:right">{pill}</div>
<div style="margin:12px 56px 0;background:#fff;border:1px solid #E4DED3;border-radius:8px;overflow:hidden">
<div class="row" style="{GRID};height:44px;border-top:none;background:#1C1C1C;color:#fff;font-size:20px;font-weight:700">
<div></div><div>मुद्रा</div><div style="text-align:right">खरिद</div><div style="text-align:right">बिक्री</div><div style="text-align:right">हिजोभन्दा</div></div>
{''.join(rows)}</div>
<div style="margin-top:auto;background:{RED};color:#fff;padding:20px 56px;display:flex;justify-content:space-between;align-items:center">
<div><div style="font-size:30px;font-weight:800;line-height:1.15">छिटो खबर</div><div style="font-size:19px;font-weight:500;opacity:.9;line-height:1.2;letter-spacing:.3px">facebook.com/chitokhabarnepal</div></div>
<div style="font-size:24px;font-weight:500">दिनहुँ विनिमय दरका लागि फलो गर्नुहोस्</div></div>
</div></body></html>"""


def caption(day):
    c, t, p = load(day)
    i = info(day)
    usd = t["USD"]
    lines = [f"💱 आजको विदेशी मुद्रा विनिमय दर | {i['weekday']}, {i['date_ne']}", "",
             f"💵 1 अमेरिकी डलर: खरिद Rs {money(usd['buy'])} | बिक्री Rs {money(usd['sell'])}"]
    if "USD" in p:
        d = round(usd["sell"] - p["USD"]["sell"], 2)
        lines.append("   (हिजोकै दर कायम)" if abs(d) < 0.005 else
                     f"   (हिजोभन्दा Rs {money(abs(d))} ले {'बढ्यो ▲' if d > 0 else 'घट्यो ▼'})")
    lines += ["", "नेपाल राष्ट्र बैंकले तोकेको आजको दर (खरिद / बिक्री, रुपैयाँमा):"]
    order = CARD + [k for k in NAMES if k not in CARD and k != "USD" and k in t]
    for k in order:
        r = t[k]
        lines.append(f"• {r['unit']} {NAMES[k]}: {money(r['buy'])} / {money(r['sell'])}")
    lines += ["", "ℹ️ बैंक तथा मनी एक्सचेन्जको दर केही फरक हुन सक्छ।", "",
              "👇 तपाईं कुन देशबाट पैसा पठाउनुहुन्छ? कमेन्टमा लेख्नुहोस्।",
              "📌 दिनहुँ विनिमय दरका लागि छिटो खबर लाई फलो गर्नुहोस्।", "",
              "#विदेशीमुद्रा #डलरकोभाउ #exchangerate #NRB #remittance #छिटोखबर #नेपाल"]
    return "\n".join(lines)


def build(day):
    errs = check(day)
    if errs:
        sys.exit("data problems:\n- " + "\n- ".join(errs))
    from playwright.sync_api import sync_playwright
    i = info(day)
    (HERE / "images").mkdir(exist_ok=True)
    (HERE / "captions").mkdir(exist_ok=True)
    page = HERE / "_page.html"
    page.write_text(build_html(day), encoding="utf-8")
    out = HERE / i["image_file"]
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        pg.goto(page.as_uri())
        pg.evaluate("document.fonts.ready")
        h = pg.evaluate("document.querySelector('.root').scrollHeight")
        pg.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
        b.close()
    if h > 1350:
        sys.exit(f"content overflows: {h}px > 1350px")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-q:v", "2",
                    str(out.with_suffix(".jpg"))], check=True)
    (HERE / i["caption_file"]).write_text(caption(day), encoding="utf-8")
    print(json.dumps(i, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "info":
        print(json.dumps(info(a[1] if len(a) > 1 else None), ensure_ascii=False, indent=1))
    elif len(a) == 2 and a[0] == "check":
        e = check(a[1])
        print("ok" if not e else "data problems:\n- " + "\n- ".join(e))
        sys.exit(1 if e else 0)
    elif len(a) == 2 and a[0] == "build":
        build(a[1])
    else:
        sys.exit(__doc__)
