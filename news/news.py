"""छिटो खबर — breaking-news headline cards (drafts for the owner's approval).

  python3 news.py info
      Nepal date/time, paths, the next draft number for today, recent stories (for de-duplication).

  python3 news.py build drafts/DAY-N.json
      Renders drafts/DAY-N.png (1080x1350), drafts/DAY-N.jpg (Instagram) and drafts/DAY-N.txt (caption).

  python3 news.py mark-posted DAY-N
      Records a draft as published (posted.json) after the owner approved it.

Draft JSON:
  {"id": "2026-12-14-1", "tag": "ब्रेकिङ", "headline": "...", "subline": "...",
   "lede": "the single most striking fact, NOT a repeat of the headline (first line of the caption)",
   "body": ["short paragraph", "..."], "points": ["key number/fact", "..."], "question": "...", "hashtags": ["#..."],
   "sources": [{"name": "Onlinekhabar", "url": "https://..."}, ...],
   "story_key": "china-earthquake-2026-12-14", "found_at": "2026-12-14 13:35"}
Rules are in README.md ("Breaking news drafts").
"""
import datetime, html, json, pathlib, subprocess, sys

import nepali_datetime as nd

HERE = pathlib.Path(__file__).resolve().parent
FONTS = HERE.parent / "rashifal/node_modules/@fontsource"
NPT = datetime.timezone(datetime.timedelta(hours=5, minutes=45))
RED, BLUE = "#C8102E", "#003893"
WEEKDAYS = ["सोमबार", "मंगलबार", "बुधबार", "बिहीबार", "शुक्रबार", "शनिबार", "आइतबार"]
MONTHS = ["बैशाख", "जेठ", "असार", "साउन", "भदौ", "असोज", "कात्तिक", "मंसिर", "पुस", "माघ", "फागुन", "चैत"]
DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")
TAG_COLORS = {"ब्रेकिङ": RED, "भूकम्प": RED, "दुर्घटना": RED, "विश्व": BLUE, "राजनीति": "#1C1C1C",
              "खेलकुद": "#1B7F3B", "मनोरञ्जन": "#7A2E8C", "अर्थ": "#B7791F", "समाज": "#555049"}


def ne(x):
    return str(x).translate(DIGITS)


def now():
    return datetime.datetime.now(NPT)


def posted():
    f = HERE / "posted.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"posted": []}


def info():
    n = now()
    d = n.date().isoformat()
    drafts = HERE / "drafts"
    existing = sorted(drafts.glob(f"{d}-*.json")) if drafts.exists() else []
    recent = []
    cutoff = (n.date() - datetime.timedelta(days=3)).isoformat()
    for f in sorted(drafts.glob("*.json")) if drafts.exists() else []:
        if f.stem[:10] >= cutoff:
            j = json.loads(f.read_text(encoding="utf-8"))
            recent.append({"id": j.get("id"), "story_key": j.get("story_key"), "headline": j.get("headline")})
    return {"now": n.strftime("%Y-%m-%d %H:%M"), "today": d, "next_id": f"{d}-{len(existing) + 1}",
            "drafts_today": [f.stem for f in existing], "recent_stories_3_days": recent,
            "posted_recently": [p for p in posted()["posted"] if p["id"][:10] >= cutoff]}


def font_faces():
    out = []
    for w in (400, 500, 700, 800):
        for sub in ("devanagari", "latin"):
            f = FONTS / f"mukta/files/mukta-{sub}-{w}-normal.woff2"
            if f.exists():
                out.append(f"@font-face{{font-family:Mukta;font-weight:{w};src:url('{f.as_uri()}') format('woff2');}}")
    return "\n".join(out)


def date_line(c):
    t = datetime.datetime.strptime(c.get("found_at") or now().strftime("%Y-%m-%d %H:%M"), "%Y-%m-%d %H:%M")
    b = nd.date.from_datetime_date(t.date())
    return f"{WEEKDAYS[t.weekday()]}, {MONTHS[b.month - 1]} {ne(b.day)}, {ne(b.year)}"


