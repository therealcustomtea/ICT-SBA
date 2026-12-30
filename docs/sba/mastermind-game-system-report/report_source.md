# 1   Problem definition

Mastermind is a deductive code-breaking game. A Code Maker selects a hidden ordered sequence of colour identifiers and a Code Breaker submits guesses. After each valid guess, the system returns black feedback pegs for correct colours in correct positions and white feedback pegs for correct colours in wrong positions. The computational challenge is not simply comparing two lists: duplicate colours must be counted once, invalid data must never alter the game, terminal states must stop accepting guesses, and the final result must be saved reliably.

Release 1.2.0 implements these rules through a Python command-line interface (CLI) with offline play and the account-backed workflows available in the graphical product. The terminal application is intentionally understandable as an SBA program, but it is not a disposable prototype. It imports the same `mastermind_core` package as the production web API. This makes the CLI a compact demonstration of decomposition, selection, iteration, validation, structured data, file handling, testing, and defensive programming.

[[FIGURE:architecture.png|Figure 1. The terminal, shared rule engine and two storage paths.]]

## Scope of the assessment

The assessed program is the Python game inside the revised source archive. A player can complete a match, review the board and export results without installing a database. The desktop application and account service illustrate how the same rules work when two devices share a game. The report distinguishes these environments whenever they store data or award points differently.

# 1.1   Players and their needs

The physical Mastermind board uses coloured pegs and small feedback pegs. Converting it into a CLI requires a stable text representation. The read-only COLOUR_NAMES mapping defines the palette order. R, B, G, Y and W stand for red, blue, green, yellow and white. K, O, P, C and M add black, orange, purple, cyan and magenta. On compatible terminals, ANSI styling adds colour. The letters still identify each peg in plain text. A user may enter a compact code such as `RBGY` or a separated form such as `R B G Y`, `R,B,G,Y`, or `R-B-G-Y`. All valid forms become the same immutable tuple.

The first implementation boundary is between interaction and rules. `mastermind_cli.app` owns prompts, menus, and display. `mastermind_core` owns configuration invariants, code validation, feedback, state transitions, secret generation, and scoring. `mastermind_cli.storage` owns local CSV persistence. This separation reduces coupling: a change in terminal wording does not change the scoring formula, while a correction to feedback automatically benefits both the CLI and API.

The project is also designed for realistic failure. A user can mistype a menu option, submit a malformed guess, interrupt the program, provide a damaged CSV file, or export to an unavailable location. The CLI converts these conditions into clear messages and returns to a safe state rather than presenting an unhandled traceback.

## Tasks that determine the design

**Table 2. Player tasks and observable outcomes**

| Player | Task | Observable outcome |
| --- | --- | --- |
| First-time player | Read the rules and start Easy | No account or setup file is required. |
| Returning player | Compare successful runs | Only wins receive a rank. Losses remain in history. |
| Two players | Set and solve one secret on a shared device | A warning appears before visible secret entry. |
| Player using plain text | Distinguish exact and misplaced pegs | Labels, counts and letter codes survive loss of colour. |
| Assessor | Reproduce a reported result | A recorded input sequence leads to the same board and score. |

These are design scenarios. They describe what a person should be able to do. The observations in Chapter 6 come from controlled runs and the supplied review, which do not measure how quickly an unfamiliar player learns the game.

# 1.2   Objectives and scope

The application must let a player finish and review a game using only a keyboard. The implementation has the following objectives.

- Provide eight choices, including recent matches, offline daily practice and online play.
- Offer Easy, Normal, Hard, Expert, and Custom configurations.
- Allow a human Code Maker in local Custom games. Warn before visible entry if hidden input is unavailable.
- Normalize readable input formats and reject invalid guesses without consuming an attempt.
- Calculate duplicate-safe black and white feedback.
- Display a colour-assisted, letter-labelled attempt history and attempts remaining after every accepted guess.
- Handle win, loss, abandonment, end-of-input, and keyboard interruption safely.
- Calculate a reproducible, versioned score.
- Create, append, validate, sort and export UTF-8 CSV records.
- Reuse the canonical rule engine shared by the wider Cipherboard product.
- Support account-backed games and history, daily puzzles, friend challenges, live duels, profiles, rankings, support, and authorized administration through the same API as the GUI.
- Protect sessions, preserve pending guesses across uncertain network responses, and expose language and accessibility preferences in the terminal.

Success is judged by observable behaviour and repeatable verification, not by the amount of code written. Each objective is traced to implementation and tests later in this report.

## Boundaries of the submission

The local application takes responsibility for rule enforcement and the integrity of the file it writes. It cannot stop an owner from editing that file. Official results belong to the service, where accounts and sessions can be checked. A player who wants to practise the same daily puzzle again should use option 8. A player seeking an official position must use option 6 and the online workflow.

**Table 3. Scope of the three evaluation environments**

| Choice | Included | Excluded |
| --- | --- | --- |
| Local submission | Single device, UTF-8 history and repeatable local challenge | Verified identity or remote synchronisation |
| Online client | Authenticated requests, replay and account history | Awarding scores from an uploaded local file |
| Evaluation | Automated tests and recorded review | Claims about a wider population of users |

# 1.3   Requirements and acceptance criteria

The minimum viable system is a menu-driven Python program that generates a legal secret, accepts guesses, returns correct feedback, ends at the right time, and stores results. The delivered system exceeds this baseline through custom constraints, pass-and-play, a warning before visible secret entry, immutable domain objects, versioned scoring, formula-injection protection, atomic exports, malformed-row recovery, automated regression tests, and cross-platform installers.

**Table 4. Minimum requirements and release evidence**

| Requirement | Minimum expectation | Delivered evidence |
|---|---|---|
| Gameplay | One working game loop | Presets, Custom, computer/human Code Maker |
| Validation | Reject wrong length | Empty, separator, palette, duplicate, and boundary checks |
| Feedback | Black and white counts | Linear duplicate-safe `Counter` algorithm |
| Persistence | Save a score | UTF-8 append, sorted read, safe atomic export |
| Reliability | Normal exit | `quit`, EOF, interrupt, disk and malformed-file handling |
| Online workflows | Account and multiplayer access | Shared API sessions, daily/friend challenges, duels, profile, support and admin menus |
| Quality | Automated checks | 177 tests passed in CI with 300/300 core lines and 74/74 branches covered |

## What counts as a failure

An invalid guess that consumes one turn is a failure even when the following guess wins. A malformed source file that silently replaces a valid export with an empty file is also a failure. The checks therefore inspect state before and after each action. A success message alone would miss both defects.

Development moved from requirements and design to implementation, testing and review. Rule and network failures prompted corrections. Section 7 records the safeguards. Appendix 9.1 shows the planned sequence.

# 1.4   Measuring success

Each criterion has a specific observation and an evidence source. R1 to R8 refer to a fixed version of the application. Later chapters use these identifiers to distinguish the behaviour that was checked from the design intention.

**Table 5. Acceptance criteria and where to check them**

| ID | Exercise | Pass condition | Evidence |
| --- | --- | --- | --- |
| R1 | Run the extracted launcher from outside its folder | Exit normally with standard-library imports | Launch matrix, §6.2 |
| R2 | Submit an incorrect length | No new attempt and same remaining count | Terminal run, §3.3 |
| R3 | Compare repeated colours | Exact and misplaced counts agree with an independent method | Pair enumeration, §6.5 |
| R4 | Solve on the final turn | Record a win and award the last turn | State decision, §4.9 |
| R5 | Save one win, loss and quit | Show one rank and three history rows | Results, §6.6 |
| R6 | Export with an unreadable source | Preserve the previous target | File tests, §6.7 |
| R7 | Enter a secret without hidden input | Warn before accepting visible text | Hand-off, §7.3 |
| R8 | Compare timed and ordinary games | Apply a bonus only to a local daily win | Scores, §4.6 |

## Reading the results

R1 and R2 are directly visible in a short demonstration. R3 needs a broader check because a single repeated colour can hide an error. R6 requires a temporary directory so that a negative test cannot damage a real score file. R7 covers the warning. Privacy in a particular classroom still depends on the device and the players.

# 1.5   Alternative solutions

## A concrete comparison

Three approaches can display a board and count pegs. The decisive question is which one lets an assessor inspect the logic, run a match from an extracted folder and repeat a failure with known inputs.

**Table 6. Design alternatives for a school demonstration**

| Approach | Advantages | Cost for this task |
| --- | --- | --- |
| Spreadsheet formulas | Cells make small examples easy to audit. | Hidden secrets and removal of exact matches require careful separation of cells and permissions. |
| Browser-only application | A graphical board can show the full game and accept touch input. | A build toolchain and server add setup work to an offline demonstration. |
| Python terminal and shared rules | Plain-text transcripts can be compared automatically. The local path needs only Python. | Terminal colour, fonts and hidden input vary between devices. |

## Decision

Keep the engine independent of the display. For the same four letters, a GUI click sequence and a keyboard entry can end in the same tuple. A test can exercise that tuple without rendering a page. The cost is a translation layer at each boundary. For example, the terminal must distinguish a malformed separator from a disabled colour before asking for a replacement guess.

## When the decision would change

For a touch-only classroom, a graphical board with larger targets would take priority. For supervised competitions, service-side verification would be essential. In a short offline assessment, starting from the archive and observing the algorithm directly are more useful.

# 2   System analysis

System analysis identifies the technologies, interaction model, operating assumptions, and boundaries that shape the solution. The offline CLI requires no network or database. Online mode requires the existing FastAPI service, MongoDB replica set, and Redis. Published privacy and terms text also requires the web service. The terminal is a second client of those services, so account records and server permissions remain consistent with the GUI. Browser installation, touch gestures, and page animation are presentation features. Terminal interaction uses keyboard menus and static text.

## Language and runtime

The development environment pins Python 3.13.14. Python suits the task because its sequence operations, dataclasses, enums, standard-library CSV support, `Counter`, and testing ecosystem express the problem directly. Type annotations improve readability and allow mypy to detect mismatched values before execution. The project uses `StrEnum`, `slots=True`, union types, and `zip(..., strict=True)`.

The language choice also supports safe standard-library components. `secrets.SystemRandom` supplies operating-system randomness for normal secret generation. On supported terminals, getpass hides the local Code Maker’s input. `csv.DictReader` and `DictWriter` preserve an explicit schema. `tempfile.mkstemp` and `os.replace` support atomic export. The program does not use `eval`, shell interpolation, or a custom CSV parser.

**Table 7. Language features used by the game**

| Language feature | Application in this system | Benefit |
|---|---|---|
| Frozen dataclasses | Game configuration, state, attempts, score | Prevent accidental mutation |
| Enums | Mode, status, Code Maker, visibility | Prevent spelling-dependent states |
| Tuples | Palette, secret, guess, attempt history | Stable ordered values |
| Exceptions | Stable `DomainError` codes and messages | Separates invalid data from control flow |
| Protocol | Injectable random source | Secure production behaviour and deterministic tests |

## Portability

The submission is tested with three versions of Python. The repository pins development tools separately from the runtime needed for local play. This distinction matters when a machine has Python but no package installer or network access.

# 2.1   Development and execution environments

