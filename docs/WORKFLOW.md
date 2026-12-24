# Workflow

All times are Vancouver time, UTC-7.

## A day at a glance

| Time | Job | Runs in | Result |
| --- | --- | --- | --- |
| 07:43 | Morning edition | Claude schedule | Archives yesterday's page and builds the new edition |
| **08:43** | **Sync** | Claude schedule | Pushes the morning edition here |
| 12:00 | Midday update | Claude schedule | Adds news, updates weather line and markets |
| **12:43** | **Sync** | Claude schedule | Pushes the midday version |
| 18:30 | Evening update | Claude schedule | Adds news and refreshes the gas price |
| 20:15 | Gas price | Claude schedule | Updates the gas row only, if it can read a price |
| **20:43** | **Sync** | Claude schedule | Pushes the evening version |
| After each push that changes `index.html` | Gemini analysis | GitHub Actions | Rewrites `gemini.html` |
| After each push | Site build | GitHub Pages | Updates the website, usually within two minutes |

Schedules can start a few minutes late.

```mermaid
sequenceDiagram
  participant W as Claude edition jobs
  participant A as Claude artifact
  participant S as Sync job
  participant R as Repo (main)
  participant G as GitHub Actions
  participant M as Gemini API
  participant P as GitHub Pages
  W->>A: Publish edition
  S->>A: List files and checksums
  alt Nothing changed
    S-->>S: Stop, no commit
  else Files changed
    S->>A: Download changed files
    S->>S: Verify checksums, scan for keys and personal details
    S->>R: Commit and push
    R->>P: Build site
    R->>G: index.html changed
    G->>M: Send stories
    M-->>G: Return analysis
    G->>R: Commit gemini.html
    G->>P: Request site build
  end
```

## 1. Edition jobs

Four Claude schedules research, check and write the page. They publish to the Claude artifact, not to this repository. The rules they follow are in [Requirements](REQUIREMENTS.md).

## 2. Sync job

1. Compares each artifact file with this repository by SHA-256 checksum.
2. Stops without a commit if nothing changed. **A missing commit is therefore not always a failure.**
3. Downloads only new or changed files and verifies every checksum.
4. Scans changed text for keys, passwords, email addresses and personal details. If it finds any, it does not push.
5. Commits as `Update 加港晨報: YYYY-MM-DD HH:MM` and pushes to `main`. It never force-pushes.

It does not delete files, so old archives, photos and these documents stay.

## 3. Gemini analysis

Files: [`gemini-analysis.yml`](../.github/workflows/gemini-analysis.yml) and [`gemini_analysis.py`](../.github/scripts/gemini_analysis.py).

1. Starts when `index.html`, the script or the workflow file changes on `main`. It can also be started by hand.
2. Reads every news story from `index.html`, including Claude's analysis. Weather and restaurant cards are skipped.
3. Asks Gemini for an overview, key stories, links between stories, differences from Claude's analysis, and open questions.
4. Drops any item that points to a story not in the edition, and escapes all text before writing the page.
5. Commits `gemini.html` and asks GitHub Pages to rebuild.

It tries `gemini-flash-latest`, then `gemini-3.5-flash`, then `gemini-3.1-flash-lite`, with two attempts each. If all fail, the previous `gemini.html` stays online.

![Gemini analysis page](images/gemini-page.jpg)

### Settings

Under **Settings → Secrets and variables → Actions**:

