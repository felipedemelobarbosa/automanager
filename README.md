<div align="center">
  <a href="README.md">English</a> | 
  <a href="README.pt-br.md">Português</a> | 
  <a href="README.es.md">Español</a>
</div>

# AutoManager

A simple motorsport management game with a Windows 9x-style interface (Python + Tkinter).

## Features

### Game modes
- **Single player**: one series or several at once (found by year or chosen by hand). Pick an existing team or
  create your own (name, country, colours, random budget of 0.7–1.2 × the series average). You can run **one team
  per series** and switch focus on the main screen.
- **Multiplayer (file-based)**: a commissioner and several players, one week per turn (see below).
- **Team principal career** (optional, on by default): each season the board sets a target position; your
  reputation (0–100) rises and falls with results and titles. From week 40 there is a transfer window with open
  jobs, offers and applications; two bad seasons in a row get you fired (with a job offer in a lower series).
- Each new game has its own random seed, so careers and seasons differ from game to game. Time passes one week at
  a time (**Continue**), 52 weeks per season, with the current week and a timeline of races and tests on the main
  screen.

### Race weekend
- Play your team's events live (the other series are simulated in the background), or simulate the whole event.
  You can save in the middle of an event and continue exactly where you stopped.
- **Sessions**: free practice, qualifying in many formats (timed or by laps, with or without knockout, several
  parts, split groups, single lap, qualifying race, grid by championship – normal or reversed, combined stages,
  optional reversed race grid) and the race (laps with a time limit).
- **Lap model**: car (aero/chassis, engine), driver rating weighted by track characteristics, setup, tyres, fuel,
  orders, track rubbering, learning, fatigue, weekend form, damage and success ballast. Rain widens the gap between
  good and bad drivers/cars.
- **Setup** per component (aero, gearbox, suspension, brakes) with driver feedback (accuracy depends on the
  driver's setup skill), a setup rating and a hidden per-event shift; the engineer can set it for you.
- **Orders** (aggression, engine use, car use), automatic strategy on/off and call to the pits in every session to
  change setup and tyres.
- **Tyres**: 7 compounds with pace, degradation, warm-up, life and cliff; strategies from 0 to 3 stops, AI teams
  pick varied plans near the optimum. Optional rules: mandatory stop, refuelling, no tyre changes, two dry
  compounds, available compounds.
- **Racing**: dirty air, overtaking driven by track layout and pace, blue flags, persistent damage and repairs,
  safety car / VSC, engine wear with quota and grid penalties, red flags, big crashes, rain-stopped ovals.
- **Ovals**: superspeedway drafting/pack racing, intermediate and short ovals, cautions, the "Big One", rolling
  starts and double-file restarts.
- **Weather**: dry, light rain, heavy rain – stable but changing during the sessions, by the track's rain chance.
- **Collective tests**: simulated or played on the event screen, with results in the news and in History.

### Team management
- **Drivers market**: offers (salary per race, duration, main or test driver, now or next season), answered the
  following week and competing with AI offers. The driver's asking salary is hidden (only an estimated range is
  shown). Buy out drivers under contract (release fee), release your own, promote the test driver, sign
  stand-ins for injured drivers. Drivers move between series by tier.
- **Contracts** by seasons or by races (drivers, chassis, engines, sponsors), including race-sharing drivers with
  a list of rounds. Contract totals are shown as you type.
- **Chassis and engines**: build your own (when the series allows) or buy from suppliers or other teams,
  exclusive engine deals, mid-season changes with a release fee, optional price negotiation. Teams that sell
  parts earn what their customers pay. Supplier parts evolve every year, with new models now and then.
- **Development**: this season's car (points apply immediately) and next season's car (keep the current one with
  a loss, or start a new project from scratch).
- **Facilities** improve with paid works and need yearly maintenance, or they wear out; they affect development.
- **Sponsors** look for teams by car, drivers and results; offers in Market > Sponsors. Prices per car.
- **Finances**: season forecast, prize money per car, TV money by championship position, inflation, loans with
  interest and early repayment. Bankruptcy ends the game (AI teams leave the series).

### The world around you
- **Driver careers**: skills follow an age curve up to a peak and decline afterwards; retirements (and the odd
  comeback), new drivers from the database, from lower tiers or fictional ones; age limits and preference for
  young drivers in feeder series.
- **Injuries and deaths** in big crashes (small chances, set per series).
- **Regulation changes** announced mid-season: major changes (chassis, engine or both), development freezes or
  limits, changes in the importance of the car.
- Track lap times improve over the years; teams and sponsors close and appear, races enter and leave the calendar.
- **AI teams** plan budgets, develop, hire drivers, choose parts, take loans and promote reserves.
- **News** for results, champions, transfers, regulations and your team's alerts.
- **History**: current season of every series, previous seasons, collective tests, regulations and an all-time
  hall of fame (titles, wins, podiums).