The program is editor-independent. Development can be completed in Visual Studio Code, PyCharm, or another Python-capable IDE because the repository defines its environment in `pyproject.toml`, `.python-version`, and `uv.lock`. `uv sync --frozen --all-extras` installs the exact development dependencies. `uv run` executes commands inside the project environment.

Useful IDE features include type-aware navigation, test discovery, breakpoint debugging, and integrated terminals. However, the authoritative checks are command-line commands that also run in GitHub Actions: Ruff formatting and linting, mypy strict type checking, pytest, and branch coverage. This prevents a local IDE setting from becoming an undocumented requirement.

## How the files reach the user

**Table 8. Choosing the appropriate download**

| Package | Use | Dependencies |
| --- | --- | --- |
| Revised SBA source ZIP | Run the launcher from the extracted directory | Python 3.12 to 3.14 for offline play |
| Repository archive | Inspect source, documentation and tests | Project environment for the full suite |
| Desktop ZIP | Install a graphical and terminal client | Platform launcher and Docker Desktop for services |
| Master ZIP | Collect the two installers, evidence and source | Extract the inner archive for the chosen workflow |

## Development commands

From the repository root, install the locked environment and launch the CLI:

```console
uv sync --frozen --all-extras
uv run python -m mastermind_cli
```

To verify the implementation:

```console
uv run pytest -q
uv run ruff check packages/mastermind_core apps/cli tests/core tests/cli
uv run mypy packages/mastermind_core apps/cli
```

The complete service tests require a MongoDB replica set and Redis. The commands above assume that those services and test settings are available. Section 6.2 gives the smaller test path that runs inside the school submission.

# 2.2   Keyboard navigation

The eight numbered choices keep the first five actions in their familiar positions. Choosing 9 exercises the error path. The controller gives the legal range and displays the menu again. Choosing 3 then displays the rules. The player can recover without restarting the program.

[[FIGURE:terminal_menu.png|Figure 2. The extracted launcher responds to an invalid menu choice.]]

## Reading the capture

The last two lines show the supplied value and the response. The evidence panels in this report render captured text with scripted inputs inserted beside their prompts. Repeated menus and hand-off blank lines are omitted where indicated. The example names identify test records, not participants.

Options 2 and 7 answer different questions. A win earns a position on a board, whereas a loss still affects the win rate. Options 6 and 8 also need different labels because replaying a practice puzzle is allowed.

# 2.3   Accessible terminal output

The CLI accepts an output function. The default is print. Tests can collect messages in a list. Validation errors appear at the prompt. The display calculates padding from the plain guess before adding ANSI styles, so the Black and White columns stay aligned.

The terminal checks NO_COLOR and TERM=dumb first. Either disables ANSI colour. Otherwise, a non-empty FORCE_COLOR value other than 0 or false can enable it even for a redirected stream. Without an override, the program checks whether the output stream is a terminal.

The controller prints the colour key before guessing. Human Custom games also show it before secret entry. Warnings can appear during the hand-off, when the score file contains malformed records or when a save or export fails.

## Redundant cues

**Table 9. Reading the board without colour**

| Information | Visual cue | Plain-text alternative |
| --- | --- | --- |
| Enabled palette | Coloured peg | Identifier and full name, for example R Red |
| Correct colour and position | Filled circle | Black count and asterisk fallback |
| Correct colour elsewhere | Open circle | White count and lowercase o fallback |
| No matching peg | Empty feedback group | Two zero counts and a dash |
| Remaining turns | Board summary | Explicit count with singular or plural label |

## Limits of the interface

When the selected output encoding cannot represent circles, the default print path substitutes ASCII. Narrow windows may still wrap a long palette. A screen reader may repeat the full board after each valid guess. A concise mode that reads only the newest row would merit testing with players who rely on speech output.

# 2.4   Program components

The solution is modularized around dependency direction. `mastermind_cli.app` depends on the public exports of `mastermind_core` and on `CSVScoreStore`. The core never imports the CLI or file system. Within the core, `engine.py` coordinates models, validation, feedback, and scoring. It does not duplicate their logic.

Online interaction is separated into `online.py` and `online_client.py`. The first owns terminal workflows. The second owns HTTP sessions, private state, exports, and WebSocket connections. `localization.py` supplies Traditional Chinese prompts for the offline controller. Both local and online workflows use `terminal.py` for readable pegs. The online controller sends actions to the API rather than duplicating server scoring, database access, or permission decisions.

[[FIGURE:module_graph.png|Figure 3. The controller coordinates local files and network services.]]

## Testing the boundaries

A test supplies a temporary score store, an input function that consumes prepared answers and an output list. The same controller that prints a board in ordinary play now records messages for comparison. This permits a test to check what happens after a rejected guess, including the next prompt. An engine-only test would miss a controller that decremented its own counter.

# 3   Game board and rules

The board lists the accepted guesses in order. Each stored attempt has a number, guess, feedback and submission time. The local display shows counts and symbols but omits the time. Its width follows the configured code length. A maximum attempt count bounds its height. The terminal reads the same attempt tuple as the scoring code, so it has no second record to reconcile.

General parameters define the legal game space. The palette contains 5–10 unique identifiers. Code length is 3–6. Maximum attempts is 1–20. Duplicates may be allowed or forbidden and the Code Maker may be a computer or human. Offline scores stay in CSV and do not enter the server leaderboard. Online mode submits difficulty, visibility, and configuration to the API, which decides ranking eligibility. The terminal cannot award itself a ranked result.

**Table 10. Legal game settings and their types**

| Parameter | Type | Valid values | CLI source |
|---|---|---|---|
| Enabled colours | tuple of strings | 5–10 unique known IDs | preset or custom prompt |
| Code length | integer | 3–6 | preset or custom prompt |
| Maximum attempts | integer | 1–20 | preset or custom prompt |
| Duplicates | Boolean | yes/no | preset or custom prompt |
| Code Maker | enum | computer/human | preset defaults or custom prompt |
| Difficulty label | string | easy/normal/hard/expert/custom | menu selection |

## Invariants

For every accepted row the number of exact matches plus misplaced matches is between zero and the code length. Each accepted guess increases the row count by one. The remaining turns equal the limit minus that count. A rejected guess leaves all three quantities unchanged. A winning row can have zero remaining attempts.

# 3.1   Difficulty and search space

Official settings are stored as `GameConfig` constants in a dictionary keyed by normalized difficulty name. Every preset is constructed through the same `__post_init__` validation used for Custom mode. Custom mode prompts for colour count, code length, maximum attempts, duplicate policy, and human/computer Code Maker. Custom games are marked unranked.

**Table 11. Difficulty settings and ranking eligibility**

| Preset | Colours | Code length | Attempts | Duplicates | Ranked |
|---|---:|---:|---:|---|---|
| Easy | 5 | 4 | 12 | No | Yes |
| Normal | 6 | 4 | 10 | Yes | Yes |
| Hard | 8 | 5 | 8 | Yes | Yes |
| Expert | 10 | 6 | 8 | Yes | Yes |

[[FIGURE:presets_chart.png|Figure 4. Attempts available for each computer preset.]]

Ranked is the preset’s configuration flag. The server checks eligibility separately. Local boards use wins, including Custom wins. Easy has 5 × 4 × 3 × 2 = 120 legal ordered codes. Normal has 6 to the fourth power, or 1,296. Hard has 32,768 and Expert has 1,000,000. More combinations do not directly predict human difficulty because each response eliminates several possibilities. They explain why exhaustive guessing is impractical within eight Expert turns.

# 3.2   Player roles and constraints

The Code Maker fixes a secret before the first guess. The Code Breaker receives only feedback until the game ends. A computer creates the secret for each local preset. Custom mode also permits a second person to supply it. Both paths use the same validation rules. The local controller holds the sequence separately from the board.

Constraints protect both the rules and data integrity. GameConfig checks palette membership and size, length, attempts, the repeat constraint and time-bonus bounds during construction. Guess constraints are enforced before an `AttemptRecord` is created. State constraints reject attempts after a terminal result. Persistence constraints require the full CSV header and parse each row defensively.

The most important gameplay constraint is single-use feedback: one secret peg can contribute to at most one black or white peg. Exact matches must be removed before colour-only matches are counted. Other important constraints include no duplicate palette identifiers, enough colours when repetition is forbidden, a stable score version, and no secret in local score data.

[[FIGURE:validation_flow.png|Figure 5. Validation stops at the first failed check.]]

A configuration with five colours, six positions and no repeats has no legal solution. The controller asks for a shorter length before it constructs the configuration. The engine also enforces the rule when called directly, so a second interface cannot bypass the constraint by omitting a prompt.

# 3.3   Reading a complete game

In this controlled run the secret is RBG, the palette contains five colours, repeats are enabled and the limit is two turns. The tester first enters RR to check whether a short guess spends an attempt.

[[FIGURE:terminal_game.png|Figure 6. A rejected guess followed by a last-turn win.]]

## What the board proves

The second prompt still shows two remaining. RRR earns one black peg because the first red is in place. Neither extra red has a partner. RBG then earns three black pegs. Although no attempts remain, the win condition takes precedence. The score is 100 for the last turn, 150 for the length, 100 for the palette and 100 for repeats.

> A useful regression check reads both the final board and the exported row. A correct screen with a saved loss would still fail R4.

# 3.4   Inputs, processing and outputs

The Input-Process-Output cycle describes the program independently of implementation details. Inputs include menu choices, player name, configuration values, secret entry, guesses, and export path. Processing includes normalization, constraint checking, secure generation, feedback, state transition, scoring, sorting, and file writing. Outputs include rules, validation messages, attempt history, terminal result, high-score table, and CSV export confirmation.

[[FIGURE:ipo_cycle.png|Figure 7. Data needed to process one guess.]]

**Table 12. Input, processing and output for a match**

| Input | Processing | Output |
| --- | --- | --- |
| Player name and difficulty | Default a blank name to Player and validate settings | Colour key, code length, repeat rule and turn limit |
| Human or computer secret | Validate human input or generate a legal tuple | Pass the device or begin guessing |
| Guess | Normalise, validate and count exact and misplaced colours | Full board with numeric counts, symbols and remaining turns |
| Solved code, exhausted attempts or quit | Finish the game and calculate the score | Outcome and one CSV record |

Command inputs are line-oriented strings. `.strip()` removes accidental surrounding spaces, `.casefold()` supports case-insensitive commands, and numeric prompts convert with `int` inside a retry loop. Guess input accepts letters without separators or tokens separated by whitespace, commas, or hyphens. A case-insensitive `quit` command abandons the active game.

Input functions are injected into `MastermindCLI`, which is significant for testability. Production uses `input` and `getpass`. Tests supply deterministic callables. This lets tests check the next prompt as well as the message that came before it.

# 3.5   Match history and scores

The same file supplies three views. High scores rank winning records. History displays the newest 20 readable rows and calculates the win rate across all readable records. Export writes the full set in score order. Applying the winner filter inside the file reader would quietly change the denominator in the history view.

[[FIGURE:board.png|Figure 8. Options 2 and 7 after a win, loss and quit. Repeated menu omitted.]]

**Table 13. Three views of the same saved records**

