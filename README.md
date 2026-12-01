# Gomoku AI (Five in a Row)

A Python implementation of **Gomoku** (15×15 Five in a Row) featuring a **Minimax + Alpha-Beta Pruning** AI opponent, a pattern-based board evaluator, a CLI mode, and a **Pygame** desktop interface.

## Features

- **Smart AI Search ([game.py](game.py)):**
  - Minimax with **Alpha-Beta pruning** and in-place make/unmake search (zero board deep-copies).
  - **Locality pruning** (`get_candidate_moves`) restricting search to empty cells within 2 squares of existing stones.
  - **Tactical move ordering** so strong threats and blocks are explored first.
  - **5-cell window heuristic** (`evaluate_board`) scoring open/closed 2-, 3-, 4-, and 5-in-a-row patterns plus center control.
- **Interactive Pygame GUI ([gui.py](gui.py)):**
  - Clean 15×15 square cell grid with cell hover preview.
  - Top status bar displaying turn state, AI thinking status, and game outcome.
  - **Last-move marker** and **winning 5-in-a-row highlight**.
  - Keyboard shortcuts:
    - `R` — Restart match
    - `M` — Toggle between **Human vs AI** and **2 Players**
    - `2` / `3` / `4` — Switch AI search depth (Easy / Medium / Hard)
- **CLI Mode ([game.py](game.py)):**
  - Play **Human vs AI** or watch **AI vs AI** directly in the terminal with input validation and draw detection.

## Project Structure

```text
.
├── game.py             # Game rules, heuristic evaluator, Minimax/Alpha-Beta AI, and CLI
├── gui.py              # Pygame graphical interface
├── tests/
│   └── test_game.py    # Unit tests for rules, win/draw detection, and AI tactics
├── requirements.txt    # Python dependencies (pygame)
├── .gitignore
├── LICENSE
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10+
- `pygame` (`>=2.6.1`)

### Installation

```bash
pip install -r requirements.txt
```

### Run the GUI

```bash
python gui.py
```

### Run the CLI

```bash
python game.py
```

### Run Tests

```bash
python -m unittest discover -s tests -v
```

## License

This project is licensed under the [MIT License](LICENSE).
