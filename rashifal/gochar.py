"""Daily Chandra gochar (Moon transit) for the rashifal.

  python3 gochar.py [YYYY-MM-DD]      -> writes gochar/YYYY-MM-DD.json and prints it

Uses the Swiss Ephemeris (pip install pyswisseph) with the Lahiri ayanamsa (sidereal,
as Nepali panchangs use). Positions are taken at 06:30 Nepal time (around sunrise).

For each rashi it gives the house the Moon is passing through counted from that rashi,
the traditional Chandra-gochar result for that house, the themes of that house, and
background notes for slow planets (Jupiter, Saturn). The day's tithi and nakshatra are
included for the caption. The readings themselves are written from these hints.
"""
import datetime, json, pathlib, sys

import swisseph as swe

HERE = pathlib.Path(__file__).resolve().parent
NPT = datetime.timezone(datetime.timedelta(hours=5, minutes=45))
RASHI = ["मेष", "वृष", "मिथुन", "कर्कट", "सिंह", "कन्या", "तुला", "वृश्चिक", "धनु", "मकर", "कुम्भ", "मीन"]
NAKSHATRA = ["अश्विनी", "भरणी", "कृत्तिका", "रोहिणी", "मृगशिरा", "आर्द्रा", "पुनर्वसु", "पुष्य", "आश्लेषा",
             "मघा", "पूर्वाफाल्गुनी", "उत्तराफाल्गुनी", "हस्त", "चित्रा", "स्वाती", "विशाखा", "अनुराधा", "ज्येष्ठा",
             "मूल", "पूर्वाषाढा", "उत्तराषाढा", "श्रवण", "धनिष्ठा", "शतभिषा", "पूर्वभाद्रपद", "उत्तरभाद्रपद", "रेवती"]
TITHI = ["प्रतिपदा", "द्वितीया", "तृतीया", "चतुर्थी", "पञ्चमी", "षष्ठी", "सप्तमी", "अष्टमी",
         "नवमी", "दशमी", "एकादशी", "द्वादशी", "त्रयोदशी", "चतुर्दशी"]
# Chandra gochar: result of the Moon in each house counted from one's rashi
MOON = {1: "शुभ", 2: "मिश्रित", 3: "शुभ", 4: "सावधानी", 5: "मिश्रित", 6: "शुभ",
        7: "शुभ", 8: "सावधानी", 9: "मिश्रित", 10: "शुभ", 11: "शुभ", 12: "सावधानी"}
THEMES = {1: "स्वास्थ्य, आत्मविश्वास, मनोबल", 2: "धन, परिवार, बोली", 3: "साहस, भाइबहिनी, छोटो यात्रा",
          4: "घर, आमा, मनको शान्ति, सवारी", 5: "सन्तान, पढाइ, प्रेम, रचनात्मकता", 6: "प्रतिस्पर्धा, ऋण, विरोधीमाथि जित",
          7: "जीवनसाथी, साझेदारी, व्यापार", 8: "अप्रत्याशित काम, स्वास्थ्यमा सावधानी, ढिलाइ",
          9: "भाग्य, धर्म, गुरु, लामो यात्रा", 10: "काम, पेशा, मान–प्रतिष्ठा", 11: "लाभ, आम्दानी, साथीभाइ",
          12: "खर्च, थकान, टाढाको यात्रा, आराम"}
JUPITER_GOOD = {2, 5, 7, 9, 11}
SATURN_GOOD = {3, 6, 11}


def sidereal(jd, body):
    return swe.calc_ut(jd, body, swe.FLG_SIDEREAL)[0][0] % 360


def house(planet_sign, rashi_index):
    return (planet_sign - rashi_index) % 12 + 1


def compute(day=None):
    g = datetime.date.fromisoformat(day) if day else datetime.datetime.now(NPT).date()
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    t = datetime.datetime(g.year, g.month, g.day, 6, 30, tzinfo=NPT).astimezone(datetime.timezone.utc)
    jd = swe.julday(t.year, t.month, t.day, t.hour + t.minute / 60)
    moon, sun = sidereal(jd, swe.MOON), sidereal(jd, swe.SUN)
    jup, sat = sidereal(jd, swe.JUPITER), sidereal(jd, swe.SATURN)
    # Moon sign again at 18:30 to see if it changes during the day
    moon_eve = sidereal(jd + 0.5, swe.MOON)
    ms, ms_eve = int(moon // 30), int(moon_eve // 30)
    elong = (moon - sun) % 360
    tn = int(elong // 12)  # 0..29
    paksha = "शुक्ल" if tn < 15 else "कृष्ण"
    k = tn % 15
    tithi = "पूर्णिमा" if tn == 14 else ("औंसी" if tn == 29 else TITHI[k])
    out = {
        "date": g.isoformat(),
        "moon_rashi": RASHI[ms],
        "moon_rashi_evening": RASHI[ms_eve],
        "moon_changes_sign_today": ms != ms_eve,
        "nakshatra": NAKSHATRA[int(moon // (360 / 27))],
        "tithi": f"{paksha} {tithi}",
        "jupiter_rashi": RASHI[int(jup // 30)],
        "saturn_rashi": RASHI[int(sat // 30)],
        "signs": {},
    }
    for r, name in enumerate(RASHI):
        h = house(ms, r)
        out["signs"][name] = {
            "moon_house": h,
            "moon_result": MOON[h],
            "themes": THEMES[h],
            "jupiter": "अनुकूल" if house(int(jup // 30), r) in JUPITER_GOOD else "सामान्य",
            "saturn": "अनुकूल" if house(int(sat // 30), r) in SATURN_GOOD else "सामान्य",
        }
        if ms != ms_eve:
            h2 = house(ms_eve, r)
            out["signs"][name]["evening_moon_house"] = h2
            out["signs"][name]["evening_result"] = MOON[h2]
    return out


if __name__ == "__main__":
    o = compute(sys.argv[1] if len(sys.argv) > 1 else None)
    d = HERE / "gochar"; d.mkdir(exist_ok=True)
    (d / f"{o['date']}.json").write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(o, ensure_ascii=False, indent=1))