| View | Test observation | Check |
| --- | --- | --- |
| High scores | Ada ranks first with 450 | A zero-point quit has no rank. |
| Recent matches | Cal, Bea, Ada | Newest first, including unsuccessful games. |
| Win rate | 1 divided by 3 | Rounded to 33.3% for display. |
| Export | Ada, Cal, Bea | Among tied zeros, fewer attempts sort first. |

The display truncates timestamps to minutes. The CSV retains fractions of a second. The identical minute labels in the capture therefore do not imply that the stored timestamps were equal.

# 3.6   File design and ownership

CSV export reads the validated local records, writes them to a temporary file in the destination directory, flushes and synchronizes the file, and then atomically replaces the requested target. If writing fails, the exporter tries to remove the temporary file and leaves the old destination intact. Values beginning with spreadsheet formula markers are prefixed with an apostrophe.

An empty history produces a header-only export. A missing source file counts as empty. A malformed header in an existing file instead stops export. The default target is mastermind_scores.csv.

[[FIGURE:csv_pipeline.png|Figure 9. The append and export paths have different failure behaviour.]]

## File locations

The launcher resolves packages from its own folder. CSVScoreStore resolves the history path separately. By default the checkout and extracted submission use the data directory beneath their own root. An installed Python package defaults to ~/.cipherboard/high_scores.csv. The desktop wrapper uses the installation’s data directory. The MASTERMIND_SCORE_PATH setting overrides this location. The export destination is chosen separately and may be relative to the working directory.

The local score file contains a name and a time, so a shared computer can reveal who played. A nickname is sufficient. Anyone sharing the archive should leave personal results and session files outside it.

# 3.7   CSV data dictionary

The writer produces one header and one record per completed local game, including abandonment. The example is a Normal win in three attempts. Types describe the meaning after conversion. CSV stores their text representations.

**Table 14. All 13 fields in storage order**

| CSV column in file order | Type | Example from a Normal win |
| --- | --- | --- |
| timestamp | UTC ISO 8601 text | 2026-12-30T09:00:00+00:00 |
| player_name | Escaped text | Ada |
| mode | Text | solo |
| difficulty | Text | normal |
| code_maker | Text | computer |
| number_of_colours | Integer | 6 |
| code_length | Integer | 4 |
| duplicates_allowed | Boolean text | True |
| attempts_used | Integer | 3 |
| maximum_attempts | Integer | 10 |
| score | Integer | 1220 |
| scoring_version | Text | score_v1 |
| result | Text | won |

## Validation on read

The reader requires all 13 column names and rejects rows with missing fields. It converts five fields to integers and accepts true or false regardless of case. The result must be won, lost or abandoned. Extra columns are tolerated. The reader skips invalid rows with warnings, but it does not recompute scores, check every range or parse timestamps as dates.

Neither the secret nor the full sequence of guesses belongs in this file. Attempts used is sufficient to rank a record. A replay feature would need a separate design and a decision about how long to keep the extra information.

# 3.8   Choosing a storage model

The program has two persistence problems. A single player needs a small, inspectable record of local results. A service needs shared identity, ownership checks and concurrent updates. Treating a local CSV as an official ledger would give clients control over their own rank.

**Table 15. Storage alternatives for local and shared records**

| Format | Strongest use | Cost |
| --- | --- | --- |
| CSV | Small summaries, spreadsheet export, simple inspection | Weak typing and no built-in transaction across several writers |
| JSON | Nested attempts and replay metadata | Rewriting a growing array makes a single append expensive. |
| SQLite | Indexed local history and transactions | Requires a schema and migration plan. Users need an export tool. |
| Service database | Shared account games and ownership | Requires service availability and administration. |

## A repeatable migration test

If a future release moves to SQLite, import the three-row fixture from section 3.5. Check the stored score of 450, the two zero outcomes, the order of both views and the win rate. Run the import twice and make sure that records do not double. Existing files lack a unique match identifier, so the migration should keep a source-file import record instead of dropping visually similar games.

## Current decision

Keep a local append-only history for this release. A full rewrite belongs to the export path. Before adopting a different store, measure how long the scores screen takes to open on representative devices and establish a size at which a change would help.

# 4   Program design

Program design translates the analysis into components, flows, and data contracts before implementation details are considered. The design uses a controller (`MastermindCLI`), a shared rules package (`mastermind_core`), and a local repository adapter (`CSVScoreStore`).

[[FIGURE:cli_flow.png|Figure 10. Actions available from the main loop. Option 5 exits.]]

## Session boundaries

Selecting a local game invokes play_game. On return the controller displays the main menu again. Typing quit at the guess prompt abandons only that match. End-of-input or a keyboard interrupt exits the session without appending a result for an unfinished game. Exit at the main menu returns status zero. In a fresh session the number of turns comes from the new configuration, even if a previous game ended with none remaining.

The CLI does not provide an undo command for accepted guesses. This is a deliberate integrity rule: feedback changes the player's knowledge, so removing an attempt would allow trial information without cost. The immutable attempt tuple also makes silent deletion unnatural.

Before submission, the player can correct terminal text normally. Invalid submissions are not accepted and therefore do not need undo. Abandonment is explicit and produces zero score. A future practice-only undo could be implemented by creating a new state marked unranked, but it must never alter official results.

# 4.1   Normalising keyboard input

The same guess can arrive as compact letters, separated text or an existing token sequence. Normalisation gives each representation one form. Validation then asks whether that form is legal for this game.

[[FIGURE:normalize.png|Figure 11. String input follows either the compact or delimited path.]]

## Pseudocode

```
trim outer whitespace and reject blank or reserved input
reject leading, trailing or adjacent comma or hyphen delimiters
if compact letters then take one character per token
otherwise split at whitespace, commas or hyphens
uppercase tokens and return a tuple
```

**Table 16. Trace of a mixed-separator guess**

| Normalisation step | Value | Decision |
| --- | --- | --- |
| Read | `"  r, b-g y  "` | String branch |
| Strip | `"r, b-g y"` | Nonempty and no quit request |
| Separator check | One comma, one hyphen, spaces | No missing field |
| Split | `["r", "b", "g", "y"]` | Delimited branch |
| Uppercase | `("R", "B", "G", "Y")` | Same result as `rbgy` |
| Validate for Normal | Four enabled pegs | Valid for submission |

The sequence branch trims each supplied token and rejects empty elements. A scan of an input with m characters requires work proportional to m for ordinary input. The code tests adjacent separators before splitting so that a missing field cannot disappear.

# 4.2   Rejecting invalid guesses

Validation is designed as a retryable boundary, not a reason for the program to terminate. `_number` loops until an integer falls within the permitted range. `_yes_no` accepts `y`, `yes`, `n`, or `no` after stripping and case folding. A human secret loops until it passes the same code validator used for guesses.

Guess validation is deliberately completed before feedback or attempt construction. This guarantees that malformed separators, wrong length, unknown colours, or prohibited duplicates cannot consume an attempt. Stable error codes make the same rule usable through API boundaries, while the CLI displays concise messages.

[[FIGURE:code_validation.png|Figure 12. The validation order determines which error appears first.]]

**Table 17. The first validation decision for each input**

| Guess | Settings | First result |
| --- | --- | --- |
| R,B,,Y | Easy | Malformed separator before length check |
| RBG | Normal | Wrong length |
| RBGK | Easy | K is outside the five enabled colours. |
| RRGY | Easy | Repeated R is forbidden. |
| RRGY | Normal | Four enabled positions with repeats allowed. |

The controller treats quit as a command at the guess prompt. Other failures return to the prompt without storing an attempt. An interface that removes all punctuation first would incorrectly accept some missing tokens.

# 4.3   Matching duplicate colours

Compare RRGB with RBRR. Three guessed reds compete for two secret reds. Removing exact matches first prevents a red from earning both types of feedback.

[[FIGURE:matching.png|Figure 13. One step of the position scan and the final count.]]

## Pseudocode

```
for each pair in matching positions
    if equal then increase black
    else count each unmatched colour on its own side
white = sum of smaller counts for shared colours
return black and white
```

**Table 18. Position-by-position trace for RRGB and RBRR**

| Position | Pair | Black so far | Unmatched secret | Unmatched guess |
| --- | --- | ---: | --- | --- |
| 1 | R / R | 1 | — | — |
| 2 | R / B | 1 | R | B |
| 3 | G / R | 1 | RG | BR |
| 4 | B / R | 1 | RGB | BRR |

The unmatched sides share one R and one B. The answer is one black and two white. With n positions the scan and count take expected O(n) time and O(n) temporary storage. Section 6.5 checks this result by a different method.

# 4.4   Why a peg cannot score twice

A tempting shortcut counts every guessed letter present in the secret. For RRGB against RBRR that gives four matches, although the third guessed red cannot be matched. The position test alone is correct, but the total has counted one red twice.

[[FIGURE:code_feedback.png|Figure 14. The implementation builds counts only from unmatched positions.]]

## A second way to derive the result

For each colour, the total possible matches equal the smaller of its two frequencies. Sum those minima, then subtract the exact count. For red the smaller count is two. For blue it is one and for green it is zero. Three matches minus one exact match leaves two misplaced. This independent order of operations is useful for testing.

# 4.5   Generating the secret

`generate_secret` accepts a `GameConfig` and optional random-source protocol. With duplicates allowed, it chooses independently for each position. Without duplicates, it samples distinct colours. Production defaults to `secrets.SystemRandom`. Tests inject a seeded generator for repeatability.

A human enters the secret in local Custom mode. The controller validates that input before the hand-off. The engine validates the secret and guess again on each submission.

[[FIGURE:random.png|Figure 15. Ordinary computer games follow one of two sampling rules.]]

## Pseudocode

```
source = supplied test source or SystemRandom
if repeats allowed then choose length times
otherwise sample length distinct colours
return the ordered tuple
```

**Table 19. Examples of generated and entered sequences**

| Branch | Example draws | Result |
| --- | --- | --- |
| Easy, no repeats | R, B, G, Y | RBGY is valid. R cannot be selected twice. |
| Normal, repeats | R, R, G, B | RRGB is valid. The palette stays intact. |
| Human Custom | R, B, G | The same validation rules apply. |

The draws illustrate the two paths. They are not a claim about the next random output. Choosing n pegs builds an n-element result. Sampling can also require a copy of the palette. The maximum palette contains ten entries.

# 4.6   Calculating a score

Ordinary scoring values a saved attempt at 100 points. A win on the final turn still earns one unit. The ordinary version is score_v1. Option 8 starts from this score and records a separate local_daily_v1 breakdown.

[[FIGURE:points.png|Figure 16. The ordinary score is computed before the local daily adjustment.]]

## Pseudocode

```
if result is not won then return zero
turns = 100 × (limit - used + 1)
allowance = 100 if repeats are enabled, otherwise 0
difficulty = 50 × length + 20 × colours + allowance
bonus = max(0, 60 - whole seconds) for option 8, otherwise 0
return turns + difficulty + bonus
```

**Table 20. Ordinary and daily scoring on turn three**

| Normal on turn 3 | Calculation | Points |
| --- | --- | --- |
| Attempts | (10 - 3 + 1) × 100 | 800 |
| Difficulty | 4 × 50 + 6 × 20 + 100 | 420 |
| Ordinary total | 800 + 420 | 1,220 |
| Local daily at 12 s | 1,220 + (60 - 12) | 1,268 |