- **Export to HTML**: a small static website (standings, calendar, results, teams, drivers, your finances, news)
  that opens in any browser.

### Database and editor
- Every series is a JSON file under `database/<year>/` – the rules are flexible (points, tyres, pit stops,
  event format, weather, development, economy, regulations...). Full guide: [docs/GUIA_DATABASE.md](docs/GUIA_DATABASE.md);
  field reference: [docs/DATABASE.md](docs/DATABASE.md).
- **Editor** with explained forms, search and filters, name references, automatic IDs, per-field validation and
  an advanced tree view; new file, duplicate to another year.
- **Wikipedia importer** for a season page (teams, drivers, chassis, engines, calendar, points, rounds per
  driver), tested with F1, F2, IndyCar, Formula E and BTCC; attributes estimated from the final standings.
- **Images**: driver photos, team/chassis/engine logos, tracks and flags (from Wikipedia or a local folder);
  team colours throughout the game.
- **Track map**: straights/corners percentages calculated from the circuit map.
- **Countries and flags**, including defunct countries from Wikipedia and countries you create.

## Requirements

- Python 3.10 or later, with Tkinter (included on Windows; on Linux: `sudo apt install python3-tk`)
- Pillow (`pip install pillow`) for images (photos, logos and tracks). The game works without it, but it only
  shows PNG images without resizing, and the editor can't convert Wikipedia photos (which come as JPG)

## How to run

```bash
python main.py               # the game
python evento_prototipo.py   # event screen prototype (separate from the game)
python -m unittest discover tests
```

The Wikipedia importer (Editor > Import from Wikipedia) and the image search need internet access.
The game itself only uses local files.

## Packages (.zip, .dmg, .tar.gz, .deb)

Built on GitHub Actions (`.github/workflows/build.yml`) with PyInstaller, on GitHub's Windows, macOS and Linux
machines:

- Manually: **Actions** tab > **Build** > **Run workflow**. When it finishes, the files are under **Artifacts** on
  the run's page.
- By creating a `v*` tag (e.g. `v0.1` in Releases > Draft a new release): this also publishes a Release with the
  files.

The tests run first; if they fail, nothing is built. The Windows `.zip`, the macOS `.dmg` and the Linux `.tar.gz`
contain an `AutoManager` folder with the program and a `database` folder next to it (on macOS, copy the whole folder,
e.g. to Applications). This is portable mode: the database, saved games, leagues, settings and downloaded images
are all kept in that folder, easy to find and edit. If that folder can't be written to (e.g. Program Files) or has
no `database` folder, and for the `.deb` (installed in `/opt`), they go to the user folder instead (Windows:
`%APPDATA%\AutoManager`; macOS: `~/Library/Application Support/AutoManager`; Linux: `~/.local/share/automanager`).
The database that ships with the game is copied there on first run (on a new version, only the new files). When running from source
(`python main.py`), everything stays in the game folder. The programs are not signed: Windows (SmartScreen) and
macOS (Gatekeeper) show a warning the first time (on macOS: right-click the app > Open). The `.dmg` is for Macs with
Apple silicon (M1 or newer).

## Languages

Portuguese, English and Spanish: choose in the main menu ("Idioma / Language / Idioma"). The choice is saved in
`config.json`. Translations are in `lang/en.json` and `lang/es.json` ({"Portuguese text": "translation"});
messages with values use templates (`"{0} vence o {1}."`). Database names (drivers, teams, tracks) are not
translated; countries, tyres, weather and sessions are.

## Multiplayer (file-based)

One **commissioner** and several **players**; each week is a turn.

1. Commissioner: main menu > *Multiplayer – commissioner* > *Create a new league*: choose the series, register the
   players (name, team, password) and the policy for players who don't send their file (AI plays the turn /
   repeat last orders / block the turn). Saved in `ligas/<name>/` are the commissioner's file
   (`…_comissario.json`, do not share it) and the file for the players (`…_<year>_sNN_liga.json`).
2. Player: *Multiplayer – player* > open the league file > choose your name and enter your password. Make the
   week's decisions as in the single-player game (driver offers, chassis/engine, sponsors, loans,
   development) and, if there is an event, set the *Event plan* (setup, tyres, orders and pit stops per driver,
   for practice, qualifying and race). *Save orders* creates the password-signed file to send to the
   commissioner (you can save again; the last one imported counts).
3. Commissioner: *Import orders...*, *Skip player* if needed, and *Run week*. The league is saved and the new
   file for the players is created in the league folder.

The first time, the game shows a **step-by-step guide** (player and commissioner; later under *Help > Multiplayer guide*), and the player screen has a **Next steps this week** panel (decisions, event plan, orders saved/delivered).

Orders that were altered, or that belong to another league/week or another player, are refused. The order in which
players act in the market is drawn at random each week. Teams without a player are run by the AI.

### Inbox and shared folder

