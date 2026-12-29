# Task 1 design and implementation report

**Mastermind Logic Lab · CHAN YU SHING · 5B / 04**

A player must discover a fixed sequence of colours in a limited number of guesses. The main design problem is to give useful feedback without revealing positions or counting any secret peg twice. A second player can choose the secret in Custom mode. An assessor can run the extracted program with Python alone.

## Inputs, processing and outputs

| Input | Processing | Output |
| --- | --- | --- |
| Player name and difficulty | Default a blank name to Player and validate settings | Colour key, code length, repeat rule and turn limit |
| Human or computer secret | Validate human input or generate a legal tuple | Pass the device or begin guessing |
| Guess | Normalise, validate and count exact and misplaced colours | Full board with numeric counts, symbols and remaining turns |
| Solved code, exhausted attempts or quit | Finish the game and calculate the score | Outcome and one CSV record |

A preset defines the palette, length, attempt limit and repeat rule. Easy uses 5 colours, 4 positions and 12 turns without repeats. Normal uses 6, 4 and 10. Hard uses 8, 5 and 8. Expert uses 10, 6 and 8. These last three allow repeats. Custom accepts 5–10 colours, 3–6 positions and 1–20 attempts. With five colours and no repeats, six positions are impossible, so the UI asks for a shorter length and keeps the other answers.

## Data model

Each class below uses `@dataclass(frozen=True, slots=True)`. A new state shares its configuration with the previous state. Replacing a state appends an immutable attempt without changing the previous board. The secret stays outside the state and the CSV. The read-only colour mapping defines both display names and palette order.

```mermaid
classDiagram
    class GameConfig {
        tuple colours
        int code_length
        int max_attempts
        bool duplicates_allowed
        CodeMakerType code_maker
        int time_bonus_cap
    }
    class GameState {
        GameMode mode
        GameStatus status
        datetime started_at
        datetime completed_at
        transition()
    }
    class AttemptRecord {
        int number
        tuple guess
        datetime submitted_at
    }
    class Feedback {
        int black
        int white
    }
    class ScoreBreakdown {
        int attempts
        int difficulty
        int time
        int total
        str version
    }
    class ScoreRecord {
        str timestamp
        str player_name
        int score
        str result
    }
    GameState "1" --> "1" GameConfig
    GameState "1" *-- "0..20" AttemptRecord
    AttemptRecord "1" *-- "1" Feedback
    GameState "1" --> "0..1" ScoreBreakdown
    GameState ..> ScoreRecord : CLI saves outcome
```

## State transitions

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> ACTIVE : start
    ACTIVE --> ACTIVE : valid miss with turns left
    ACTIVE --> WON : all positions match
    ACTIVE --> LOST : last valid guess misses
    ACTIVE --> ABANDONED : quit
    ACTIVE --> EXPIRED : server expiry
```

An invalid guess leaves the same object in place. A valid miss produces a new active state via replacement. It does not call the explicit transition method. Checking for an exact match before checking exhaustion lets the player win on the last turn. Terminal states reject further guesses.

## Input normalisation

```mermaid
flowchart TD
    A[Read input] --> B{String?}
    B -- Yes --> C[Trim surrounding whitespace]
    C --> D{Empty, quit or malformed separators?}
    D -- Yes --> E[Report a specific reason]
    D -- No --> F{Compact letters?}
    F -- Yes --> G[Split into characters]
    F -- No --> H[Split at whitespace, comma or hyphen]
    B -- No --> I[Trim each supplied token]
    I --> J{Missing or empty tokens?}
    J -- Yes --> E
    J -- No --> K[Uppercase tokens and return tuple]
    G --> K
    H --> K
    K --> L[Check length, palette and repeats]
```

| Step in `normalize_code` | Value | Decision |
| --- | --- | --- |
| Read | `"  r, b-g y  "` | String branch |
| Strip | `"r, b-g y"` | Nonempty and no quit request |
| Separator check | One comma, one hyphen, spaces | No missing field |
| Split | `["r", "b", "g", "y"]` | Delimited branch |
| Uppercase | `("R", "B", "G", "Y")` | Same result as `rbgy` |
| Validate for Normal | Four enabled pegs | Accept one attempt |

For `R, ,B,G,Y` the separator check detects the missing field. The player can retry without losing a turn. The CLI handles `quit` before calling the validator. Scanning the input takes linear time in the number of characters.

## Duplicate-safe feedback

```mermaid
flowchart TD
    A{Lengths equal?} -- No --> B[Reject]
    A -- Yes --> C{Another pair?}
    C -- Yes --> D{Equal at this position?}
    D -- Yes --> E[Increment black]
    D -- No --> F[Save both unmatched pegs]
    E --> C
    F --> C
    C -- No --> G[Count unmatched colours on each side]
    G --> H[Sum smaller count per colour for white]
    H --> I[Return black and white counts]
