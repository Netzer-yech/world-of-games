# World of Games (WoG)

A collection of small console games in Python, built in phases as the final project of a DevOps course.
Part 2 added a saved score, a score web service and Docker packaging. Part 3 adds a database, a web version of the games, a Jenkins CI/CD pipeline and deployment with Helm.

## Status

Last updated: 01.12.26

- **Part 1 (Foundations):** done, reviewed by the instructor, and all review fixes merged.
- **Part 2 (Scores and Containers):** done. A saved score, a Flask score service, Docker packaging and an end-to-end browser test.
- **Automated tests:** 71 unit tests with pytest, all passing, plus one end-to-end browser test with Playwright.
- **Next:** Part 3 (database, web games, Jenkins, Helm).


## Repo structure

```text
world-of-games/
├── app/                          # The application code
│   ├── MainGame.py               # Console entry point: asks the player's name, prints the welcome, opens the menu
│   ├── Live.py                   # welcome(), get_name(), the game menu with validated input; saves the score after a win
│   ├── GuessGame.py              # Guess Game: guess a secret number from 1 to the difficulty
│   ├── MemoryGame.py             # Memory Game: a number sequence shows for 0.7 seconds, repeat it back
│   ├── CurrencyRouletteGame.py   # Currency Roulette: guess the ILS value of a random USD amount (live API)
│   ├── Score.py                  # The scoring layer: the only code that reads or writes the score file
│   ├── Utils.py                  # Shared settings (score file name and path, error code) and screen_cleaner()
│   └── MainScores.py             # The score web service (Flask): shows the saved score in a browser
├── tests/
│   ├── unit/                     # Unit tests (pytest), one file per game module
│   ├── data/
│   │   └── test_scores.txt       # The test score (100), mounted into the container for the browser test
│   └── e2e.py                    # End-to-end browser test of the score service (Playwright)
├── Dockerfile                    # Builds the score service image
├── docker-compose.yml            # Builds and runs the score service on host port 8777
├── docker-compose.test.yml       # Test-run override: mounts tests/data/test_scores.txt read-only
├── docker-run-command.txt        # Startup explanation and the direct docker run command
├── requirements.txt              # Packages the application needs (requests, flask; pinned)
├── requirements-dev.txt          # Test tools (pytest, playwright), plus everything in requirements.txt
├── pytest.ini                    # pytest settings: where the tests are, and that the code is in app/
├── .dockerignore                 # Files Docker must not copy into the build (venv, git, caches, scores)
├── .gitattributes                # Line endings: LF for all text files
├── .gitignore                    # Files git must not track (venv, caches, secrets, the score file)
└── README.md                     # This file
```

## Components

How the parts connect when everything runs on one PC (Docker changes where the score file is; see Configuration):

```text
 Console                                               Browser
 MainGame.py → Live.py → a game's play(difficulty)        │  GET /
                  │                                       ▼
                  └─ on a win: Score.add_score()     MainScores.py (Flask)
                                  │                       │
                                  ▼                       ▼
                             Scores.txt  ◄──────  Score.read_score()
```

| Component | Responsibility |
|---|---|
| `MainGame.py`, `Live.py` | The console: the player's name, the menu and the difficulty. After a win, `Live.load_game()` calls `Score.add_score()` once and prints the new total, or "Your points were not saved." |
| The three games | `play(difficulty)` returns `True` (won) or `False` (lost), or raises `RoundCancelledError`. The games know nothing about scores. |
| `Score.py` | The scoring layer, and the only code that reads or writes the score. `read_score()` accepts only one non-negative whole number and raises `ScoreError` for a missing, unreadable or corrupt file. `add_score(difficulty)` adds `(difficulty * 3) + 5` points and returns the new total, or `BAD_RETURN_CODE` (-1) if the save failed. |
| `Utils.py` | Shared settings, defined once: the score file's name and path, `BAD_RETURN_CODE`, and `screen_cleaner()`. It imports nothing from the project, so any file can import it. |
| `MainScores.py` | The score web service. `GET /` reads the score again on every request and shows it in `<span id="score">`. Missing or corrupt data shows a red error message with HTTP status 500, never a fake number. |
| `Dockerfile`, `docker-compose.yml` | Package and run only the score service (not the console games) on host port 8777. |
| `tests/unit/` | Unit tests for the game logic. They run offline, with fake input. |
| `tests/e2e.py` | The end-to-end test: a real browser opens the score page and checks that the score is a whole number from 1 to 1000. |


## Dependencies

