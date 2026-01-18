# BestCoastPairings_Parser - Repository Summary

**Last Updated:** January 2026

## Overview

This is a **web scraping toolkit** for extracting tournament data from [BestCoastPairings.com](https://www.bestcoastpairings.com) (BCP), a popular tournament management platform for tabletop wargames (specifically **Age of Sigmar**). The scraped data can be exported to CSV files and optionally loaded into a SQL Server database.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        DATA PIPELINE                                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  1. SCRAPE EVENTS         2. SCRAPE EVENT DATA      3. PARSE & LOAD │
│  ─────────────────        ────────────────────      ─────────────── │
│                                                                      │
│  app_scrapeWebData.py     app_eventWebData.py       ParserUtilities │
│         │                        │                         │        │
│         ▼                        ▼                         ▼        │
│  events_links.csv ──────► app_parseEvent.py      script_parseArmy   │
│                           app_parsePlacings.py   Lists.py           │
│                           app_parseRounds.py            │           │
│                                  │                      ▼           │
│                                  ▼              listParse_units.csv │
│                           event_meta.csv        listParse_factions  │
│                           placingsData.csv             .csv         │
│                           pairingsData.csv                          │
│                                  │                      │           │
│                                  └──────────┬───────────┘           │
│                                             ▼                       │
│                                    app_dropFillSQL.py               │
│                                             │                       │
│                                             ▼                       │
│                                      SQL Server DB                  │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Core Files

### Utility Modules

| File | Purpose |
|------|---------|
| **selenium_utils.py** | Selenium WebDriver helpers: browser creation, login automation, waiting, page navigation |
| **ParserUtilities.py** | Text parsing for army lists from different formats (Warscroll Builder, BattleScribe, AoS App) |

### Application Scripts (Selenium-based scrapers)

| File | Purpose | Input | Output |
|------|---------|-------|--------|
| **app_scrapeWebData.py** | Scrape event list from BCP search | None (uses date range & filters) | `events_links.csv` |
| **app_parseEvent.py** | Scrape event metadata (name, dates, location, owner) | `events_links.csv` | `event_meta.csv` |
| **app_parsePlacings.py** | Scrape tournament placings/standings | `events_links.csv` | `placingsData.csv` |
| **app_parseRounds.py** | Scrape round-by-round pairings | `events_links.csv` | `pairingsData.csv` |
| **app_eventWebData.py** | Scrape army list URLs from events | `events_links.csv` | `event_army_lists_progress.csv` |

### Processing Scripts (No Selenium)

| File | Purpose | Input | Output |
|------|---------|-------|--------|
| **script_parseArmyLists.py** | Parse raw army list text into structured data | `_DONE_event_army_lists_progress.csv` | `listParse_units.csv`, `listParse_factions.csv` |
| **app_parseArmyListText.py** | Same as above (duplicate/variant) | CSV with army lists | Unit/faction CSVs |
| **app_dropFillSQL.py** | Load CSVs into SQL Server | Various CSVs | SQL Server tables |

### Experimental/Legacy Scripts

| File | Purpose |
|------|---------|
| **script_pairings_data.py** | Earlier version of pairings scraper using BeautifulSoup |
| **script_parseEvent.py** | Earlier version of event loader |

---

## Data Flow & How to Use

### Step 1: Scrape Event URLs
```bash
python app_scrapeWebData.py
```
- Opens BCP events page
- Filters by date range (hardcoded: July 2022 - March 2023) and game type (Age of Sigmar)
- Clicks "Load More" repeatedly to get all events
- **Output:** `events_links.csv` - list of event URLs

### Step 2: Scrape Event Metadata
```bash
python app_parseEvent.py
```
- Reads `events_links.csv`
- Visits each event page and extracts: name, start/end dates, location, owner, ticket price
- **Output:** `event_meta.csv`

### Step 3: Scrape Placings
```bash
python app_parsePlacings.py
```
- Reads `events_links.csv`
- Visits each event's placings tab
- Extracts: rank, player name, team name, record, swiss points, margin of victory, battle tactics, etc.
- **Output:** `placingsData.csv` and individual `./armylist/event_{id}_placings.csv` files

### Step 4: Scrape Round Pairings
```bash
python app_parseRounds.py
```
- Reads `events_links.csv`
- For each event, iterates through all rounds
- Extracts: table number, player names, results (Win/Loss/Draw), scores, list IDs
- **Output:** `pairingsData.csv` and individual `./armylist/event_{id}_round{n}.csv` files

### Step 5: Scrape Army Lists
```bash
python app_eventWebData.py
```
- Reads `events_links.csv`
- Visits each event's roster tab
- Scrapes the full text of each player's army list
- **Output:** `event_army_lists_progress.csv`

### Step 6: Parse Army List Text
```bash
python script_parseArmyLists.py
```
- Reads `_DONE_event_army_lists_progress.csv`
- Parses army list text into structured data (units, points, options, spells)
- Supports 3 formats: Warscroll Builder, BattleScribe, AoS Mobile App
- **Output:** `listParse_units.csv`, `listParse_factions.csv`

### Step 7: Load to SQL Server (Optional)
```bash
python app_dropFillSQL.py
```
- Reads CSV files
- Loads them into SQL Server tables
- Requires `config.ini` with database credentials

---

## Configuration Files Required

### settings.ini
```ini
[bcp]
user = your_email@example.com
pw = your_password
```
Used for automated BCP login.

### config.ini
```ini
[output_db]
server = your_server
database = your_database
user = your_user
pwd = your_password
driver = ODBC+Driver+17+for+SQL+Server
```
Used for SQL Server export.

---

## Technical Notes

### Dependencies
- `selenium` >= 4.0 - Browser automation (auto-manages WebDriver)
- `beautifulsoup4` - HTML parsing
- `pandas` - Data manipulation
- `pyodbc` / `sqlalchemy` - SQL Server (optional)

Install with:
```bash
pip install selenium beautifulsoup4 pandas
# Optional for SQL Server:
pip install pyodbc sqlalchemy
```

### Features (2026 Update)
- **Selenium 4 compatible** - Uses modern `find_element(By.*, ...)` syntax
- **Cross-platform** - Works on Windows, macOS, and Linux (auto-detects Edge or Chrome)
- **Auto driver management** - Selenium 4+ handles WebDriver downloads automatically
- **Configurable dates** - Date ranges are easily configurable at the top of scripts
- **Manual login fallback** - If automated login fails, waits for manual login
- **Progress saving** - Saves progress periodically to avoid data loss

### Known Limitations
1. **XPath fragility** - Some XPath selectors may break if the BCP website changes
2. **Login may require manual intervention** - Website structure changes may break automated login
3. **Rate limiting** - Running too fast may trigger BCP rate limits

### Army List Formats Supported
- **Warscroll Builder** - Detected by "Allegiance: " prefix
- **BattleScribe** - Detected by "Created with BattleScribe"
- **AoS Mobile App** - Detected by "Warhammer Age of Sigmar: The App" or "Army Faction:"

---

## Output Data Schema

### placingsData.csv
| Column | Description |
|--------|-------------|
| rank | Tournament placement (1st, 2nd, etc.) |
| playerName | Player name |
| teamName | Team name (if applicable) |
| record_src | Win-Loss-Draw record |
| swissPoints | Swiss pairing points |
| marginOfVictory | Total margin of victory |
| listId | BCP army list ID |

### pairingsData.csv
| Column | Description |
|--------|-------------|
| round | Round number |
| eventId | BCP event ID |
| tableNumber | Table assignment |
| playerName | Player name |
| playerResult | Win/Loss/Draw |
| score | Points scored |
| playerListId | Army list ID |
| pairingId | BCP pairing ID |

### listParse_units.csv
| Column | Description |
|--------|-------------|
| listId | Army list ID |
| type | Unit type (Leaders, Battleline, etc.) |
| name | Unit name |
| points | Point cost |
| unitsCount | Number of models |
| Various options | Spells, enhancements, etc. |
