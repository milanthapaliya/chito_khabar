"""छिटो खबर — daily "आजको पात्रो" (today's Nepali calendar) card.

  python3 patro.py info [YYYY-MM-DD]
      Nepal-time date info, file paths and publish time (defaults to today in Nepal).

  python3 patro.py compute [YYYY-MM-DD]
      Calculates the day's panchang for Kathmandu and writes data/DAY.json:
      BS date, weekday, sunrise/sunset, tithi AT SUNRISE (उदया तिथि) with paksha and
      lunar month, nakshatra and Moon rashi at sunrise, plus empty "events" and
      "holiday" fields. Swiss Ephemeris, Lahiri ayanamsa.

  python3 patro.py build DAY
      Renders images/DAY.png (1080x1350), images/DAY.jpg (Instagram) and captions/DAY.txt
      from data/DAY.json.

Before building, check data/DAY.json against Hamro Patro and fill in the day's
events (Nepali names) and holiday flag: festivals and public holidays cannot be
calculated. Where Hamro Patro differs, its value wins (see README).
Fonts come from rashifal/node_modules (run npm install in rashifal/).
"""
import datetime, html, json, pathlib, subprocess, sys

import nepali_datetime as nd
import swisseph as swe

HERE = pathlib.Path(__file__).resolve().parent
FONTS = HERE.parent / "rashifal/node_modules/@fontsource"
NPT = datetime.timezone(datetime.timedelta(hours=5, minutes=45))
KTM = (85.3240, 27.7172, 1400)  # lon, lat, altitude (m)
RED, BLUE = "#C8102E", "#003893"

WEEKDAYS = ["सोमबार", "मंगलबार", "बुधबार", "बिहीबार", "शुक्रबार", "शनिबार", "आइतबार"]
MONTHS = ["बैशाख", "जेठ", "असार", "साउन", "भदौ", "असोज", "कात्तिक",
          "मंसिर", "पुस", "माघ", "फागुन", "चैत"]
# lunar months, index 0 = चैत (amanta month starting with the Sun in मीन)
LUNAR = ["चैत", "बैशाख", "जेठ", "असार", "साउन", "भदौ", "असोज", "कात्तिक",
         "मंसिर", "पुस", "माघ", "फागुन"]
EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December"]
RASHI = ["मेष", "वृष", "मिथुन", "कर्कट", "सिंह", "कन्या", "तुला", "वृश्चिक", "धनु", "मकर", "कुम्भ", "मीन"]
NAKSHATRA = ["अश्विनी", "भरणी", "कृत्तिका", "रोहिणी", "मृगशिरा", "आर्द्रा", "पुनर्वसु", "पुष्य", "आश्लेषा",
             "मघा", "पूर्वाफाल्गुनी", "उत्तराफाल्गुनी", "हस्त", "चित्रा", "स्वाती", "विशाखा", "अनुराधा", "ज्येष्ठा",
             "मूल", "पूर्वाषाढा", "उत्तराषाढा", "श्रवण", "धनिष्ठा", "शतभिषा", "पूर्वभाद्रपद", "उत्तरभाद्रपद", "रेवती"]
TITHI = ["प्रतिपदा", "द्वितीया", "तृतीया", "चतुर्थी", "पञ्चमी", "षष्ठी", "सप्तमी", "अष्टमी",
         "नवमी", "दशमी", "एकादशी", "द्वादशी", "त्रयोदशी", "चतुर्दशी"]
DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")


def ne(x):
    return str(x).translate(DIGITS)


def today():
    return datetime.datetime.now(NPT).date()


def info(day=None):
    g = datetime.date.fromisoformat(day) if day else today()
    b = nd.date.from_datetime_date(g)
    d = g.isoformat()
    return {
        "gregorian": d,
        "bs": f"{b.year}-{b.month:02d}-{b.day:02d}",
        "weekday": WEEKDAYS[g.weekday()],
        "data_file": f"data/{d}.json",
        "image_file": f"images/{d}.png",
        "jpeg_file": f"images/{d}.jpg",
        "caption_file": f"captions/{d}.txt",
        "publish_at_utc": f"{(g - datetime.timedelta(days=1)).isoformat()}T23:45:00Z",  # 05:30 Nepal time
    }


# ---------- astronomy ----------
def jd_of(dt):
    u = dt.astimezone(datetime.timezone.utc)
    return swe.julday(u.year, u.month, u.day, u.hour + u.minute / 60 + u.second / 3600)


def npt_of(jd):
    y, m, d, h = swe.revjul(jd)
    base = datetime.datetime(y, m, d, tzinfo=datetime.timezone.utc) + datetime.timedelta(hours=h)
    return (base + datetime.timedelta(seconds=30)).astimezone(NPT).replace(second=0, microsecond=0)


