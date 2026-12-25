# Pocket FM Search 2.0

A Telegram bot that finds **Pocket FM** stories by name and sends a clean card: cover, episodes, language, plays,
rating, author, genre, status and a collapsible summary. Works in groups (and for the owner in private chat),
plus a Mini App library with trending / new / completed / ongoing sections.

## What's new in 2.0
- Pocket FM only (the Pratilipi FM add-on was removed completely, including its saved data).
- **Instant answers** for stories already saved; names that needed the web are remembered for 20 minutes.
- **Deeper search**: Hinglish spelling variants (baazigar/bazigar, sayyan/saiyaan ...), parallel search engines,
  Pocket FM's own search API (`/probe`), a growing local index of shows, optional paid last resort (`/apify`).
- **Suggestion lists** with the language in brackets; a group can show one language first and choose the list size.
- **Queue**: searches from every group are handled one after another, nothing is skipped.
- **Covers**: always the original full-size cover picture (never the tiny blurred copy, a logo or a thumbnail); checked before use. `/fixcovers` repairs covers of stories saved earlier.
- `/trending`, `/new`, `/stats`, `/help`.

## Environment variables (Render)
| Variable | Needed | What for |
|---|---|---|
| `API_ID`, `API_HASH`, `BOT_TOKEN` | yes | Telegram |
| `MONGO_URL`, `DB_NAME` | yes | database |
| `ADMIN` | yes | the owner's Telegram ID |
| `APP_URL` | no | public https address (Render sets `RENDER_EXTERNAL_URL` itself) - needed for the Mini App |
| `SEARCH_WORKERS` | no | searches at the same time (default 4; use 2-3 on a weak server) |
| `RICH_CARDS` | no | `0` = classic cards (can also be switched live with `/richcards`) |
| `SERPER_API_KEY` | no | Google-style search through serper.dev |
| `APIFY_TOKEN`, `APIFY_DAILY_LIMIT` | no | paid last-resort search |

## Commands
Everyone: `/help` `/trending` `/new` `/allstories` `/miniapp`  
Group owner / person who added the bot: `/settings` `/setbutton`  
Bot owner: `/addstory` `/link` `/probe` `/apify` `/index` `/stats` `/fixcovers` `/richcards` `/raw`

## Files
`main.py` starts everything. `plugins/` = Telegram commands and buttons. `utils/` = search, cards, queue, links.
`database/mongo.py` = all database access. `web.py` + `webapp/index.html` = the Mini App.