The calculation uses a fixed number of arithmetic operations. A bonus capped at 60 cannot cancel the 100-point advantage of saving one attempt under the same settings.

# 4.7   Daily practice and fairness

Option 8 copies Normal settings, sets time_bonus_cap to 60 and marks the game unranked. Timing starts at game creation. The controller reads the UTC date once per game. The offline puzzle uses a public seed so that devices can reproduce it. The same date may be played repeatedly. Practice and official competition have separate records.

[[FIGURE:daily.png|Figure 17. Quitting a local daily game produces no time bonus.]]

## Time boundaries

**Table 21. Bonus at the time boundaries**

| Elapsed time | Winning bonus | Reason |
| --- | --- | --- |
| 0.9 seconds | 60 | Whole seconds truncate to zero. |
| 12.8 seconds | 48 | Subtract twelve whole seconds. |
| 59 seconds | 1 | One second remains below the cap. |
| 60 or more | 0 | The result cannot become negative. |
| Any time, loss or quit | 0 | Only a win receives the adjustment. |

A clock that moves backwards is clamped to zero elapsed seconds. This adjustment prevents a negative time from increasing the bonus. The replayable puzzle and editable file are reasons to keep this board separate.

# 4.8   Ranking and tie-breaks

The file reader sorts by negative score, then attempts used, then UTC timestamp text. These illustrative Custom games use five colours, four positions and no repeats. The turn limits in input order are 9, 8, 8, 10, 10 and 6. Each win has 300 difficulty points.

[[FIGURE:sorting.png|Figure 18. Ranked and unranked views share one set of readable records.]]

## Pseudocode

```
sort records by (-score, attempts, timestamp)
keep wins and separate ordinary from daily
enumerate at most 20 per board
```

**Table 22. Ranking six illustrative matches**

| Input row | Result | Sort key | Position after sort | High score rank |
| --- | --- | --- | ---: | ---: |
| Ada | won | (−900, 4, 09:00) | 3 | 3 |
| Bo | won | (−900, 3, 09:20) | 2 | 2 |
| Chi | won | (−900, 3, 09:10) | 1 | 1 |
| Di | abandoned | (0, 0, 09:30) | 5 | — |
| Eva | lost | (0, 10, 09:40) | 6 | — |
| Fan | won | (−800, 2, 09:50) | 4 | 4 |

Chi wins the tie by earlier recording time, not elapsed play time. Bo beats Ada on attempts. Both zero scores count toward the 4/6 win rate of 66.7%. Sorting m rows takes O(m log m) time and O(m) space.

# 4.9   State transitions and the final turn

Creating a game moves it from CREATED to ACTIVE. A valid miss with attempts left creates another active snapshot. That update uses replacement. It does not call transition with an ACTIVE to ACTIVE edge.

[[FIGURE:state_machine.png|Figure 19. Only active games accept a guess.]]

**Table 23. Effects of player actions on state**

| Condition | Action | Next status |
| --- | --- | --- |
| Malformed guess | Reject before appending | Same ACTIVE object |
| Exact guess on last turn | Append and award points | WON |
| Miss on last turn | Append and award zero | LOST |
| Quit | Keep accepted attempts | ABANDONED |
| Server expiry | Close under service rules | EXPIRED |

The order of the two terminal checks protects the last-turn win. Once a game is terminal, a later submission must fail without changing the stored history. The local CLI never offers an expiry command.

# 4.10   Exporting results safely

The destination must differ from the active history file. A missing file counts as empty. An invalid header blocks export. A single invalid row can be skipped with a warning while preserving the remaining records.

[[FIGURE:export.png|Figure 20. The replacement step follows successful writing and synchronisation.]]

## Pseudocode

```
reject a target equal to the active path
read in export mode and create a temporary sibling
write header and escaped rows, flush and synchronise
replace target or clean up on failure
```

**Table 24. File contents at each stage of export**

| Step | Source | Destination |
| --- | --- | --- |
| Start | Three valid rows | Previous export |
| Write | Unchanged | Only the temporary file changes. |
| Success | Unchanged | New three-row export |
| Read failure | Invalid header | Previous export survives. |

Writing the output is linear in the number of rows after sorting. The current reader sorts all records first. A normal export therefore has O(m log m) total time and requires space for the records and a second file.

# 5   Implementation

The rules package validates values and computes new states. The controller handles prompts and output. CSVScoreStore handles file access. Tests can supply input, secret input, output and storage to MastermindCLI. The optional random source belongs to generate_secret, a separate function.

The pure comparison and scoring functions can be exercised directly. Other operations depend on a clock, random source or file. Tests control those inputs when a known result is required.

## Starting the program

The command-line entry point imports the local controller first. The score store uses the path rules in section 3.6. The --online flag bypasses the local menu and loads the service client immediately.

The first visible action is printing `Mastermind Logic Lab`, followed by the menu. Selecting Start performs a second, game-specific initialization: name, configuration, secret, mode, active state, and attempt history. No result file is created merely by launching the program. It is created only when the first terminal result is appended.

[[FIGURE:code_cli_menu.png|Figure 21. The eight menu entries in the current controller.]]

For a local run the launcher adds the two project package directories before importing the entry point. Network code is loaded when needed. A missing online dependency therefore need not prevent a player from finishing an offline match. The controller keeps the score store between matches but constructs a fresh game for each start.

# 5.1   Classes and relationships

The model uses @dataclass(frozen=True, slots=True). Its fields cannot be reassigned in ordinary use, and instances have no per-object attribute dictionary. The game state holds a configuration and a tuple of zero to twenty attempts. Each attempt owns one feedback value. During play the score can be absent. Once the game ends, the CLI uses selected fields to create a separate score record.

[[FIGURE:classes.png|Figure 22. UML class diagram showing selected fields and multiplicities.]]

## Reading the diagram

The arrows show references or dependencies. The diagonal arrow represents conversion by the controller. A GameState does not hold a ScoreRecord. This distinction prevents changes to CSV column names from affecting rule evaluation. A reference to one GameConfig can be shared by successive states because that configuration is immutable.

# 5.2   From an object to a row

The central data structures are frozen dataclasses with slots. Freezing prevents accidental field assignment, and slots prevent unplanned attributes. Tuples preserve order while making palettes, guesses, and histories immutable. Enums restrict status and role fields to known values.

**Table 25. Responsibilities of the game records**

| Structure | Important fields | Responsibility |
|---|---|---|
| `GameConfig` | colours, code_length, max_attempts, duplicates_allowed, code_maker | Defines and validates the legal game space |
| `Feedback` | black, white | Stores two non-negative counts |
| `AttemptRecord` | number, guess, feedback, submitted_at | Represents one accepted guess |
| `ScoreBreakdown` | attempts, difficulty, time, total, version | Makes scoring auditable |
| `GameState` | config, mode, status, attempts, timestamps, score | Holds the full rule-engine state |
| `ScoreRecord` | 13 serializable summary fields | Defines the local persistence schema |

`GameState.attempts_used` and `attempts_remaining` are calculated properties rather than separately stored counters. This eliminates a possible inconsistency between history length and displayed allowance. Likewise, `GameStatus.terminal` derives terminal membership from the enum rather than asking callers to repeat four comparisons.

[[FIGURE:data_model.png|Figure 23. The summary record leaves the sequence of guesses behind.]]

For the run on page 20, the controller saves attempts_used as 2 and result as won. The rejected RR is absent because validation stopped before an AttemptRecord was constructed. The exported record can demonstrate the outcome, but cannot reconstruct the guesses. The transcript supplies that missing evidence.

# 5.3   Configuration and constants

The Python metadata declares v1.2.0 and Python 3.12 through 3.14. Its console commands are mastermind, mastermind-initialize and mastermind-retention. The desktop installer supplies the cipherboard wrapper. The browser application has its own JavaScript build. Online CLI requests use httpx and websockets.

Runtime game configuration is represented by `GameConfig`, not an editable external file. The `__post_init__` method normalizes colours and rejects invalid colour counts, duplicate palette choices, unknown identifiers, illegal lengths, attempt limits, insufficient unique colours, and invalid time-bonus bounds. Presets are therefore executable, validated configuration rather than unverified text.

**Table 26. Configuration sources and checks**

| Configuration concern | File or object | Validation point |
|---|---|---|
| Python/dependencies | `pyproject.toml`, `uv.lock` | `uv sync --frozen` |
| Python commands | pyproject.toml scripts | Compare with installer wrappers |
| Test/lint/type policy | `pyproject.toml` | pytest, Ruff, mypy |
| Game rules | `GameConfig` and presets | dataclass construction |
| Local score location | `CSVScoreStore.path` | parent creation on append/export |

## Scope and lifetime

Module-level constants are used only for stable policy and schema: `COLOUR_IDS`, `RULE_SET_VERSION`, `SCORING_VERSION`, `CSV_FIELDS`, the official preset table, and rule text. Mutable game state is not global. Each `play_game` call keeps its own local `state` and `secret`, so a completed or abandoned game cannot leak attempts into the next session.

The constants serve as single sources of truth. `COLOUR_IDS` controls palette membership, `CSV_FIELDS` controls both append and export order, and version constants identify the rule and score interpretations. This is safer than scattering literal strings or column lists through menu branches.

When settings arrive as text, a non-empty string can be misleading. In Python, applying bool to the string "false" returns true. The model accepts an explicit Boolean or a recognised string and rejects other text. This protects the choice of whether players may repeat colours.

# 5.4   Libraries and design choices

Offline gameplay and CSV handling rely on the Python standard library. Online mode adds the project's pinned HTTP and WebSocket dependencies so it can reuse the existing service contracts.

**Table 27. Runtime and development libraries**

| Library/module | Use | Reason for selection |
|---|---|---|
| `collections.Counter` | Count unmatched colours | Correct linear-time duplicate handling |
| `secrets.SystemRandom` | Generate computer secrets | Operating-system randomness rather than a predictable default PRNG |
| `dataclasses` | Typed immutable records | Compact, inspectable domain models |
| `enum.StrEnum` | Status, mode, role, visibility | Restricted values that serialize clearly |
| `csv` | Read/write local scores | Standards-aware quoting and newline handling |
| `tempfile` and `os` | Safe export and durable flush | Temporary creation, `fsync`, atomic replacement |
| `getpass` | Hide human Code Maker input | Prevent secret echo in normal terminals |
| `pathlib` | Cross-platform paths | Avoid manual path-separator logic |
| `httpx` | HTTP sessions, cookies and protected downloads | Bounded requests without following redirects |
| `websockets` | Live duel client | Synchronous transport with bounded reconnect |
| `pytest` | Automated verification | Fixtures, parameterization, temporary directories, clear failures |

Ruff and mypy are development tools rather than runtime dependencies. Ruff checks style and likely defects. The mypy tool checks the typed contracts. `uv` resolves and runs the environment consistently across macOS, Windows, local development, and CI.

## Why inject dependencies

A normal game needs an unpredictable secret. A regression test needs a repeatable one. Passing an optional random source makes both possible without putting a special test branch in the game loop. In the same way, a temporary store can simulate a file failure without changing how the player launches the game.