def build_html(c, size):
    esc = html.escape
    tag = c.get("tag", "ब्रेकिङ")
    col = TAG_COLORS.get(tag, RED)
    src = " · ".join(esc(s["name"]) for s in c.get("sources", [])[:3])
    sub = (f'<div style="font-size:38px;font-weight:500;line-height:1.35;color:#3A3631;margin-top:34px;'
           f'border-left:6px solid {col};padding-left:24px">{esc(c["subline"])}</div>') if c.get("subline") else ""
    return f"""<!doctype html><html lang="ne"><head><meta charset="utf-8"><style>{font_faces()}
body{{margin:0}}
.root{{width:1080px;height:1350px;box-sizing:border-box;background:#F7F4EE;font-family:Mukta,sans-serif;color:#1C1C1C;display:flex;flex-direction:column}}
</style></head><body><div class="root">
<div style="height:12px;background:{RED}"></div><div style="height:4px;background:{BLUE}"></div>
<div style="padding:40px 64px 0;display:flex;justify-content:space-between;align-items:center">
 <div style="font-size:30px;font-weight:800;color:{RED}">छिटो खबर</div>
 <div style="font-size:26px;font-weight:500;color:#555049">{esc(date_line(c))}</div></div>
<div style="flex:1;display:flex;flex-direction:column;justify-content:center;padding:0 64px">
 <div><span style="display:inline-block;background:{col};color:#fff;font-size:30px;font-weight:800;padding:6px 22px;border-radius:6px;letter-spacing:.5px">{esc(tag)}</span></div>
 <div class="hl" style="font-size:{size}px;font-weight:800;line-height:1.18;letter-spacing:-.5px;margin-top:30px">{esc(c['headline'])}</div>
 {sub}
</div>
<div style="padding:0 64px 26px;font-size:24px;color:#8A847A;font-weight:500">{('स्रोत: ' + src) if src else ''}</div>
<div style="background:{RED};color:#fff;padding:22px 64px;display:flex;justify-content:space-between;align-items:center">
 <div><div style="font-size:30px;font-weight:800;line-height:1.15">छिटो खबर</div><div style="font-size:19px;font-weight:500;opacity:.9;line-height:1.2">facebook.com/chitokhabarnepal</div></div>
 <div style="font-size:24px;font-weight:500">पूरा विवरण क्याप्सनमा 👇</div></div>
</div></body></html>"""


def caption(c):
    """Hook first: Facebook shows only ~2 lines before "See more", and the headline is already on the card."""
    t = datetime.datetime.strptime(c.get("found_at") or now().strftime("%Y-%m-%d %H:%M"), "%Y-%m-%d %H:%M")
    h = t.hour % 12 or 12
    part = "बिहान" if 4 <= t.hour < 12 else ("दिउँसो" if t.hour < 16 else ("साँझ" if t.hour < 19 else "राति"))
    lines = [f"🔴 {c.get('lede') or c['headline']}", ""]
    lines += [p for para in c.get("body", []) for p in (para, "")]
    if c.get("points"):
        lines.append("📌 मुख्य कुरा:")
        lines += [f"• {x}" for x in c["points"]]
        lines.append("")
    if c.get("question"):
        lines += [f"👇 {c['question']}", ""]
    if c.get("sources"):
        lines.append("स्रोत: " + ", ".join(s["name"] for s in c["sources"]))
    lines.append(f"🕐 {part} {ne(h)}:{ne(f'{t.minute:02d}')} बजेसम्मको जानकारी · थप अपडेटका लागि छिटो खबर फलो गर्नुहोस्।")
    tags = c.get("hashtags") or []
    lines += ["", " ".join(dict.fromkeys(tags + ["#छिटोखबर", "#ताजाखबर", "#नेपाल"]))]
    return "\n".join(lines)


def validate(c):
    errs = []
    for k in ("id", "headline", "body", "sources", "story_key"):
        if not c.get(k):
            errs.append(f"missing {k}")
    if len(c.get("headline", "")) > 90:
        errs.append("headline longer than 90 characters")
    if len(c.get("sources", [])) < 2:
        errs.append("need at least 2 independent sources")
    if len(caption(c)) > 2100:
        errs.append("caption too long for Instagram (2,200 max)")
    if errs:
        sys.exit("draft problems:\n- " + "\n- ".join(errs))


def build(path):
    from playwright.sync_api import sync_playwright
    path = pathlib.Path(path)
    c = json.loads(path.read_text(encoding="utf-8"))
    validate(c)
    out = path.with_suffix(".png")
    page = HERE / "_page.html"
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for size in (124, 112, 104, 96, 88, 80, 72, 66, 60):  # biggest headline that fits
            page.write_text(build_html(c, size), encoding="utf-8")
            pg.goto(page.as_uri()); pg.evaluate("document.fonts.ready")
            if pg.evaluate("document.querySelector('.root').scrollHeight") <= 1350:
                break
        else:
            sys.exit("headline/subline too long to fit: shorten them")
        pg.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
        b.close()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-q:v", "2", str(out.with_suffix(".jpg"))], check=True)
    path.with_suffix(".txt").write_text(caption(c), encoding="utf-8")
    print(json.dumps({"png": str(out), "jpg": str(out.with_suffix(".jpg")),
                      "caption": str(path.with_suffix(".txt")), "headline_px": size}, ensure_ascii=False))


def mark_posted(did):
    p = posted()
    if not any(x["id"] == did for x in p["posted"]):
        c = json.loads((HERE / "drafts" / f"{did}.json").read_text(encoding="utf-8"))
        p["posted"].append({"id": did, "story_key": c.get("story_key"), "headline": c.get("headline"),
                            "posted_at": now().strftime("%Y-%m-%d %H:%M")})
        (HERE / "posted.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    print("marked", did)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "info":
        print(json.dumps(info(), ensure_ascii=False, indent=1))
    elif len(a) == 2 and a[0] == "build":
        build(a[1])
    elif len(a) == 2 and a[0] == "mark-posted":
        mark_posted(a[1])
    else:
        sys.exit(__doc__)