| What | Version | Needed for |
|---|---|---|
| Python | 3.14 | Running the games and the service without Docker |
| `requests` | 2.34.2 (`requirements.txt`) | Currency Roulette's live exchange rate |
| `flask` | 3.1.3 (`requirements.txt`) | The score web service |
| `pytest` | 9.2.0 (`requirements-dev.txt`) | The unit tests |
| `playwright` + Chromium | 1.65.2 (`requirements-dev.txt`) | The end-to-end browser test (runs on the PC, never in the image) |
| Docker with Compose | Docker Desktop with WSL, or Docker Engine on Linux | Building and running the score service container |

The image installs only `requirements.txt`; test tools stay out of it.


## Configuration

| Setting | Value | Where it is set |
|---|---|---|
| Internal port | 5000 | `INTERNAL_PORT` in `MainScores.py`, `EXPOSE 5000` in the `Dockerfile` |
| Host port | 8777 | `"8777:5000"` in `docker-compose.yml`, or `-p 8777:5000` with `docker run` |
| Score file path | `Scores.txt` in the repo root, unless `WOG_SCORES_FILE_PATH` is set | `SCORES_FILE_PATH` in `Utils.py` |
| `WOG_SCORES_FILE_PATH` | `/Scores.txt` in the container; not set on the PC | `ENV` in the `Dockerfile` (an empty value counts as not set) |
| Image name | `netzeryechezkel/wog-scores:1.0` | `docker-compose.yml` |
| Flask debug mode | Off | `score_server()` in `MainScores.py` |

The default path is built from the location of `Utils.py`, not from the folder a program starts in. So the console and the service read the same file even when they are started from different folders.

### Where the score is stored

| How it runs | The score file it uses | Who writes to it |
|---|---|---|
| Console games: `python app/MainGame.py` | `Scores.txt` in the repo root (gitignored) | Every win. The first win creates it; until then the score is 0. |
| Score service on the PC: `python app/MainScores.py` | The same repo-root `Scores.txt` | Nobody; it only reads. A new console win shows after a page refresh. |
| Score service in Docker: `docker compose up` | `/Scores.txt` inside the container, created in the image with the value 0 | Nobody. Console wins on the PC do not reach the container (Part 3 moves the score to external storage). |
| Isolated test run: with `docker-compose.test.yml` | `tests/data/test_scores.txt` (100), mounted read-only over `/Scores.txt` | Nobody. It is read-only, and the real score is never touched. |

A missing score file means 0 for the console (no win yet), but a red error on the web page (missing data is never shown as a fake 0).


## How to run

Run every command from the repo root, in a Linux or WSL terminal.

### Console games

Needs Python 3.14 and internet access for Currency Roulette. Create the venv once, and activate it in every new terminal.

```bash
git clone https://github.com/Netzer-yech/world-of-games.git
cd world-of-games
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app/MainGame.py
```

### Score service on the PC (no Docker)

With the venv active:

```bash
python app/MainScores.py
```

Open http://localhost:5000. You see "The score is" and the saved score, or a red error if no game was won yet. Flask prints a warning that this is a development server; that is expected for this project. Stop it with Ctrl+C.

### Score service with Docker Compose

Needs Docker. With Docker Desktop on Windows, start it first (PowerShell: `docker desktop start`).

```bash
docker compose up -d --build
```

Open http://localhost:8777. You see "The score is 0" (the starting score inside the image).

```bash
docker compose ps            # STATUS is "Up", PORTS shows 0.0.0.0:8777->5000/tcp
docker compose logs scores   # the server's output, one line per request
docker compose down          # stops and removes the container
```

### Score service with docker run

The same service without Compose (also in `docker-run-command.txt`):

```bash
docker build -t netzeryechezkel/wog-scores:1.0 .
docker run --rm -d -p 8777:5000 --name wog-scores netzeryechezkel/wog-scores:1.0
docker stop wog-scores
```

`--rm` removes the container when it stops.


## Game flow

1. `MainGame.py` asks for the player's name and prints the welcome from `Live.welcome()`.
2. `Live.load_game()` shows the menu and asks for a game (1-3) and a difficulty (1-5). Invalid input gets a message and a new prompt.
3. `load_game()` calls the chosen game's `play(difficulty)`.
4. Every `play()` returns `True` (won) or `False` (lost), and `load_game()` prints the result.
5. After a win, `load_game()` calls `Score.add_score(difficulty)` once and prints the new total. A loss or a cancelled round adds nothing.

What difficulty changes in each game:

| Game | Difficulty controls |
|---|---|
| Guess Game | The secret number is from 1 to the difficulty |
| Memory Game | How many numbers (1-101) the sequence has |
| Currency Roulette | The winning margin: the exact ILS value plus or minus (5 - difficulty) |

If the currency API fails or its answer can't be used, the Currency Roulette round is cancelled: it shows its own message and is not counted as a loss.

Ctrl+C or Ctrl+D at any prompt ends the game with "Goodbye!".

## Conventions and decisions


### Git

- One branch per change, named by type: `feature/...`, `docs/...`, `fix/...`. Merged into `main` through a pull request, then deleted.
- One commit per completed file. Unfinished work that must be saved is committed with a `Work in progress:` prefix


### Code

- Input is read in small, separate functions; the game logic only receives values. This keeps the logic testable.
- Every game's `play(difficulty)` returns `True` or `False`. A round that can't be played raises `RoundCancelledError` instead.
- Comments explain decisions (why), not Python syntax.
- Money uses `Decimal`, rounded to 2 places (`ROUND_HALF_UP`). The winning interval includes both edges.
- The currency rate comes from `https://open.er-api.com/v6/latest/USD` (free, no key), with a 5-second timeout. Any failure returns `None`, and the round is cancelled.
- Packages are installed in a venv, never with `sudo pip`. Versions are pinned in `requirements.txt`.
- The brief's `Screen_cleaner` is named `screen_cleaner()`, following PEP 8's naming for functions.
- `BAD_RETURN_CODE` is -1: it can never be a valid score, while 0 would look like one and hide the error.
- The score is saved to a temporary file first and then swapped in with `os.replace()`, so a failed save never leaves a half-written score file.
- A corrupt score file is never overwritten or reset. The error is reported, and the file stays as it is for a person to check.


## Tests

### Unit tests

The unit tests use pytest and run offline: player input is replaced with a fake, so no typing is needed.

First create and activate the venv as shown in How to run. Then, from the repo root:

```bash
pip install -r requirements-dev.txt
pytest
```

Each file in `tests/unit/` tests one game module, for example `test_guess_game.py` tests `GuessGame.py`.

### End-to-end browser test

`tests/e2e.py` opens the score page in a real browser (headless Chromium), waits for the element with `id="score"`, and checks that its text is a whole number from 1 to 1000. The range is the acceptance condition for this test only, not a limit on real scores.

The brief asks for Selenium. This project uses Playwright instead, with the instructor's approval.

One-time setup, with the venv active:

```bash
pip install -r requirements-dev.txt
playwright install chromium            # downloads the browser into ~/.cache/ms-playwright
playwright install-deps chromium       # installs the Linux libraries the browser needs (asks for your sudo password)
```

Run it against the test data (score 100). The `test -f` check stops the start if the test file is missing; otherwise Docker Desktop would create an empty folder in its place.

```bash
test -f tests/data/test_scores.txt && docker compose -f docker-compose.yml -f docker-compose.test.yml up -d --build
python tests/e2e.py
echo $?                                # 0 = passed
docker compose -f docker-compose.yml -f docker-compose.test.yml down
```

Expected: `PASS: the score is 100`, then `0`.

To test another address, pass it as an argument: `python tests/e2e.py http://localhost:5000`. Without one, the test uses `http://localhost:8777`.

| Exit code | Meaning |
|---|---|
| 0 | Passed: the score is a whole number from 1 to 1000 |
| -1 (shown as 255 on Linux) | Failed: the page did not load, the score element did not appear within 10 seconds, the text is not a whole number, it is out of range, or the test itself crashed. A `FAIL:` line says which. |

Run against the normal service (score 0), the test fails on purpose; that is why the isolated test data exists.


## Known limitations

- If the program stops between writing `Scores.txt.tmp` and swapping it in, the `.tmp` file stays in the repo root (it is gitignored). The real score is unchanged; delete the `.tmp` file by hand.
- The save does not force the data onto the disk, so a power cut right after a win can lose that win.
- Two console games running at the same time can lose a win: both read the same total, and the second save overwrites the first.
- The score inside the Docker container is separate from the console's score file (Part 3 moves the score to external storage).
- The score service runs on Flask's development server, which is not meant for production traffic.
- The browser test runs in Chromium only.


## Future work

- A way to reset the score.
- Running the browser test in other browsers (Firefox, WebKit).
- More unit tests, including the scoring layer and the score service.


## For AI assistants

- This is a learning project: the owner writes all the code by hand. Explain, review and point out mistakes; do not write or edit files.
- Read the Status section first, and do not start work from a later phase.