A small application could put these choices directly inside the menu. That would shorten the constructor but force tests to control global input, the working folder and the random generator at the same time. Keeping the boundaries explicit makes it possible to isolate a single error.

# 5.5   Committing one turn

The engine first rejects any state other than ACTIVE and validates the secret and guess. It calculates feedback before constructing an attempt. Only after all checks succeed does it extend the tuple. The replacement object records a completion time for a terminal state.

[[FIGURE:code_submit_guess.png|Figure 24. Win takes precedence over attempt exhaustion in submit_guess.]]

**Table 28. Snapshots from the two-turn example**

| Stage | Previous snapshot | New snapshot |
| --- | --- | --- |
| Invalid RR | Zero turns used | No replacement |
| Valid RRR | Zero turns used | Active with one turn left |
| Valid RBG | One turn used | Won with zero left |
| Attempt after win | Completed | GAME_NOT_ACTIVE |

## Why ordering matters

Swapping the two terminal conditions would report a loss on the final correct guess. The test needs both a last-turn win and a last-turn miss. Testing only an early success would leave the ordering error invisible.

# 5.6   Score components and comparisons

A four-turn Normal win earns 1,120 points. Moving from turn three to four reduces the score by exactly 100. The code length, palette and duplicate policy remain fixed. This isolates the effect of an extra turn.

[[FIGURE:scoring_chart.png|Figure 25. Composition of a Normal win on turn four.]]

**Table 29. Comparing wins under different settings**

| Case | Attempt points | Difficulty points | Total |
| --- | --- | --- | --- |
| Easy on turn 1 | 1,200 | 300 | 1,500 |
| Normal on turn 4 | 700 | 420 | 1,120 |
| Hard on turn 8 | 100 | 510 | 610 |
| Expert on turn 8 | 100 | 600 | 700 |
| Unsuccessful game | 0 | 0 | 0 |

A higher score across different settings need not mean a harder puzzle was solved. The ordinary board mixes presets and Custom games. Keeping difficulty visible helps interpretation. A future filter could support like-for-like comparisons.

# 5.7   Saving and reading player names

At terminal state, the CLI prints a status-specific message and score. It constructs `ScoreRecord.now(...)` with UTC timestamp, mode, difficulty, Code Maker, configuration summary, attempts, score version, and result. `CSVScoreStore.append` creates the parent directory, writes a header when needed, sanitizes spreadsheet-formula prefixes, flushes, and calls `fsync`.

The read method checks the header and skips malformed rows with a warning. The export method writes the header and readable records to a temporary file beside the target, synchronises it and calls os.replace. A read error stops export before creating the temporary file. If writing fails, the handler attempts to remove that file and leaves the existing target in place.

[[FIGURE:code_storage.png|Figure 26. Spreadsheet escaping at the write and display boundaries.]]

**Table 30. Player names after a CSV round trip**

| Player types | Stored text | Displayed name |
| --- | --- | --- |
| -Alex | '-Alex | -Alex |
| '=Ada | ''=Ada | '=Ada |
| Ada | Ada | Ada |

The evaluator’s -Alex example displays as -Alex after a save and reload. The reader removes one protective apostrophe where a formula marker follows the leading apostrophes. It preserves genuine punctuation on a round trip through this writer. A file from another program may use different escaping conventions. Inspect imported data in a text viewer before opening it in a spreadsheet.

# 5.8   Online workflows

`OnlineCLI` organizes server-backed actions into numbered submenus. `OnlineClient` performs HTTP requests and refresh-token rotation. `ClientState` stores per-server state. `DuelConnection` handles real-time transport. The CLI uses the same account service and server-side ranking rules as the browser. The online Play menu selects solo, practice or pass-and-play before difficulty. Local play offers a human Code Maker only under Custom.

**Table 31. Online commands and authority**

| GUI workflow | CLI equivalent | Authority and persistence |
|---|---|---|
| Solo, practice, Custom and pass-and-play | Play menu with a secret prompt for pass-and-play | API creates and validates games |
| History and resume | Paginated history. Open by game ID | Owner-only server history |
| Daily puzzle | Official run, resume, practice and daily board | API enforces one official run per UTC day |
| Friend challenge | Create, share code, play, creator results, revoke | Server checks challenge ownership |
| Duel room | Create/join, ready, guess, back, retry, abandon | Server room state and durable events |
| Profile and rankings | Rename, opt in, stats, achievements, filters | API controls public data and personal rank |
| Account | Guest, email upgrade/login, MFA, ZIP export, delete, logout | Existing authentication and recent-login rules |
| Settings and support | Languages, theme, patterns, sound, consent, support | Private preferences and confirmed API actions |
| Administration | Lists, summaries, flags, moderation, audit | Existing administrator grant and MFA required |
| Rules and policies | Rules menu and readable published pages | Web origin supplies current policy text |

## Where results are stored

No account is needed for a local match. Once a player selects an account workflow, the server decides what that session may see and which scores qualify. An offline win cannot be promoted to an official result by copying the CSV into the application folder. Online commands use the server’s records.

# 5.9   Sessions and recovery

**Session handling.** The CLI keeps access tokens in memory and writes the refresh cookie, preferences, pending guesses, and room sequence cursors to a per-server JSON file. On POSIX, the client restricts its state directory to the owner and rejects state files with group or other permissions. A cross-process lock avoids simultaneous refresh rotation. A second player uses a different `--state-dir`. Writes use a temporary file and atomic replacement. Server-generated secrets and MFA setup keys are not saved there.

**Network boundaries.** The client accepts local loopback HTTP. Other HTTP origins require the explicit development override. Redirects are not followed. Email links may use either the configured API origin or the public issuer advertised by that API. The token is submitted only to the configured API. Issuer metadata is used to recognize the callback URL, not to grant authentication. Error text is stripped of terminal control characters before display.

**Reliable mutations.** Before sending a guess, the client saves its idempotency key and body. A lost response leaves that record pending. `retry` sends the same key. A definite rejection clears the pending record so the player can correct the guess. Creation retries also retain their original key. `back` preserves a resumable game. Confirmed `abandon` ends it. Local CSV scores and server rankings remain separate records.

## What to do when a response is missing

**Table 32. Selecting a response to a network interruption**

| Event | What the client knows | Recovery |
| --- | --- | --- |
| Connection lost after sending | The server may already have accepted the guess. | Retain the pending action and its key. |
| Retry accepted | The server can identify the original action. | Apply the returned state once. |
| Invalid guess rejected | The player must correct the input. | Clear the pending value and allow a new guess. |
| Player returns to menu | A live match may remain. | Resume before creating a replacement. |

A retry and a corrected guess have different meanings. Reusing a key for a different guess could hide a legitimate new move. Generating a fresh key for an uncertain retry could charge the same turn twice.

# 5.10   Live rooms and privacy

**Real-time rooms.** A short-lived one-use ticket authorizes the WebSocket. While the main thread waits for input, the receiver thread processes events and sends a heartbeat about every ten seconds. On reconnect, a fresh ticket and last durable sequence request replay. Opponent guesses remain private until the server permits disclosure. A snapshot resets the failure counter. Four consecutive failures stop automatic retries. Closing the room signals the receiver and closes the socket.

**Accessibility.** The online settings menu offers English and Traditional Chinese, themes, patterns, high contrast and a terminal bell. These preferences also apply when launching local play from that menu. Analytics are disabled by default and only send allowlisted, consented event properties without guesses or secrets.

## Information visible to each participant

**Table 33. Visibility of player information**

| Data | Local controller | Remote opponent |
| --- | --- | --- |
| Unsolved secret | Needed for an offline comparison | Withheld during play |
| Private guess | Used to draw the local board | Restricted by server disclosure rules |
| Progress event | Updates the room view | Only the permitted public projection |
| Session material | Retained by the client as needed | Access and refresh credentials stay outside game records. |

## A reconnect example

Suppose a client has processed event 18 when its connection fails. It can request later durable events after reconnecting. The cursor describes the last event it has processed. It does not prove that a guess sent just before the failure was accepted. The pending-action key answers that separate question. Section 6.9 describes the two-client test.

# 6   Verification strategy

The Linux reference run tested v1.2.0 at commit 8ea887c. A follow-up corrects the HTTP User-Agent to Cipherboard-CLI/1.2.0 and checks it against the project version. The game rules are unchanged. The separate Windows and archive runs overlap with the repository suite, so their totals should not be added.

[[FIGURE:test_results.png|Figure 27. Repository test totals and the separate Windows coverage measurement.]]

**Table 34. Scope of each test run**

| Run | Selection | Outcome |
| --- | --- | --- |
| GitHub Actions 52774931550 | 68 API, 56 CLI, 52 core and 1 installer | 177 passed, no failures or skips |
| Windows 3.13.14 | Core, CLI and installer without live service files | 103 passed |
| Extracted archive | Bundled test suite on each of three runtimes | 54 passed per runtime |

The 177 cases include tests of the online service. A passing installer test checks packaging behaviour. It does not certify installation on every physical Mac and PC.

# 6.1   Test plan and evidence

The plan combines black-box and white-box techniques. Black-box cases exercise menu choices, valid and invalid user inputs, visible feedback, stored records, and exports. White-box cases target branches in validation, feedback, state transitions, scoring and persistence. Coverage gaps are reported in section 6.8. Temporary directories isolate file tests. Injected input and output isolate terminal tests. Deterministic random sources isolate generation tests.

**Table 35. Test levels and acceptance conditions**

| Test level | Main purpose | Representative oracle |
|---|---|---|
| Import/configuration | Confirm environment and invariant construction | Import succeeds or stable error code appears |
| Unit | Verify one rule independently | Exact feedback tuple, state, or score breakdown |
| Integration | Verify components cooperate | Scripted CLI output and temporary CSV |
| Constraint | Check that rejection preserves state | Same attempt count after rejection |
| System/output | Verify actual commands and artifacts | Exit code, table content, exported header |
| Acceptance | Check scripted tasks against criteria | Observe the expected outcome for each task |

The pass criteria are observable. Accepted guesses update the board once. Rejected guesses leave it intact. Storage failures trigger a warning. Ruff and mypy check the code separately from the gameplay tests.

## Interpreting the test records

A repeatable result needs a starting state, an action, an expected observation and a recorded result. For a file test, the starting file matters as much as the input. For a game test, record whether repeats are allowed and how many turns remain. For a network test, state which services are real and which responses were intercepted.

The stored verification summary identifies the revision and run. Application tests use fixtures and scripted players. Human comments are reported separately in Chapter 7. The acceptance matrix describes task completion under test conditions.

# 6.2   Launch and compatibility

The revised ZIP was extracted into its own directory on Windows. The bundled tests ran in isolated environments with pytest. The package test launches both the repository and extracted copies from another directory with isolated mode and site packages disabled. A second replay also checks score export. That launch is a stronger check of independence from installed modules.

[[FIGURE:terminal_tests.png|Figure 28. Selected output from the local checks and extracted archive.]]

**Table 36. Results by Python interpreter**