```

For secret `RRGB` and guess `RBRR`, the three guessed reds compete for two secret reds.

| Position | Pair | Black so far | Unmatched secret | Unmatched guess |
| --- | --- | ---: | --- | --- |
| 1 | R / R | 1 | — | — |
| 2 | R / B | 1 | R | B |
| 3 | G / R | 1 | RG | BR |
| 4 | B / R | 1 | RGB | BRR |

The two counters share one R and one B. The second unmatched guessed R has no remaining partner. The answer is **1 black and 2 white** (● ○○). Counting after removing exact matches prevents double credit. The position scan and counter construction take O(n) time and O(n) additional space for n positions.

## Scores and file design

Ordinary wins earn 100 × (maximum attempts − attempts used + 1), plus 50 per position, 20 per enabled colour and 100 if repeats are allowed. Normal solved on turn 3 earns 800 + 200 + 120 + 100 = **1,220**. A loss or quit earns zero.

Option 8 uses a repeatable public puzzle for the UTC date and Normal settings. A local daily win adds max(0, 60 − whole seconds elapsed) to the ordinary score. At 12 seconds the same solution earns 1,268. The bonus is smaller than one turn's 100 points. A separate table preserves comparisons with ordinary scores. Official online games retain server scoring.

| CSV column in file order | Type | Example from a Normal win |
| --- | --- | --- |
| timestamp | UTC ISO 8601 text | 2026-12-30T09:00:00+00:00 |
| player_name | Spreadsheet-safe text | Ada |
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

Append writes a header once. A leading apostrophe protects names beginning with a spreadsheet formula character. Reading reverses that escape for display. Export writes valid records to a temporary file in the destination directory, flushes it and replaces the destination only after the write succeeds. The active history file cannot be used as the export target.

## Ranking and history

```mermaid
flowchart TD
    A[Read UTF-8 CSV] --> B[Check header and skip malformed rows with warnings]
    B --> C[Sort by negative score, attempts used and UTC timestamp]
    C --> D{View requested}
    D -- Scores --> E[Keep wins and split ordinary and local daily]
    E --> F[Rank first 20 in each table]
    D -- History --> G[Calculate wins divided by all valid matches]
    G --> H[Show newest 20 by timestamp]
    D -- Export --> I[Write every valid result]
```

The dry run uses illustrative Custom games with different settings on the same UTC date. A minus sign on the first key places higher scores first in an ascending tuple sort.

| Input row | Result | Sort key | Position after sort | High score rank |
| --- | --- | --- | ---: | ---: |
| Ada | won | (−900, 4, 09:00) | 3 | 3 |
| Bo | won | (−900, 3, 09:20) | 2 | 2 |
| Chi | won | (−900, 3, 09:10) | 1 | 1 |
| Di | abandoned | (0, 0, 09:30) | 5 | — |
| Eva | lost | (0, 10, 09:40) | 6 | — |
| Fan | won | (−800, 2, 09:50) | 4 | 4 |

Bo beats Ada on attempts. Chi beats Bo on time of recording. Fan used fewer guesses but earned fewer points. History begins with Fan, Eva and Di and shows 4/6 = **66.7%** wins. Empty files show an empty-state message before division. Sorting m records costs O(m log m) time and uses O(m) storage.

## Verification and limitations

Run `python -m pytest` with pytest installed in the extracted folder. The included tests check invalid input, custom recovery, symbols, daily scores, CSV escapes and history. In the repository, `tests/cli/test_submission.py` also compares the archive with source files and runs both launchers from another directory with installed packages disabled.

For a manual check, start Custom with five colours, three positions, two attempts and a human maker. Set `RBG`, enter `RRR` with repeats enabled and finish with `RBG`. Expect one black peg, then three black pegs and a last-turn win. In a console without hidden input, the warning appears before the secret prompt. Someone with access to scrollback may still see the secret. Use a terminal with hidden input for private play.

Local files can be edited by the player and the offline puzzle can be replayed. These rankings are for informal comparison. Official challenges, duels and account rankings belong to the online service.
