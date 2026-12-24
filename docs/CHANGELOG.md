# Changelog

Dates are Vancouver time. Entries before 2026-12-22 come from the schedule instructions, not from Git history, so they cover the main changes only.

## 2026-12-23

- Added the GitHub edition as a preview. It collects news, writes with Gemini, checks stories, finds photos and publishes without Claude.
- GitHub did not start the first scheduled run at 07:23, so that edition was started by hand. Added backup start times.
- Newer stories now rise on the front page, and a build after midnight no longer counts as the next day's edition.
- Figures written in Chinese numerals are now checked against the sources.
- Gave the writer and the checker one definition of 高影響, clearer Cantonese examples, and no required 「對你嘅影響」 when there is none.
- Day 1 check: GitHub started the 12:08 build at 13:00 and had not started the evening ones by 21:27. Replaced the backup times with a start attempt every 30 minutes.
- A cyber incident now stays on the map list when its story passes the check. Restored three that were dropped.
- The second check now also covers analysis, calendar, restaurants and incidents.

## 2026-12-22

- Copied the newspaper to this repository: current edition, six archived editions, photos and world map.
- Set up the sync, first daily and then three times a day.
- Turned on GitHub Pages.
- Added the Gemini analysis page and its GitHub Actions workflow. The first run read 51 stories and took about seven minutes because Gemini was busy.
- Shortened Gemini retries so that it moves to another model sooner.
- The first scheduled sync, at 20:45, found no change and made no commit.
- Added this documentation, and `.nojekyll` so that GitHub Pages serves the files as they are.
- Decided that the newspaper will run on GitHub alone, without Claude. The Claude schedules stay on until the GitHub version is ready. This replaces the earlier plan to pause them after 2026-12-24.

## 2026-12-17

- Moved 熱門 from its own tab and the front page to the bottom of each news tab.
- Added swiping between tabs.
- Showed the 更正 box only on days with a correction.
- Restored story photos, which were missing from that morning's edition.
- Recreated the 18:30 evening update after it went missing.

## 2026-12-16

- Changed the morning edition to carry only new stories or real developments.
- Set minimum story counts and source rules for each tab.
- Added licensed story photos.
- Added a gas price reading to the 18:30 update.

## 2026-12-15

- First edition, with tabs, fact-check labels, impact ranking, source tags and detailed analysis.
- Added midday and evening updates, and a separate evening gas price reading.