| Interpreter | Expected | Actual |
| --- | --- | --- |
| CPython 3.12.13 | All included cases pass | 54 passed |
| CPython 3.13.14 | Same outcomes | 54 passed |
| CPython 3.14.7 | Same outcomes | 54 passed |
| 3.13.14 with -S | Reach menu, play, export and exit | Completed with exit status 0 |

From the extracted directory, run python -m pytest -q with pytest available. For ordinary offline play use the launcher without pytest. These Windows checks do not measure native macOS accessibility or verify every terminal font.

# 6.3   Boundary cases

For each parameter choose the nearest invalid value, the first legal value and the last legal value. Then combine valid values that conflict with each other. That second step exercises a different branch from a simple range check.

**Table 37. Parameter boundaries**

| Variable | Below range | Legal endpoints | Above range |
| --- | --- | --- | --- |
| Palette size | 4 | 5 and 10 | 11 |
| Code length | 2 | 3 and 6 | 7 |
| Attempt limit | 0 | 1 and 20 | 21 |

## Constructor checks

Configuration tests construct every official preset and invalid boundary combinations. The expected result is either a normalized immutable object or a specific `DomainError`.

**Table 38. Model construction and expected error codes**

| Case | Input | Expected result | Result |
|---|---|---|---|
| Config 1 | Easy, Normal, Hard, Expert | Valid documented values | Pass |
| Config 2 | 4 colours | `INVALID_COLOUR_COUNT` | Pass |
| Config 3 | repeated palette identifier | `DUPLICATE_COLOUR_OPTION` | Pass |
| Config 4 | code length 7 | `INVALID_CODE_LENGTH` | Pass |
| Config 5 | 21 attempts | `INVALID_MAX_ATTEMPTS` | Pass |
| Config 6 | 5 colours for length 6 without repeats | `INSUFFICIENT_UNIQUE_COLOURS` | Pass |

A separate cross-field case supplies five permitted colours and a length of six while forbidding repetition. Both individual ranges pass. The combination fails. The controller prevents the conflict by asking for a new length. A direct model call still needs to reject it.

# 6.4   Keyboard input and recovery

Scripted callables supplied menu choices and guesses without requiring an interactive terminal. Tests confirm whitespace trimming, invalid-choice recovery, case-insensitive `quit`, default player name, and accepted guess notations. Output was collected as strings and compared with player-visible messages.

**Table 39. Input formats and attempt consumption**

| Input | Classification | State effect |
|---|---|---|
| `RBGY` | valid compact code | one accepted attempt |
| `r b g y` | valid separated lowercase | normalized and accepted |
| `R,B,G,Y` | valid comma-separated | normalized and accepted |
| `R--B` | empty separated token | rejected, no attempt |
| `RBG` for length 4 | wrong length | rejected, no attempt |
| `quit` | abandonment command | terminal abandoned state |

## Contrasting runs

**Table 40. Expected and observed prompts**

| Action | Expected | Observed |
| --- | --- | --- |
| Menu option 9 | Show valid range | Enter a number from 1 to 8. |
| Two pegs for a three-peg game | No charge | Next prompt still shows two attempts. |
| RRG with repeats disabled | Reject duplicate colour | Error followed by the same turn count. |
| RBG after the rejection | Accept a valid correction | First accepted turn solves the second scenario. |

A test that checks only the error message would miss a lost turn. The next prompt and the next accepted row supply separate evidence. A second scenario uses five colours, six positions and no repeats to check recovery during configuration, before the game state exists.

# 6.5   Independent check of every four-peg pair

Take the first five identifiers R, B, G, Y and W. Allow repetitions. Each side has 5 × 5 × 5 × 5 = 625 ordered codes. Comparing every secret with every guess yields 390,625 pairs. This is a bounded test of the matching function. Easy itself forbids repeats.

## Independent calculation

```
for each secret and guess in the Cartesian product
    exact = number of equal positions
    total = sum of min(secret count, guess count) per colour
    expected = (exact, total - exact)
    compare both counts with calculate_feedback
```

**Table 41. Exact-match frequencies across all tested pairs**

| Exact positions | Predicted pairs | Measured pairs |
| --- | --- | --- |
| 0 | 160,000 | 160,000 |
| 1 | 160,000 | 160,000 |
| 2 | 60,000 | 60,000 |
| 3 | 10,000 | 10,000 |
| 4 | 625 | 625 |
| Total | 390,625 | 390,625 |

For a fixed secret and k exact positions, choose which k positions match and give each remaining position four incorrect choices. For k = 2 this is 6 × 4 × 4 = 96 guesses per secret, giving 60,000 pairs. This checks the distribution independently of the code.

> Both feedback counts agreed for all 390,625 pairs. The check does not cover other lengths, terminal display or service behaviour. The repository script check_feedback.py repeats it.

# 6.6   End-to-end local results

A scripted player completed three games in the same isolated history. All used the actual launcher, a temporary score path and plain text. The first match is the two-turn example in section 3.3. The second uses the same secret but allows one attempt. The last player quits Easy immediately.

[[FIGURE:loss.png|Figure 29. A last-turn miss reveals the answer and earns zero.]]

**Table 42. Saved outcomes from the local run**

| Scenario | Expected | Saved record |
| --- | --- | --- |
| Ada, RRR then RBG | Win on final turn | won, 2 of 2, 450 |
| Bea, GGG against RBG | One exact, then loss | lost, 1 of 1, 0 |
| Cal, quit before a guess | Zero attempts | abandoned, 0 of 12, 0 |

## Checking the saved file

The export contains three records after the header. Ada is first. The equal zero scores are ordered by attempts, so Cal precedes Bea. History shows Cal first because this game was played last. The local high-score screen contains only Ada. All three predictions agree with the recorded output.

# 6.7   File handling and recovery

A damaged file should produce a useful warning without turning a successful previous export into an empty one. File tests use temporary paths and intentionally invalid fixtures. The table records the assertions verified by the passing storage tests.

**Table 43. File and recovery test results**

| Test condition | Expected | Observed result |
| --- | --- | --- |
| Missing file | Empty list | Reader returned no records. |
| Invalid header | Warn on display | Reader issued a warning without crashing. |
| Incomplete row | Preserve other results | Bad row was omitted. |
| Invalid Boolean text | Reject invalid field | Row was skipped. |
| Player name begins with a formula marker | Escape on write and restore on display | Display name survived the round trip. |
| Destination is active history | Refuse replacement | Error path preserved history. |
| Source cannot be read | Keep an existing export | Destination contents stayed intact. |
| Score and turns tied | Earlier timestamp first | Earliest stored record appeared first. |

## What still needs testing

The replacement path reduces exposure to incomplete exports. A successful operating-system call does not simulate a sudden loss of power. The append path has no multi-process transaction. A separate test could start two writers, force interruptions at known points and count intact rows after recovery. This report does not claim that experiment has been run.

# 6.8   Coverage and gaps

The Linux job measured the core package alone. Its coverage XML records 300 executable lines and 74 branches, all exercised. The Windows run included the CLI but omitted the live service files. It executed 1,119 of 1,550 statements and 266 of 442 branches, or 1,385 of 1,992 opportunities.

[[FIGURE:coverage_chart.png|Figure 30. Selected modules in the Windows run with branch measurement.]]

## Where additional tests would help

In the Windows run, the local controller reached 90.28% and storage reached 91.73%. The online menu reached 44.54% in this subset. A scripted account workflow should test cancellation after an error, return from a room and a retry after losing a connection. These are priorities for the smaller run. Its 69.53% combined result cannot be compared directly with the full CI core-only percentage.

# 6.9   Service integration

Real-handler tests use the same HTTP endpoints as the GUI with test guest and email accounts. They cover pass-and-play completion and statistics, cross-user access denial, daily official restoration and practice, friend challenge creation/results/revocation, support, public rankings, account ZIP export, permanent deletion, MFA, and granted versus denied administrator access. Email delivery is intercepted by the test fixture, so no external message is sent.

A separate test starts a real Uvicorn listener and connects two synchronous CLI clients through Redis-backed rooms. It checks readiness, private concurrent guesses, duplicate-key retry, sequence replay, cross-owner denial, and connection cleanup. The same test runs `python -m mastermind_cli --online` as a subprocess and confirms a clean exit without printing tokens. A room-controller regression enters an invalid guess, receives its rejection, clears the pending submission, and returns safely.

**Table 44. Service regression checks**

| Regression | Expected result | Evidence |
|---|---|---|
| Email link uses public issuer rather than internal Docker host | Sign-in succeeds through configured API. Unrelated origins rejected | Mocked transport and real-handler tests |
| Creation response is lost | Retry uses the same idempotency key | Transport/controller regression |
| Two guests submit duel guesses concurrently | Each accepted attempt occurs once. Private fields stay private | Real WebSocket test |
| Refresh cookie rotates | Cookie survives restart. A second client cannot take the same lock. | Client-state test |
| Guest exports account or ordinary user opens admin | Existing registered-account/grant checks reject request | Real-handler tests |
| Compound leaderboard ties and pagination | Stable global ranks and private-profile exclusion | MongoDB query regression |

These cases exercise selected endpoints and room events. They do not cover every terminal sequence. Section 8.2 identifies gaps.

# 6.10   Acceptance results

The following tasks were exercised with scripted inputs or test fixtures. The aim was to observe whether each task could be completed. No completion times, satisfaction ratings or interviews were collected from new users.

**Table 45. Acceptance evidence for R1 to R8**

| Task | Evidence | Assessment |
| --- | --- | --- |
| Start from a clean folder | Extracted subprocess and three Python test runs | R1 passed in the tested environments. |
| Recover from a short guess | Same count on next prompt | R2 passed. |
| Interpret duplicate feedback | Independent check of both counts | R3 passed for the defined space. |
| Win with no turns left | Last row and saved result agree | R4 passed. |
| Review results | One win, three matches, 33.3% | R5 passed. |
| Protect a previous export | Read-failure regression test | R6 passed for the tested failure. |
| Use visible secret entry | Warning before the input prompt | R7 passed for redirected input. |
| Keep daily practice separate | Separate board test and zero bonus on quit | R8 passed for tested examples. |

## What acceptance still requires

A first-time player may not infer that daily practice can be repeated or that quit still creates a record. Observing someone choose between options 2 and 7 without prompting would test that distinction. The technical checks cannot establish that the labels are equally clear to every player.

# 6.11   A reproducible usability study

The existing peer review identified a real presentation problem in the manual. A follow-up study should find out whether the revised interface and instructions resolve it. The following is a protocol for future use. No participant results have been entered.

**Table 46. Proposed tasks and decision criteria**

| Task given without hints | Measure | Proposed criterion |
| --- | --- | --- |
| Start a local game from the ZIP | Setup errors and requests for help | At least four of five players start unaided. |
| Explain one black and two white | Correct explanation in the player’s own words | Four of five identify both meanings. |
| Recover from a rejected guess | Attempts before and after correction | No accepted turn lost. |
| Find a loss after a win | First menu choice and eventual outcome | Four of five find the history unaided. |
| Export a copy | Destination chosen and row count | Every exported file retains all readable outcomes. |

## Method

Invite five volunteers with a mix of experience. Use anonymous labels, fictional game names and a fresh folder for each session. Give everyone the same secret and task order. Record the first wrong turn and whether the player recovers without a hint. Stop if a player wants to withdraw. Avoid collecting account information.