def sid(jd, body):
    return swe.calc_ut(jd, body, swe.FLG_SIDEREAL)[0][0] % 360


def elong(jd):
    return (sid(jd, swe.MOON) - sid(jd, swe.SUN)) % 360


def rise_set(g):
    start = jd_of(datetime.datetime(g.year, g.month, g.day, 0, 0, tzinfo=NPT))
    rise = swe.rise_trans(start, swe.SUN, swe.CALC_RISE, KTM)[1][0]
    sset = swe.rise_trans(start, swe.SUN, swe.CALC_SET, KTM)[1][0]
    return rise, sset


def last_new_moon(jd):
    """JD of the most recent new moon (elongation 0) before jd."""
    t = jd - elong(jd) / 12.19  # rough: Moon gains ~12.19 deg/day on the Sun
    for _ in range(30):
        e = elong(t)
        if e > 180:
            e -= 360
        if abs(e) < 1e-6:
            break
        t -= e / 12.19
    return t


def tithi_end(jd, tn):
    """When tithi number tn (0..29) ends, searching forward from jd."""
    target = ((tn + 1) * 12) % 360
    lo, hi = jd, jd + 1.5
    for _ in range(50):
        mid = (lo + hi) / 2
        if (elong(mid) - target) % 360 < 180:  # already past the boundary
            hi = mid
        else:
            lo = mid
    return hi