| Name | Type | Needed | Purpose |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | Secret | Yes | Key from [Google AI Studio](https://aistudio.google.com/apikey) |
| `GEMINI_MODEL` | Variable | No | Model to try first |

GitHub Pages must be set to **Deploy from a branch**, `main`, `/ (root)`.

## 4. GitHub edition (preview)

Page: https://ivanyeungtc.github.io/kagang-news/preview/ · Workflow: [`edition.yml`](../.github/workflows/edition.yml) · Code: [`auto/`](../auto)

| Time | Run | Uses Gemini |
| --- | --- | --- |
| 07:23 | New edition. Archives the day before | Yes |
| 12:08 | Update | Yes |
| 18:38 | Update | Yes |
| 20:22 | Gas, markets, weather and tides only | No |

These are the earliest times. GitHub starts scheduled runs late or skips them, so the workflow asks every 30 minutes. The first run that arrives after a slot builds it, and the others stop within seconds. If several slots were missed, only the latest is built. `state.json` records the last build of each kind under `built`. A build between midnight and 05:00 still belongs to the day before. A full run takes about 10 to 25 minutes.

```mermaid
flowchart TD
  F[49 RSS feeds] --> W[Gemini writes stories<br/>three groups of tabs]
  W --> C[Gemini checks each story<br/>against its own sources]
  C --> N[Code removes unsupported figures<br/>and counts independent sources]
  N --> P[Commons photo search<br/>Gemini chooses and looks]
  O[Open data: weather, warnings,<br/>tides, markets, gas] --> R[Fill the page template]
  P --> R
  R --> S[Commit preview/ and rebuild the site]
```

| File | Purpose |
| --- | --- |
| `auto/config.json` | Feeds, Gemini models, next rate meetings |
| `auto/news.py` | Writing rules and the checks |
| `auto/photos.py` | Photo search, licences and picture check |
| `auto/data.py` | Weather, tides, markets, gas, map locations |
| `auto/render.py`, `auto/template.html` | Page design |
| `auto/build.py` | Runs everything |
| `auto/corrections.json` | Corrections, as `[{"shown": "YYYY-MM-DD", "text": "..."}]` |
| `preview/state.json` | Today's stories, incidents, restaurants, calendar and history |

**Front page order:** impact first, but every 12 hours of age costs a story one impact step. Nothing over a day old leads the paper unless there is no newer story.

**Checks:** the second Gemini pass covers stories, their analysis, the calendar, restaurants and cyber incidents. An incident is marked resolved only when a source says so. Code then compares figures with the sources, in digits and in Chinese numerals such as 三十萬 and 四成.

**Limits:** the free Gemini tier allowed 20 requests a day for each model when tested on 2026-12-23. The builder rotates through seven models and falls back to lighter ones when they are busy. If Gemini writes nothing, the previous page stays online. If one group of tabs fails, the next run retries it.

**Each year:** update `rate_meetings` in `auto/config.json` after every rate decision.

**To switch over:** set `OUT_DIR` to `.` and `base_url` to the site root, commit the whole site instead of `preview/`, then pause the Claude edition schedules and the sync.

## Common tasks

| Task | How |
| --- | --- |
| Build the GitHub edition now | **Actions → Build edition → Run workflow** |
| Add or remove a news feed | Edit `feeds` in `auto/config.json` |
| Run Gemini again | **Actions → Gemini analysis → Run workflow** |
| Replace the Gemini key | Create a new key, update the `GEMINI_API_KEY` secret, then delete the old key in AI Studio |
| Change what Gemini writes | Edit `PROMPT` and `SCHEMA` in `gemini_analysis.py`. Pushing the change starts a run |
| Push without running Gemini | Add `[skip ci]` to the commit message |
| Change the newspaper itself | Change the Claude artifact, not this repository |
| Pause updates | Pause the four edition schedules in Claude. The sync then finds nothing to push |

## When something looks wrong

| Symptom | Likely cause | What to do |
| --- | --- | --- |
| Site shows an old edition | Browser cache, or the site is still building | Refresh, then check **Actions → pages build and deployment** |
| No sync commit | The page did not change, or the sync failed | Compare 最後更新 on the artifact and the site. If they differ, open the sync run in Claude |
| Gemini page is older than the newspaper | The Gemini run is still going or has failed | Check the date line at the top of the page, then the run log |
| Log says `GEMINI_API_KEY is missing` | Secret missing or misnamed | Add it again with the exact name |
| Log says `HTTP 429` | Free quota used up | Wait, or use a paid key |
| Log says `HTTP 503` or timed out | Gemini is busy | Run it again later |
| Log says `Only N stories found` | The page layout changed | Update the `Stories` class in `gemini_analysis.py` |
| A pages build shows **cancelled** | A newer build replaced it | Nothing, if the newer build passed |