## Decision rule

If several players open high scores to look for a loss, try a more explicit history label and repeat the task with a different group. Report raw counts alongside proportions. Five volunteers could reveal a usability issue but would not support a claim about all students.

# 7   Evaluation and revisions

The evaluation reviewed an earlier submission. It rated data representation exemplary and identified usability and reporting gaps. The table maps all six recommendations to the released program. The separate peer comments are discussed in section 7.5.

**Table 47. Changes prompted by the supplied evaluation**

| Finding | Change | Verification |
| --- | --- | --- |
| 1. Launcher failed outside a prepared environment | Resolve both source directories before import | Cross-folder launch and archive test |
| 2. Excess comments and disconnected features | Explain key choices and connect offline daily play to option 8 | Feedback code, §4.4. Daily scoring, §4.7 |
| 3a. Losses and quits ranked | Filter by outcome before the display limit | Three-match replay |
| 3b. Escaped names on screen | Reverse one protective prefix on read | Storage round-trip tests |
| 4. Manual and display differed | Map letters to colour names and show counts and symbols | Manual replay, §7.4 |
| 5. Setup recovery and visible input | Retry length in place and warn before visible local entry | Sections 7.2 and 7.3 |
| 6. Missing design evidence | Add classes, states, CSV schema and algorithm traces | Sections 3.7, 4.1, 4.3, 4.8, 4.9 and 5.1 |

## How to interpret the comparison

Option 2 keeps high scores. Option 8 opens the local daily puzzle. A win can earn up to 60 bonus points. DUEL, FRIEND_CHALLENGE and LeaderboardEligibility belong to the shared service model. They are used by the API, not extra offline menu choices. The two items under recommendation 3 address separate storage and display issues.

# 7.1   Launching from another folder

The evaluator reported a missing mastermind_cli module when the launcher was run directly. A shell with manually configured import paths can hide that failure. A student opening the file in a new environment has no reason to know the internal package layout.

## Launcher imports and run function

```
import sys
from pathlib import Path


def run() -> int:
    folder = Path(__file__).resolve().parent
    root = folder if (folder / "apps/cli").is_dir() else folder.parents[1]
    for relative in ("apps/cli", "packages/mastermind_core"):
        path = str(root / relative)
        if path not in sys.path:
            sys.path.insert(0, path)

    from mastermind_cli.__main__ import main

    return main()
```

**Table 48. Locating the two packages at launch**

| Location | Root detection | Effect |
| --- | --- | --- |
| Extracted folder | apps/cli exists beside the launcher. | Use that folder. |
| Repository submission | Packages are two levels above the launcher folder. | Use the repository root. |
| Different working directory | Derive location from the launcher path. | No manual PYTHONPATH setting is required. |

## Regression check

The repository test compares the archive with the intended sources and starts both launchers from a different folder. A second run disabled site packages and used a temporary score file. It reached the menu, finished the three scripted matches, exported records and exited normally. This checks both module discovery and a complete local interaction.

# 7.2   Keeping valid settings after an error

Earlier feedback described a Custom game returning to the menu when the requested code could not be generated. The conflict occurs after four choices. Repeating every question makes recovery harder and gives the player another chance to mistype a valid value.

[[FIGURE:recovery.png|Figure 31. The corrected length prompt narrows the legal range to three through five.]]

**Table 49. Answers retained after an invalid combination**

| Value | First answer | After recovery |
| --- | --- | --- |
| Colours | 5 | 5 retained |
| Length | 6 | 3 entered again |
| Attempts | 2 | 2 retained |
| Repeats | No | No retained |
| Code Maker | Pending | Human selected next |

The first guess RRG is then rejected because the original no-repeats answer was preserved. The prompt still offers two turns. The corrected RBG wins on the first accepted turn. A test that verified only the second length prompt could miss a lost duplicate setting.

# 7.3   Protecting a shared secret

The evaluation highlighted environments where the normal hidden-input prompt cannot suppress echo. The local controller checks terminal capability and treats a getpass fallback warning as a reason to stop hidden entry. It prints a privacy warning before using the visible input path.

[[FIGURE:privacy.png|Figure 32. Redirected input with a demonstration secret. Blank lines are condensed.]]

## What the warning achieves

The Code Maker can ask the other player to look away. The local controller prints 40 newline characters before the hand-off message. A player can still scroll back. A transcript, recording or shared screen can preserve the sequence. The online secret prompt uses a separate input path. It does not implement this local warning. Use a terminal with hidden input for private play.

**Table 50. Limitations of secret entry**

| Test | Observed safeguard | Residual risk |
| --- | --- | --- |
| Redirected input | Warning precedes prompt | Text can appear in a log. |
| Hidden-entry failure | Regression test covers the fallback | A nearby player can still observe typing. |
| Saved result | No secret column | Name and timestamp remain visible. |

# 7.4   Communicating feedback clearly

The manual previously described a richer board than the executable displayed. The released interface now prints a colour key and uses both counts and symbols. The example below tests how to explain a repeated colour without giving away its position.

[[FIGURE:feedback_walkthrough.png|Figure 33. A second duplicate example with secret RBRG and guess RRBY.]]

The first R is exact. The unmatched secret is B, R, G. The unmatched guess is R, B, Y. Each side contains one unused B and one unused R, giving two misplaced pegs. A player sees the counts without a positional mapping. Revealing which individual letters earned the white pegs would change the puzzle.

A separate replay checked the manual’s example using Custom with six colours, length four, ten attempts, repeats allowed and a human maker. With secret RBYW, entering R B G Y gave two black pegs, one white and nine attempts remaining. This reproduces the manual’s sample row. The diagram above tests a different case.

# 7.5   Peer review and design judgement

Four comments are recorded in the project’s issue-resolution notes. Two led to changes. Two were assessed against the existing design. The following descriptions summarise the decisions without attributing new quotations to reviewers.

**Table 51. Peer suggestions and decisions**

| Suggestion | Decision | Evidence or reason |
| --- | --- | --- |
| Correct Boolean conversion | Implemented | Explicit true and false strings are parsed. Invalid input raises INVALID_BOOLEAN. |
| Improve the user manual | Implemented | Add a terminal example and separate Custom settings from the hand-off instructions. |
| Catch every exception at the outer level | Declined | Expected interruption is handled. A blanket catch would hide a programming defect. |
| Add another packaging configuration | Declined | The repository already defines its packages. The source ZIP has its own launcher. |

## A narrow correction

Boolean conversion illustrates why a small example matters. The string false is non-empty, so a generic truth test enables a setting that the sender disabled. Preserving real Booleans and parsing recognised text explicitly fixes the reported case. A regression test should include an unknown string so that invalid input cannot silently become either answer.

## What changed in the review process

The next review should ask the reviewer to start from the actual ZIP and record the Python version, current folder and exact prompt. That information separates packaging errors from logic errors and lets another person repeat the observation.

# 7.6   Debugging by failure mode

These seven scenarios group risks by the first place where behaviour can go wrong. Some are reconstructed examples of how a defect could arise. The table describes the release safeguards without assigning an invented date or commit to each scenario.

**Table 52. Failure modes and their safeguards**

| Error | Symptom/risk | Root cause | Resolution |
|---:|---|---|---|
| 1 | Too many white pegs with duplicates | All colours counted before exact matches removed | Remove black positions, then intersect `Counter` values |
| 2 | Invalid guess consumes an attempt | State updated before validation completes | Validate first. Construct record only on success |
| 3 | Human secret visible to Code Breaker | Ordinary echoed input used | Use hidden input or warn before visible entry |
| 4 | CSV opens as an active formula | Untrusted cells begin with formula marker | Prefix dangerous leading characters with apostrophe |
| 5 | One damaged row breaks score screen | Entire file parsed as all-or-nothing | Validate header. Warn and skip malformed rows |
| 6 | Failed export leaves partial target | Destination written directly | Write, flush, sync, then atomically replace |
| 7 | Simultaneous duel guesses conflict or overwrite state | Two API workers mutate one room document concurrently | Serialize room attempts with a Redis lock and regression-test concurrent submissions |

## Why one fix is not enough

A single correct feedback function does not prevent a client from submitting the wrong guess twice. The local controller, engine, storage adapter and online service each have a different responsibility. A regression check should exercise the smallest responsible component, then verify one end-to-end outcome.

For a room retry, record whether the server accepted the first request and compare the turn count after the second. A second success message is acceptable only if the same logical action still occupies one turn.

# 7.7   Quick start and gameplay

Extract 6B_04_Chan_Yu_Shing_Source_Revised.zip. Keep the launcher beside the apps and packages directories. Open a terminal in the extracted directory. Run the first command on Windows or the second on macOS or Linux.

```
py 6B_04_Chan_Yu_Shing_main.py
python3 6B_04_Chan_Yu_Shing_main.py
```

In IDLE, open the launcher and press F5. Use a normal terminal if a shared secret must stay hidden. For a first run, choose option 3 to read the rules and then option 1 to play.

## Playing a round

1. Enter `1` at the main menu.
2. Enter a player name, or press Enter to use `Player`.
3. Select Easy, Normal, Hard, Expert, or Custom.
4. In Custom mode, answer every bounded prompt. For a human Code Maker, check whether input is hidden. If a warning appears, shield the screen before entering the secret.
5. Enter guesses using enabled letters. `RBGY`, `R B G Y`, `R,B,G,Y`, and `R-B-G-Y` are equivalent when those colours are enabled.
6. On a compatible terminal the letters can appear in colour. Set `NO_COLOR=1` before `cipherboard` when plain output is preferred.
7. Read black as correct colour and position. Read white as correct colour but different position.
8. Continue until the code is broken or attempts reach zero. Enter `quit` to abandon with zero score.

## Checking the outcome

Use 2 for wins, 7 for recent matches and 4 to export readable rows. Option 8 opens offline daily practice. Option 6 requires the online dependencies and service. With Python alone it displays an installation message. To leave, enter 5 at the main menu.

# 7.8   Installation and support

## Desktop installation

1. Extract the desktop archive and run Install Cipherboard.command on macOS or Install Cipherboard.cmd on Windows. Desktop services require Docker Desktop.
2. Choose the installation destination when prompted. The installer builds the service containers, creates launchers and writes INSTALLATION.txt.
3. Open `RELEASE.txt` in the extracted archive when build provenance is required. The release package identifies v1.2.0 and its full source commit.
4. Open Cipherboard.app in the chosen macOS folder or the Windows Start menu shortcut.
5. Open Terminal, PowerShell, or Command Prompt and enter `cipherboard` for the CLI.
6. For online features, start the services with `cipherboard-services start`, confirm with `cipherboard-services status`, inspect with `cipherboard-services logs`, and stop with `cipherboard-services stop`.

## Troubleshooting

- If `cipherboard` is not found, reopen the terminal after installation and confirm the selected installation directory is on `PATH`.
- If hidden input seems blank, this is expected: type the secret and press Enter.
- If a guess is rejected, confirm its length, enabled letters, and duplicate policy. The attempt has not been consumed.
- If colour is unavailable or unsuitable, the letters still identify every peg. Use `NO_COLOR=1 cipherboard` on macOS/Linux or `$env:NO_COLOR=1; cipherboard` in PowerShell for plain output.
- If a save/export warning appears, check directory permissions and free space. The game result is still displayed.
- If a damaged CSV is detected, preserve a copy before editing. Valid rows may still load while malformed rows are skipped.

