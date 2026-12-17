# छिटो खबर — daily rashifal

Images and captions for the छिटो खबर Facebook page's daily rashifal post.
Every day a scheduled task writes new readings in our own words, renders the
image here and schedules a 6:00 AM (Nepal time) photo post through Windsor.ai.

This repo is **public** so Facebook can fetch each day's image from its
raw.githubusercontent.com link. Keep nothing private in it.

## Layout

- `rashifal/content/YYYY-MM-DD.json` — the day's 12 readings (`{"signs": {...}}`)
- `rashifal/images/YYYY-MM-DD.png` — the rendered 1080×1350 image
- `rashifal/captions/YYYY-MM-DD.txt` — the post caption
- `rashifal/render.py` — draws the image (same design as the canvas template)
- `rashifal/daily.py` — `info` gives the day's Nepali date and paths; `build` validates, renders and writes the caption
- `rashifal/reel.py` — makes the day's 9:16 reel WITH background music (`reels/YYYY-MM-DD.mp4`, 41 s) from the built content file. Music is required: it uses `--music PATH`, else `$RASHIFAL_MUSIC`, else `chito_khabar_private/music/rashifal_bg.m4a` cloned next to this repo, and stops with an error if none is found (never ship a silent reel; `--silent` exists only for tests). After encoding it measures the loudness and stops if the reel came out silent. `python3 reel.py --check-audio reels/DAY.mp4` checks any reel (exit 1 if silent or no audio); `python3 reel.py --add-music reels/DAY.mp4 reels/DAY_music.mp4` adds the music to an already-rendered reel without re-rendering. It also writes `reels/YYYY-MM-DD.txt`, the reel caption (`python3 reel.py --caption-only content/DAY.json reels/DAY.mp4` makes just the caption), and `reels/YYYY-MM-DD_cover.jpg`. The music file itself must never be committed to this public repo. Reels and their captions older than 30 days are deleted to keep the repo small.

## Instagram posting (all routines)

**Call Instagram `create_image_post` / `create_video_post` ONCE per post — never retry it.** Instagram often
answers "Application request limit reached" (or another error) even though the post WAS published; every retry
has created a duplicate post. Treat that error as "probably posted": do not call again, and report it as
"Instagram returned an error but the post most likely went up — please check".

## Run by hand

```
cd rashifal
npm install
pip install nepali-datetime playwright
python3 daily.py info                 # today in Nepal time
python3 daily.py build content/2026-11-26.json
```

## Rules for the readings

The readings follow the day's real Moon transit (चन्द्र गोचर). Run `python3 gochar.py` first
(needs `pip install pyswisseph`): it writes `gochar/YYYY-MM-DD.json` with the Moon's rashi,
nakshatra and tithi at 06:30 Nepal time (Lahiri ayanamsa), and for each rashi the house the
Moon transits from it, the traditional result (शुभ / मिश्रित / सावधानी), that house's themes,
and Jupiter/Saturn background. `daily.py build` then adds the tithi and nakshatra to the poster
and caption, with the note "चन्द्रमाको गोचरमा आधारित सामान्य फलादेश।".


- Write all 12 in fresh Nepali words. Never copy from a website or another page.
- One or two short sentences each, at most 90 characters, positive and general.
- No health, money or legal claims that someone might act on in a harmful way.
- Don't repeat the previous days' lines: read the last few files in `content/` first.

# Daily gold & silver rate

- `gold/rates.json` — every day's official rate (NPR per tola), used for the change, month low/high and the 7-day chart
- `gold/gold.py` — `info`, `add DAY GOLD SILVER`, `build DAY` (image + caption)
- `gold/images/`, `gold/captions/` — the day's card and caption

Rates come only from the Federation of Nepal Gold & Silver Dealers' Association (FENEGOSIDA),
as reported by at least two Nepali news portals that agree. No rate is published on Saturdays.
Fonts come from `rashifal/node_modules` (run `npm install` in `rashifal/`).

# Daily NEPSE update (English poster)

- `nepse/data/YYYY-MM-DD.json` — the day's closing figures (shape: see `nepse/data/2026-11-26.json`)
- `nepse/nepse.py` — `info` (date, trading day?) and `build DAY` (validates the data, renders the poster and caption)
- `nepse/images/`, `nepse/captions/` — the day's poster and caption

NEPSE trades Monday to Friday, 11:00–15:00, except public holidays. Figures come from ShareSansar's market page and are
cross-checked against Merolagani's top gainers/losers. Fonts: Inter from `rashifal/node_modules`.

# Daily आजको पात्रो (Nepali calendar card)

- `patro/patro.py` — `info`, `compute DAY` (writes `patro/data/DAY.json`), `build DAY` (image, JPEG for Instagram, caption)
- `patro/data/`, `patro/images/`, `patro/captions/` — the day's data, card and caption

`compute` calculates for Kathmandu (Swiss Ephemeris, Lahiri): BS date, weekday, sunrise/sunset,
the tithi running at sunrise (उदया तिथि) with paksha, lunar month (Nepal names कृष्ण पक्ष after the
next month) and when it ends, nakshatra and Moon rashi. Festivals, vratas, public holidays and
upcoming days cannot be calculated: they come from Hamro Patro each day.

