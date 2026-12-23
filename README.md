# 加港晨報 (kagang-news)

A daily newspaper page in Traditional Chinese (Cantonese) for readers in Richmond, BC who follow Hong Kong, tech and finance. Claude researches and writes each edition, this repository publishes it, and Gemini adds a second analysis.

| | Link |
| --- | --- |
| Newspaper | https://ivanyeungtc.github.io/kagang-news/ |
| GitHub edition (preview) | https://ivanyeungtc.github.io/kagang-news/preview/ |
| Gemini analysis | https://ivanyeungtc.github.io/kagang-news/gemini.html |
| Original page (updates first) | https://claude.ai/artifact/MyiAZRJHqBfwqpNugmysx6 |

![Front page](docs/images/front-page.jpg)

## How it works

```mermaid
flowchart LR
  A[Claude schedules<br/>research and write] --> B[Claude artifact<br/>加港晨報]
  B -->|sync 08:43, 12:43, 20:43| C[This repo<br/>main branch]
  C --> D[GitHub Pages]
  C -->|index.html changed| E[GitHub Actions<br/>calls Gemini]
  E -->|commits gemini.html| C
```

The Claude artifact is the source. This repository holds a copy, so **edits made here to `index.html`, `worldmap.js`, `archive/` or `img/` can be overwritten by the next sync.**

All times in these documents are Vancouver time, UTC-7.

## Documents

| Document | What it covers |
| --- | --- |
| [Requirements and features](docs/REQUIREMENTS.md) | Every requirement, its status, and what was removed |
| [Workflow](docs/WORKFLOW.md) | Each scheduled job, the Gemini step, setup, and what to do when something fails |
| [Changelog](docs/CHANGELOG.md) | What changed and when |

## Repository layout

| Path | Content | Written by |
| --- | --- | --- |
| `index.html` | Current edition, with its styles and scripts | Sync |
| `worldmap.js` | World map for the cyber tab | Sync |
| `archive/YYYY-MM-DD.html` | Past editions | Sync |
| `img/news/` | Story photos, named by story number | Sync |
| `gemini.html` | Gemini analysis of the current edition | GitHub Actions |
| `.github/workflows/gemini-analysis.yml` | Runs the Gemini step | By hand |
| `.github/scripts/gemini_analysis.py` | Reads the stories, calls Gemini, writes the page | By hand |
| `auto/` | Builds the GitHub edition without Claude | By hand |
| `preview/` | GitHub edition, still being tested | GitHub Actions |
| `docs/`, `README.md` | Documentation | By hand |

## Content and credits

- Summaries and analysis are written by AI. Follow the source links on each story before relying on it.
- Each photo's author and licence are in its caption. Those licences belong to the photographers and are not changed by this repository.
- This repository is public. Never commit API keys, passwords or personal details.