## Connecting online

Start the installed services before choosing option 6 or running `cipherboard --online`. In development, start `docker compose up -d mongo redis mailpit api web` and run `uv run python -m mastermind_cli --online`. Hosted deployments need `--api-url https://api.example.com --product-origin https://play.example.com`. Use the actual service origins, not the example names.

For an offline assessment, a failed service connection does not require a reinstall. Return to the local menu and use option 1. For a support report, include the chosen action, platform, version and visible error. Exclude session files, private guesses, account links and personal data.

# 8   Evaluation and reflection

The most important lesson was that apparently simple rules contain difficult boundary cases. Duplicate feedback required deliberate decomposition. Input validation required preserving state on rejection. Persistence required considering malicious spreadsheet content and interrupted writes. Designing those boundaries first produced code that was easier to test and explain.

I also learned to separate evidence from appearance. A polished terminal table is useful, but correctness comes from invariants and repeatable tests. Likewise, a high coverage value is supportive rather than conclusive: test cases must still assert the right behaviour. Writing this report exposed where the code is strong and where interaction coverage can grow.

## A change in what the score means

The most consequential reporting problem was the difference between a result and an achievement. A loss belongs in a record of participation. Giving it a rank can make quitting immediately look better than trying every available turn. Keeping one file and deriving two views solves that problem without losing evidence.

## What the review changed

A test run inside a prepared checkout can make a project look portable. The evaluator’s launch failure showed why a clean extraction is a separate test. The same lesson applies to the manual. A plausible example is less useful than a short sequence that the next person can reproduce.

## Strength of the conclusions

The strongest evidence concerns the matching calculation, which was checked over a defined finite space. The weakest concerns how comfortable the interface feels to new players. Neither test counts nor the number of implemented menu options answers that question. A short observed session would be the next useful piece of evidence.

# 8.1   Efficiency and trade-offs

The program's principal strengths are correctness, modularity, and failure handling. Duplicate-safe feedback is linear in code length. Game objects are immutable. Scoring is auditable and versioned. Storage uses canonical fields and atomic export and offline play has no network requirement. Online play reuses server authentication, authorization, persistence, and scoring instead of implementing a second set of rules. The shared core reduces the risk of inconsistent feedback. The local daily bonus is applied separately.

**Efficiency evaluation.** The implementation reduces unnecessary comparison and file-writing work while preserving validation and saved-result integrity. Let `n` represent code length, `a` the number of accepted attempts, and `m` the number of stored scores. These comparisons describe the work performed by the code. No timing improvement was measured.

**Linear feedback processing.** The feedback function scans corresponding pegs once, removes exact matches, and builds colour counters for the unmatched pegs. Counter intersection limits each colour to the number available in both sequences. This takes expected `O(n)` time and `O(n)` temporary space, avoiding the quadratic worst-case work of repeatedly searching a remaining list for each misplaced peg. With only three to six positions, the immediate benefit is a clear, duplicate-safe algorithm. The linear structure also scales more predictably if longer codes are introduced.

**Incremental score saving.** A completed game appends one summary row rather than reading, sorting, and rewriting the entire score history. For a fixed-size record, the amount of application-level data processed by this save path does not grow with `m`. Viewing scores, opening recent matches and exporting all trigger a read and sort. The explicit flush and `fsync` remain necessary durability costs, so a shorter code path is not treated as proof of lower disk latency.

**Controlled history costs.** Adding an immutable attempt copies the existing tuple of references, an `O(a)` operation. Rendering the full board takes `O(a * n)` work per accepted guess. Both remain small under the current limit of 20 attempts. Reprinting only a new row could reduce repeated terminal output, but retaining the full history improves readability in terminals without cursor controls. This is a deliberate usability trade-off rather than a reason to remove immutable state or validation.

**Table 53. Time and storage costs**

| Operation | Time | Main extra storage |
| --- | --- | --- |
| Feedback on n positions | O(n) expected | O(n) unmatched data |
| One new row after a turns | O(a) for tuple copy | O(a) references |
| Print a board | O(a × n) | Output grows with the board. |
| Read and sort m scores | O(m log m) | O(m) record objects |

# 8.2   Limitations and next steps

**Next efficiency improvement.** The main growth-dependent cost is the score reader: it materializes all valid records and sorts them in `O(m log m)` time with `O(m)` storage, even though the menu displays at most 20 results per board. A streaming query could keep one heap of 20 wins for each board. Selecting ordinary and daily winners would cost O(m log 20) time with space for at most 40 records. It would still scan the entire CSV and preserve malformed-row warnings, ranking tie-breaks, and formula protection. Full sorted export would retain its separate all-record path. This is proposed work. The current history view also sorts by timestamp after reading the ranked records.

## Priorities for the next iteration

**Table 54. Proposed improvements and verification**

| Priority | Improvement | How to verify it |
| --- | --- | --- |
| 1 | Guard simultaneous score writers and version the schema. | Run competing writes and check for missing or duplicate records. |
| 2 | Add scripted cancellation and recovery in online menus. | Check pending turns, resume paths and final server state. |
| 3 | Offer a concise accessible board. | Compare error rates and task completion with the current layout. |
| 4 | Support a separate device for a human Code Maker. | Verify that a second screen and its logs do not reveal the answer. |
| 5 | Strengthen installer verification. | Test installation and removal on clean systems. |

Future work should prioritize explicit CSV schema migration and locking, broader online menu scripts, offline JSON attempt-history export, and separate-device human Code Maker/Code Breaker sessions. Online duels are already separate-device contests. They do not replace that human-secret hand-off workflow. Themes, patterns, language selection, account export, and reconnect are implemented in this release. Further work should improve progress feedback during slow requests and test more terminal/accessibility combinations. Packaging should add automated signing and notarization verification on macOS and signed installer validation on Windows.

The scoring model could also be evaluated with real player data. Because `score_v1` excludes speed, it rewards reasoning and difficulty but may need recalibration across presets. Any change should create `score_v2`, preserve old records, and avoid retroactively comparing incompatible totals.

# 8.3   Conclusions

The v1.2.0 submission supports the full local cycle from configuration to a saved result. A player can recover from invalid input, solve a code on the final attempt, inspect unsuccessful matches and export a readable table. Offline daily practice adds a bounded time bonus without changing ordinary scoring.

## Evidence against the original problem

**Table 55. Findings and their limits**

| Question | Finding | Remaining boundary |
| --- | --- | --- |
| Can repeated colours earn extra credit? | The independent count agreed in all 390,625 tested pairs. | The enumeration used one length and five colours. |
| Can a player recover without losing progress? | The invalid length and duplicate guesses preserved the next turn. | Other terminal combinations merit observation. |
| Are results understandable? | One win earned one rank, while three games produced a 33.3% win rate. | Comprehension needs observation with unfamiliar players. |
| Can the game be reproduced? | The archive passed its bundled tests under three Python versions. | Native behaviour still depends on platform and terminal. |

## Recommendation

Use the revised ZIP to assess local programming and the service tests to assess online integration. Preserve the transcript, release checksums and test summary with the report. Together they let a reader verify a claim by repeating the corresponding action instead of relying on the description alone.

# 9   Sources and acknowledgements

## Project evidence

The primary sources are the v1.2.0 repository, Evaluation_Chan_Yu_Shing.docx, the recorded peer responses, and the test artefacts for the revision identified in section 6. The complete release includes an editable Word report, this fixed-layout copy and the program archives.

## Background reading

1. Brookshear, J. G., and Brylow, D. *Computer Science: An Overview*. 13th ed., Pearson, 2019.
2. Downey, A. B. *Think Python: How to Think Like a Computer Scientist*. 2nd ed., O'Reilly Media, 2015.
3. Sommerville, I. *Software Engineering*. 10th ed., Pearson, 2015.

## Technical references

- Python Software Foundation. “`csv` — CSV File Reading and Writing.” https://docs.python.org/3/library/csv.html
- Python Software Foundation. “`dataclasses` — Data Classes.” https://docs.python.org/3/library/dataclasses.html
- Python Software Foundation. “`secrets` — Generate Secure Random Numbers.” https://docs.python.org/3/library/secrets.html
- Python Software Foundation. “`collections` — Container Datatypes.” https://docs.python.org/3/library/collections.html
- Pytest development team. “pytest Documentation.” https://docs.pytest.org/en/stable/
- Astral. “Running Commands in Projects.” https://docs.astral.sh/uv/concepts/projects/run/

## Assistance

An AI assistant supported implementation review, regression testing, document preparation and layout. The checks reported here use repository files, the CI artefacts and recorded local runs. The usability protocol is proposed work. The peer responses and the supplied evaluation are separate sources of feedback.

# 9.1   Development plan

This twelve-week plan illustrates how the work can be organised. It describes dependencies and overlaps, not an assertion that each activity occurred on a particular date. Testing begins during implementation because a defect in the game rules can affect every interface.

[[FIGURE:gantt_chart.png|Figure 34. Indicative schedule for development and verification.]]

**Table 56. Development phases and deliverables**

| Phase | Deliverable | Report location |
| --- | --- | --- |
| Definition and analysis | User tasks and acceptance criteria | Chapters 1–3 |
| Design | Rules, flowcharts and trace tables | Chapter 4 |
| Implementation | Classes, storage and service boundaries | Chapter 5 |
| Testing | Case results and coverage | Chapter 6 |
| Improvement | Review decisions and revised manual | Chapter 7 |
| Evaluation | Limitations and proposed work | Chapter 8 |

# 9.2   Reproduction guide

A reader can check the key claims with the school archive alone. The independent feedback check and service-backed tests require the full repository. Keep an untouched download for comparison and run demonstrations in a fresh folder.

## Local demonstration

**Table 57. Local reproduction steps**

| Step | Action | Expected observation |
| --- | --- | --- |
| 1 | Start the launcher and enter 9. | Prompt explains the range 1 to 8. |
| 2 | Start Custom with 5 colours, length 3 and 2 attempts. | Allow duplicates and choose a human maker. |
| 3 | Set RBG. Try RR, RRR and RBG. | The first is rejected. Two accepted turns earn 450. |
| 4 | View scores and recent matches. | One winning record in a clean folder. |
| 5 | Export to a new path. | Read one row and 13 column names. |

## Repository verification

```
uv run python docs/sba/mastermind-game-system-report/check_feedback.py
uv run python docs/sba/mastermind-game-system-report/check_examples.py
uv run pytest tests/core tests/cli/test_submission.py
```

The first script checks all 390,625 pairs in section 6.5. The second checks presets, score arithmetic, CSV fields, ranking and validation examples against the code. The pytest command checks the core and the archive. For service tests, see .github/workflows/ci.yml. The reference results are in run 52774931550.

The master archive includes MANIFEST-SHA256.txt. Verify the selected entries against that file and check RELEASE.txt inside the installer for the source revision. The release tag is v1.2.0.
