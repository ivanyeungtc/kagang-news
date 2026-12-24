# Requirements and features

Compiled on 2026-12-22 from the Claude schedule instructions, the live page and the setup conversation. Dates are given where those sources record one. Personal details and private settings are left out because this repository is public.

**Status:** ✅ in place · 🟡 in place, not fully proven · ⏳ planned · ❌ removed on request

## 1. Editions and timing

| ID | Requirement | Status |
| --- | --- | --- |
| E1 | One newspaper in Traditional Chinese, combining Hong Kong, Richmond, BC and Canada news (2026-12-15) | ✅ |
| E2 | Full new edition every morning | ✅ |
| E3 | Lighter updates at midday and in the evening (2026-12-15) | ✅ |
| E4 | Refresh each kind of content at its own pace: news three times a day, weather panels and restaurants once | ✅ |
| E5 | Each morning is a new paper. A story from the day before returns only if there is a real development (2026-12-16) | ✅ |
| E6 | Show the last update time in the masthead, in 24-hour time | ✅ |
| E7 | Keep past editions, opened from a calendar on the date | ✅ |

## 2. Sections

| ID | Requirement | Status |
| --- | --- | --- |
| S1 | Nine tabs: 頭版, 溫哥華, 卑詩省, 加拿大, 香港, 國際, 財經, 科技, 網絡攻擊 | ✅ |
| S2 | Front page with a lead story, two sub-leads, 最新消息 and other important news | ✅ |
| S3 | 市況 box: Richmond gas, CAD/HKD, S&P 500, Nasdaq, Bitcoin, Hang Seng, Bank of Canada and Fed rates. Most rows have a trend line | ✅ |
| S4 | Gas price read in the morning and evening, with a further reading at 20:15 because prices often drop after 20:00 | ✅ |
| S5 | 今個星期要留意: a week calendar that fills in results after each event | ✅ |
| S6 | 溫哥華 weather: Richmond now, sunrise and sunset, 14-day forecast, 7-day Steveston tide graph | ✅ |
| S7 | 香港 weather: Observatory readings, warnings and 9-day forecast | ✅ |
| S8 | 溫哥華 restaurants: recent openings and closings | ✅ |
| S9 | 網絡攻擊 world map with numbered pins linked to ongoing incidents | ✅ |
| S10 | 本版熱門 at the bottom of each news tab: 24 hours, one week, one month (2026-12-17) | ✅ |
| S11 | Short editor's comment on each news tab | ✅ |

![Cyber tab with the world map](images/cyber-map.jpg)

## 3. Reporting rules

| ID | Requirement | Status |
| --- | --- | --- |
| N1 | Check each story against a second independent source or an official release | ✅ |
| N2 | Label every story 已核實, 單一來源 or 各方報道有出入 | ✅ |
| N3 | Merge reports of the same event into one story and tag every source | ✅ |
| N4 | Rank stories by impact on the reader: 高, 中 or 低 | ✅ |
| N5 | Add 對你嘅影響 to explain why a story matters | ✅ |
| N6 | Give each story a 詳細分析: combined report, what each source says, check results, and Claude's analysis marked as opinion | ✅ |
| N7 | List the outlets scanned for the edition | ✅ |
| N8 | Never invent a story, number or quote | ✅ |
| N9 | Include Hong Kong independent outlets, and cross-check mainland China stories across state, international and independent outlets | ✅ |
| N10 | Show a 更正 box only when there is a correction that day (2026-12-17) | ✅ |
| N11 | Use photos only where the licence allows it, with credit. Never use news outlets' own photos or private people's faces |🟡 Rule followed, but few stories have a photo |
| N12 | Keep personal details off the public page | ✅ |
| N13 | Save each story to a private news database for later searching | ✅ |

## 4. Page behaviour

| ID | Requirement | Status |
| --- | --- | --- |
| P1 | Looks like a printed newspaper, on phone and desktop | ✅ |
| P2 | Light and dark colours follow the device | ✅ |
| P3 | Swipe left or right to change tab (2026-12-17) | ✅ |
| P4 | Masthead shrinks while scrolling down and returns when scrolling up | ✅ |
| P5 | Clocks for Vancouver, Toronto and Hong Kong | ✅ |
| P6 | Share button and direct link for each story | ✅ |
| P7 | Links to earlier related stories in the archive | ✅ |