- **Shared folder** (Google Drive, Dropbox, OneDrive, Syncthing...): on the commissioner screen, *League inbox >
  Shared folder...*. Each week the game publishes `liga.json` (the players' version), a copy in `semanas/` and
  `status.json` there. The player opens the `liga.json` in that folder: *Save orders* delivers straight to
  `ordens/<player>.json`, the bottom bar shows the deadline and whether the commissioner received (or refused, with
  the reason) the orders, and the game tells you when the new week is published (it opens without asking for the
  password again). The commissioner imports automatically (every 5 s). The commissioner's file never goes into the
  shared folder.
- **Encrypted orders**: the orders file is encrypted with the player's key (derived from the password); in the
  shared folder, on Discord or by email, other players can only see whose file it is and which week it's for. Only
  the commissioner's game (and the player's own, to keep editing) can open it. Older, unencrypted files are still
  accepted.
- **Run by itself**: when all orders are in and/or at the deadline (the commissioner's game must be open).
- **This week's deadline**, **Import all from a folder...** (with the reason for each refusal) and **Submission history**.

### Discord bot (optional)

`python -m automanager.bot_discord <shared folder> --config bot_discord.json` (requires
`pip install -r requirements-bot.txt` and the token in `DISCORD_TOKEN`). Players send their orders file in the
league channel (or by private message); the bot saves it to the shared folder, posts each new week with the league
file, answers `!status`, `!liga`, `!prazo`, `!ajuda` and reminds whoever is missing before the deadline. With
`pasta_ordens` in the configuration, the bot saves orders to a private folder outside the shared folder (the
commissioner points to the same folder in *Bot's private folder...*). Step by step:
[docs/BOT_DISCORD.md](docs/BOT_DISCORD.md).

## Structure

```
main.py                     game
evento_prototipo.py         event prototype
database/<year>/*.json      series (one per file: <series>_<year>.json)
database/<year>/novos_pilotos_<year>.json   drivers who enter the market that year (optional)
database/nomes.json         names for fictional drivers and sponsors
database/imagens/           driver photos, logos (teams, chassis, engines), tracks and flags (PNG)
lang/                       translations (en, es)
ligas/                      multiplayer leagues (created by the commissioner)
saves/                      saved games
docs/CONTROLE.md            what is already defined, done, assumed or pending
tests/                      automated tests (includes a saved Wikipedia page for the importer)
docs/DATABASE.md            reference for every database field
docs/GUIA_DATABASE.md       database editing guide (editor and every option)
docs/BOT_DISCORD.md         Discord bot step by step
automanager/
  db.py                     database loading, lookup and validation
  state.py                  game state, team creation, save/load
  routines.py               weekly routines (races, finances, new season)
  mercado.py                drivers (tiers), chassis/engines, sponsors
  desenvolvimento.py        this season's / next season's car, AI
  estrutura.py              team facilities (works, maintenance, wear)
  carros.py                 chassis/engine prices and sponsorship per car
  fornecedores.py           yearly evolution of supplier chassis/engines
  regulamento.py            regulation changes over the seasons
  tempo_base.py             track base lap times over the seasons
  campeonato.py             results, standings and history
  carreira.py               skill curve, retirement and new drivers
  saude.py                  injuries and deaths in big crashes
  gerencia.py               team principal career (board, reputation, jobs)
  imagens.py                image loading (database/imagens) and import from a local folder
  cores.py                  team colours
  multiplayer.py            league, passwords, orders files, run week, absence policies
  caixa_liga.py             multiplayer shared folder and commissioner inbox
  calendario_liga.py        next season's calendar set by the commissioner
  bot_discord.py            optional Discord bot for the league
  acoes.py                  management actions (recorded in the player's orders file)
  exportar_html.py          export the game to a static HTML website
  i18n.py                   languages (translation of everything the interface shows)
  paises.py                 country names (English/Portuguese) and flags
  economia.py               AI budget, loans and bankruptcy
  contratos.py              contracts by seasons or by races
  util.py                   paths, money and time formatting
  editor/                   Wikipedia importer (season, images, track map, countries)
  ratings.py                driver/chassis/engine ratings from the weighting matrix
  event/                    event simulation (weather, lap model, sessions, event plans, save)
  ui/                       screens (Win9x theme, menu, new game, management, event, market,
                            development, finances, history, career, editor, countries, track map,
                            multiplayer, league calendar, HTML export)
tools/gerar_db_exemplo.py   generates the fictional sample series
tools/analise_*.py          analyses: attributes in a race, seasons, careers
packaging/build_deb.sh      Linux .deb package (used by the build)
.github/workflows/build.yml tests + installers (Windows, macOS, Linux)
requirements-bot.txt        dependencies of the Discord bot
```

The two sample series (Fórmula Alfa and Fórmula Beta) are fictional and have different rules:
own chassis × bought chassis, test drivers, refuelling, event format.
They are there to test how flexible the structure is.