Before building, check the data against https://www.hamropatro.com/ (today's tithi, nakshatra,
sunrise/sunset, events, holiday, next 7 days). **Hamro Patro wins** whenever it differs: copy its value,
and write what changed in `notes`. Fill `events` (today's festivals/days, Nepali names, at most 4),
`holiday` (true only if Hamro Patro marks a public holiday) and `upcoming` (up to 3 notable festivals or
vratas in the next 7 days, as `{"date": "मंसिर १८, शुक्र", "name": "..."}`; skip routine international days
there). Never post a card whose tithi or BS date disagrees with Hamro Patro.

# Daily विदेशी मुद्रा विनिमय दर (forex)

- `forex/forex.py` — `info`, `check DAY`, `build DAY` (image, JPEG for Instagram, caption)
- `forex/data/YYYY-MM-DD.json` — today's and yesterday's NRB rates, copied exactly from the API

Rates come only from Nepal Rastra Bank's official API. NRB sets each day's rate the afternoon before and
publishes it just after midnight, every day including Saturday. The GitHub Actions workflow
`.github/workflows/nrb-forex.yml` downloads it (00:20, backup 05:30 Nepal time; scheduled runs that start after 10:00 skip; if NRB
is unreachable it tries 3 times in under 2 minutes and ends with a warning, not a failure email) and saves it
exactly as published in `forex/nrb/YYYY-MM-DD.json`. The posting task copies that file to `forex/data/` — it never
reads nrb.org.np itself (scheduled runs cannot approve that site).
`check` catches bad data (INR must be 160.00/160.15; SAR, AED, QAR, OMR, BHD and HKD must fit their
USD pegs; buy < sell; no move over 5%). Never "fix" numbers by hand.
Instagram: call `create_image_post` ONCE — never retry, even after "Application request limit reached"; the post
usually went up anyway and a retry duplicates it (see "Instagram posting (all routines)").

## Rashifal reel music

The reel's background track (Meta Sound Collection, licensed for Facebook/Instagram only) is kept in the
private repo `chito_khabar_private`, and an AES-encrypted copy is kept at `rashifal/music/rashifal_bg.m4a.enc`
so scheduled runs never depend on reaching the private repo. `reel.py` decrypts it by itself when
`RASHIFAL_MUSIC_KEY` is set (the key lives only in the scheduled task, never in this repo). Never commit the
decrypted file.

## NEPSE top gainers / losers: ordinary shares only

Readers want actual company shares, so the poster's top 5 gainers/losers skip mutual funds, debentures/bonds,
promoter and preference shares. Put at least 12 candidates (sorted by % change) in each list of
`nepse/data/DAY.json`; `nepse.py build` drops non-equity (`nepse/non_equity.json` + rules: digits in symbol,
symbol ending in PO, price under Rs 50) and keeps the top 5. `python3 nepse.py equity SYMBOL LTP` checks one.
If a new fund/promoter/preference symbol slips through, add it to `non_equity.json`.

# Breaking news drafts (owner approves before anything is posted)

`news/news.py` — `info`, `build drafts/DAY-N.json`, `mark-posted DAY-N`. Drafts live in `news/drafts/`
(json + png card + jpg for Instagram + txt caption); `news/posted.json` records what went out.

**What counts as hook news:** surprising, dramatic or very human stories people will stop for and share —
a major disaster (earthquake, flood, landslide, big accident with casualties), an unusual act by a well-known
person, a viral incident, a big national decision that affects daily life (fuel price, holidays, exam results,
visa/foreign-employment rules), a big sports win, major world events. **Skip** routine news: meetings, speeches,
statements, inaugurations, ordinary crime, press releases, opinion, anything older than ~6 hours, anything
already drafted or posted in the last 3 days (`news.py info` lists them), graphic violence, and unconfirmed
social-media rumours.

**Accuracy rules (non-negotiable):**
- At least 2 independent, established outlets must report the same core facts (Kantipur, Onlinekhabar, Setopati,
  Ratopati, Nagarik, BBC Nepali, Kathmandu Post, Republica, Himalayan Times, Nepal Press, Ukaalo; world: BBC,
  Reuters, AP, Al Jazeera, AFP). Hamro Patro's news page shows how many outlets carry each story.
- Write everything in our own words — never copy a sentence or a headline. Keep numbers exactly as reported.
- Anything negative about a named person is an allegation unless officially confirmed: attribute it
  ("…को आरोप", "प्रहरीका अनुसार", "भिडियोमा देखिएअनुसार") — never state it as fact in the headline.
- Headline: Nepali, at most ~70 characters, punchy but true; no ALL-CAPS-style exaggeration, no "shocking!!!".
- No news photos (copyright): the card is text only.
- Do not put sources (स्रोत) on the card image; sources go only in the caption.

**Publishing an approved draft** (owner says e.g. "post 2026-12-14-2" in a Claude chat): check the story is still
accurate (search for updates; fix numbers and rebuild if they changed), then Windsor `create_photo_post`
(facebook_organic, account 1428163967051123, image_url = raw GitHub link of the .png, caption = the .txt) and
`create_image_post` (instagram, account 17841473440324045, the .jpg — call it once only, never retry; see
"Instagram posting"), then `python3 news.py mark-posted DAY-N`
and commit `news/posted.json`.