## 5. Publishing and Gemini

| ID | Requirement | Status |
| --- | --- | --- |
| G1 | Copy the newspaper to GitHub (2026-12-22) | ✅ |
| G2 | Sync automatically three times a day (2026-12-22) | 🟡 First run found no change; first automatic push still to come |
| G3 | Public website on GitHub Pages (2026-12-22) | ✅ |
| G4 | Gemini analysis page, refreshed after each changed edition (2026-12-22) | 🟡 First run worked; not yet triggered by an automatic sync |
| G5 | Check for keys and personal details before every push | ✅ |
| G6 | Document requirements, features and workflow in the repository (2026-12-22) | ✅ |
| G7 | Check two days of runs, through 2026-12-24 | ⏳ |
| G8 | Pause the Claude edition schedules and the sync **only after** the GitHub version in section 6 has run well alongside them | ⏳ |

## 6. Running on GitHub alone

Requested on 2026-12-22. After the switch, no scheduled task may use Claude. GitHub Actions does the work and Gemini does the writing.

| ID | Requirement | Status |
| --- | --- | --- |
| H1 | GitHub Actions collects news from sources three times a day | 🟡 Built; 49 feeds tested |
| H2 | Gemini selects, merges, ranks and summarises stories in Traditional Chinese | 🟡 Built |
| H3 | Check labels are set by counting independent sources, not by the model's opinion | 🟡 Built |
| H4 | GitHub Actions finds licensed photos on Wikimedia Commons, adds credit, and has Gemini look at each one before use | 🟡 Built |
| H5 | Weather, warnings, tides, markets and gas come from open sources | 🟡 Built |
| H6 | GitHub Actions archives each edition and publishes the site | 🟡 Built; first real day change still to come |
| H7 | Separate preview page first, so the current newspaper is not affected | ✅ |
| H8 | Keep every current feature except the Notion database (2026-12-22) | 🟡 See differences below |
| H9 | A second Gemini pass checks stories, analysis, calendar, restaurants and incidents against their sources, and code removes figures the sources do not contain | 🟡 Built |
| H10 | A start attempt every 30 minutes, because GitHub ran scheduled builds hours late or not at all (2026-12-23) | 🟡 Built |
| H11 | Fresh stories lead the front page (2026-12-23) | 🟡 Built |

🟡 here means it works in tests and is being compared with the Claude edition.

### Differences from the Claude edition

| Feature | GitHub version |
| --- | --- |
| Sources | RSS headlines and summaries only, not full articles |
| Outlets left out | Ming Pao, Sing Tao, CBC, CTV, HK01, The Standard, The Collective and Noms Magazine. They refuse automated reading or have no working feed |
| Gas | Metro Vancouver typical price, not the lowest Richmond station |
| Restaurants | News of openings and closings, without ratings |
| Hang Seng | Closing figure taken from news reports, so it can be a day late |
| Corrections | Added by hand in `auto/corrections.json` |
| Second opinion | The separate Gemini page compares with Claude, so it ends when Claude does. Each story keeps a Gemini analysis |

## 7. Removed or excluded on request

| Item | Status |
| --- | --- |
| 釣魚 (fishing) tab | ❌ |
| 超市特價 (supermarket deals) | ❌ |
| 熱門 as its own tab, and its front-page box. Replaced by S10 | ❌ |
| 更正 box on days with no correction. Replaced by N10 | ❌ |
| Sports news, and the TSX and Dow in the 市況 box | ❌ |

## Known gaps

- Few photos in recent editions. Photo count by edition: 35 on 2026-12-16, 19 on 12-17, 9 on 12-18, 6 on 12-20, 7 on 12-21 and 3 on 12-22, with none on the 12-22 front page. The files load correctly; the editions were written with fewer photos.
- No link from the newspaper to `gemini.html`. It has to be added to the Claude artifact, because the sync overwrites `index.html`.
- Gemini reads only the text of the edition. It does not check the news itself.
- `gemini.html` keeps only the latest analysis on the site. Earlier ones are in the Git history.