def compute(day=None):
    g = datetime.date.fromisoformat(day) if day else today()
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    rise, sset = rise_set(g)
    e = elong(rise)
    tn = int(e // 12)
    paksha = "शुक्ल" if tn < 15 else "कृष्ण"
    tname = "पूर्णिमा" if tn == 14 else ("औंसी" if tn == 29 else TITHI[tn % 15])
    # lunar month: amanta month from the Sun's sign at the last new moon;
    # Nepal names the कृष्ण पक्ष after the next month (purnimanta).
    nm = last_new_moon(rise)
    sun_sign = int(sid(nm, swe.SUN) // 30)
    nxt = last_new_moon(nm + 31)
    adhik = int(sid(nxt, swe.SUN) // 30) == sun_sign
    amanta = (sun_sign + 1) % 12
    lunar = LUNAR[(amanta + 1) % 12] if paksha == "कृष्ण" else LUNAR[amanta]
    moon = sid(rise, swe.MOON)
    b = nd.date.from_datetime_date(g)
    end = npt_of(tithi_end(rise, tn))
    out = {
        "date": g.isoformat(),
        "bs_year": b.year, "bs_month": b.month, "bs_day": b.day,
        "bs_month_name": MONTHS[b.month - 1],
        "weekday": WEEKDAYS[g.weekday()],
        "english_date": f"{g.day} {EN_MONTHS[g.month - 1]} {g.year}",
        "sunrise": npt_of(rise).strftime("%H:%M"),
        "sunset": npt_of(sset).strftime("%H:%M"),
        "lunar_month": lunar + (" (अधिक)" if adhik and paksha == "शुक्ल" else ""),
        "paksha": paksha,
        "tithi": tname,
        "tithi_ends": end.strftime("%Y-%m-%d %H:%M"),
        "nakshatra": NAKSHATRA[int(moon // (360 / 27))],
        "moon_rashi": RASHI[int(moon // 30)],
        "events": [],
        "upcoming": [],
        "holiday": False,
        "checked_against": "",
        "notes": "",
    }
    return out


# ---------- rendering ----------
def font_faces():
    out = []
    for w in (400, 500, 700, 800):
        for sub in ("devanagari", "latin"):
            f = FONTS / f"mukta/files/mukta-{sub}-{w}-normal.woff2"
            if f.exists():
                out.append(f"@font-face{{font-family:Mukta;font-weight:{w};"
                           f"src:url('{f.as_uri()}') format('woff2');}}")
    return "\n".join(out)


def daylength(rise, sset):
    a = [int(x) for x in rise.split(":")]; b = [int(x) for x in sset.split(":")]
    m = (b[0] * 60 + b[1]) - (a[0] * 60 + a[1])
    return f"{ne(m // 60)} घण्टा {ne(m % 60)} मिनेट"


def time12(hhmm):
    h, m = map(int, hhmm.split(":"))
    return f"{ne(h % 12 or 12)}:{ne(f'{m:02d}')}"


def build_html(c):
    esc = html.escape
    events = [e for e in c.get("events", []) if e.strip()]
    holiday = c.get("holiday")
    ev_html = ""
    if events or holiday:
        tag = (f'<span style="background:{RED};color:#fff;font-size:22px;font-weight:700;padding:3px 14px;'
               f'border-radius:4px;margin-right:14px;vertical-align:3px">सार्वजनिक बिदा</span>') if holiday else ""
        body = " · ".join(esc(e) for e in events[:4]) if events else ""
        ev_html = f"""<div style="margin:22px 56px 0;border-left:6px solid {RED};background:#fff;padding:18px 24px">
<div style="font-size:22px;font-weight:700;color:#8A847A;letter-spacing:.5px">आजको विशेष</div>
<div class="ev" style="font-size:32px;font-weight:700;line-height:1.35;margin-top:2px">{tag}{body}</div></div>"""

    def cell(label, value, sub=""):
        s = f'<div style="font-size:20px;color:#8A847A;font-weight:500;margin-top:2px">{esc(sub)}</div>' if sub else ""
        return (f'<div class="cell"><div class="l">{label}</div><div class="v">{esc(value)}</div>{s}</div>')

    te = c.get("tithi_ends", "")
    te_sub = ""
    if te:
        d, t = te.split(" ")
        when = "आज" if d == c["date"] else "भोलि"
        te_sub = f"{when} {time12(t)} {'बजेसम्म' if True else ''}"
        h = int(t.split(":")[0])
        part = "बिहान" if 4 <= h < 12 else ("दिउँसो" if 12 <= h < 16 else ("साँझ" if 16 <= h < 19 else "राति"))
        te_sub = f"{when} {part} {time12(t)} सम्म"
    cells = "".join([
        cell("तिथि", f"{c['paksha']} {c['tithi']}", te_sub),
        cell("नक्षत्र", c["nakshatra"]),
        cell("चन्द्र राशि", c["moon_rashi"]),
        cell("सूर्योदय", f"बिहान {time12(c['sunrise'])}"),
        cell("सूर्यास्त", f"साँझ {time12(c['sunset'])}"),
        cell("दिनमान", daylength(c["sunrise"], c["sunset"])),
    ])
    up = [u for u in c.get("upcoming", []) if u.get("name", "").strip()][:3]
    up_html = ""
    if up:
        rows = "".join(
            f'<div style="display:flex;gap:22px;padding:12px 0;border-top:1px solid #E4DED3">'
            f'<div style="width:190px;font-size:26px;font-weight:700;color:{BLUE}">{esc(u.get("date", ""))}</div>'
            f'<div style="flex:1;font-size:26px;font-weight:500">{esc(u["name"])}</div></div>' for u in up)
        up_html = (f'<div style="margin:24px 56px 0"><div style="font-size:22px;font-weight:700;color:#8A847A;'
                   f'letter-spacing:.5px;padding-bottom:6px">आउँदा दिनमा</div>{rows}</div>')
    day_color = RED if (holiday or c["weekday"] == "शनिबार") else "#1C1C1C"
    return f"""<!doctype html><html lang="ne"><head><meta charset="utf-8"><style>
{font_faces()}
body{{margin:0}}
.root{{width:1080px;height:1350px;box-sizing:border-box;background:#F7F4EE;font-family:Mukta,sans-serif;color:#1C1C1C;display:flex;flex-direction:column}}
.cell{{background:#fff;border:1px solid #E4DED3;border-radius:6px;padding:18px 22px 20px}}
.l{{font-size:21px;font-weight:700;color:{RED};letter-spacing:.3px}}
.v{{font-size:34px;font-weight:700;line-height:1.25}}
</style></head><body><div class="root">
<div style="height:12px;background:{RED}"></div><div style="height:4px;background:{BLUE}"></div>
<div style="padding:34px 56px 0;display:flex;justify-content:space-between;align-items:flex-end">
<div><div style="font-size:26px;font-weight:800;color:{RED};line-height:1.2">छिटो खबर</div>
<div style="font-size:84px;font-weight:800;line-height:1.05;letter-spacing:-1px;margin-top:4px">आजको पात्रो</div></div>
<div style="text-align:right;padding-bottom:12px;font-size:26px;font-weight:500;color:#555049;line-height:1.3">{esc(c['english_date'])}</div></div>
<div style="height:3px;background:#1C1C1C;margin:22px 56px 0"></div>
<div style="margin:26px 56px 0;display:flex;background:#fff;border:1px solid #E4DED3;border-radius:8px;overflow:hidden">
 <div style="width:330px;background:{RED};color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:18px 0 26px">
  <div style="font-size:38px;font-weight:700;line-height:1.1">{esc(c['bs_month_name'])}</div>
  <div style="font-size:200px;font-weight:800;line-height:.95;margin-top:10px">{ne(c['bs_day'])}</div>
 </div>
 <div style="flex:1;padding:30px 40px;display:flex;flex-direction:column;justify-content:center">
  <div style="font-size:64px;font-weight:800;line-height:1.1;color:{day_color}">{esc(c['weekday'])}</div>
  <div style="font-size:36px;font-weight:500;line-height:1.3;margin-top:10px;color:#555049">{esc(c['bs_month_name'])} {ne(c['bs_day'])}, {ne(c['bs_year'])} साल</div>
  <div style="font-size:30px;font-weight:700;line-height:1.3;margin-top:14px">{esc(c['lunar_month'])} {esc(c['paksha'])} {esc(c['tithi'])}</div>
 </div>
</div>
{ev_html}
<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;padding:22px 56px 0">{cells}</div>
{up_html}
<div style="margin-top:auto;background:{RED};color:#fff;padding:22px 56px;display:flex;justify-content:space-between;align-items:center">
<div><div style="font-size:30px;font-weight:800;line-height:1.15">छिटो खबर</div><div style="font-size:19px;font-weight:500;opacity:.9;line-height:1.2;letter-spacing:.3px">facebook.com/chitokhabarnepal</div></div>
<div style="font-size:24px;font-weight:500">दिनहुँ पात्रोका लागि फलो गर्नुहोस्</div></div>
</div></body></html>"""


def caption(c):
    events = [e for e in c.get("events", []) if e.strip()]
    lines = [f"📅 आजको पात्रो | {c['weekday']}, {c['bs_month_name']} {ne(c['bs_day'])}, {ne(c['bs_year'])}",
             f"🗓️ {c['english_date']}", ""]
    if c.get("holiday"):
        lines.append("🔴 आज सार्वजनिक बिदा")
    if events:
        lines.append("✨ आजको विशेष: " + " / ".join(events))
    if c.get("holiday") or events:
        lines.append("")
    lines += [f"🌙 तिथि: {c['lunar_month']} {c['paksha']} {c['tithi']}",
              f"⭐ नक्षत्र: {c['nakshatra']}",
              f"🔮 चन्द्र राशि: {c['moon_rashi']}",
              f"🌅 सूर्योदय: बिहान {time12(c['sunrise'])}  |  🌇 सूर्यास्त: साँझ {time12(c['sunset'])}",
              ""]
    up = [u for u in c.get("upcoming", []) if u.get("name", "").strip()][:3]
    if up:
        lines.append("📆 आउँदा दिनमा:")
        lines += [f"• {u.get('date', '')}: {u['name']}" for u in up]
        lines.append("")
    lines += ["👇 आज तपाईंको के योजना छ? कमेन्टमा लेख्नुहोस्।", "",
              "📌 दिनहुँ पात्रो र राशिफलका लागि छिटो खबर लाई फलो गर्नुहोस्।",
              "ℹ️ समय काठमाडौंको अनुसार।", "",
              "#आजकोपात्रो #नेपालीपात्रो #nepalicalendar #तिथि #छिटोखबर #नेपाल"]
    return "\n".join(lines)


def to_jpeg(png):
    jpg = pathlib.Path(png).with_suffix(".jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(png), "-q:v", "2", str(jpg)], check=True)
    return jpg


def build(day):
    from playwright.sync_api import sync_playwright
    i = info(day)
    c = json.loads((HERE / i["data_file"]).read_text(encoding="utf-8"))
    for k in ("bs_day", "bs_month_name", "weekday", "tithi", "paksha", "nakshatra", "sunrise", "sunset"):
        if not str(c.get(k, "")).strip():
            sys.exit(f"missing field: {k}")
    (HERE / "images").mkdir(exist_ok=True)
    (HERE / "captions").mkdir(exist_ok=True)
    page = HERE / "_page.html"
    page.write_text(build_html(c), encoding="utf-8")
    out = HERE / i["image_file"]
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        pg.goto(page.as_uri())
        pg.evaluate("document.fonts.ready")
        h = pg.evaluate("document.querySelector('.root').scrollHeight")
        pg.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
        b.close()
    if h > 1350:
        sys.exit(f"content overflows: {h}px > 1350px; shorten the events")
    to_jpeg(out)
    (HERE / i["caption_file"]).write_text(caption(c), encoding="utf-8")
    print(json.dumps(i, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "info":
        print(json.dumps(info(a[1] if len(a) > 1 else None), ensure_ascii=False, indent=1))
    elif a and a[0] == "compute":
        o = compute(a[1] if len(a) > 1 else None)
        d = HERE / "data"; d.mkdir(exist_ok=True)
        f = d / f"{o['date']}.json"
        f.write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(o, ensure_ascii=False, indent=1))
    elif len(a) == 2 and a[0] == "build":
        build(a[1])
    else:
        sys.exit(__doc__)
