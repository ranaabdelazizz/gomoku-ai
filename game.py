"""Gomoku (Five in a Row) game engine, heuristics, search algorithms, and CLI."""

from typing import List, Optional, Tuple

BOARD_SIZE = 15
WIN_CONDITION = 5
EMPTY = "."
AI_PLAYER = "X"
HUMAN_PLAYER = "O"

WIN_SCORE = 1_000_000
PATTERN_WEIGHTS = {
    1: 1,
    2: 15,
    3: 200,
    4: 4_000,
    5: WIN_SCORE,
}

Board = List[List[str]]
Move = Tuple[int, int]

_DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _build_windows() -> Tuple[Tuple[Move, ...], ...]:
    """Precompute every 5-cell line segment on the board."""
    windows = []
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            for dr, dc in _DIRECTIONS:
                end_r = r + (WIN_CONDITION - 1) * dr
                end_c = c + (WIN_CONDITION - 1) * dc
                if 0 <= end_r < BOARD_SIZE and 0 <= end_c < BOARD_SIZE:
                    windows.append(
                        tuple((r + k * dr, c + k * dc) for k in range(WIN_CONDITION))
                    )
    return tuple(windows)


_WINDOWS = _build_windows()


def create_board() -> Board:
    """Return a fresh empty 15x15 Gomoku board."""
    return [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]


def print_board(board: Board) -> None:
    """Print the board to stdout with row and column coordinates."""
    print("   " + " ".join(f"{i:2}" for i in range(BOARD_SIZE)))
    for i, row in enumerate(board):
        print(f"{i:2}  " + "  ".join(row))
    print()


def is_within_bounds(row: int, col: int) -> bool:
    """Return True if (row, col) lies on the board."""
    return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE


def is_valid_move(board: Board, row: int, col: int) -> bool:
    """Return True if (row, col) is on the board and currently empty."""
    return is_within_bounds(row, col) and board[row][col] == EMPTY


def get_valid_moves(board: Board) -> List[Move]:
    """Return all empty coordinates on the board."""
    return [
        (r, c)
        for r in range(BOARD_SIZE)
        for c in range(BOARD_SIZE)
        if board[r][c] == EMPTY
    ]


def get_candidate_moves(board: Board, radius: int = 2) -> List[Move]:
    """Return empty cells within `radius` squares of existing stones.

    Falls back to the board center when the board is completely empty.
    """
    occupied = [
        (r, c)
        for r in range(BOARD_SIZE)
        for c in range(BOARD_SIZE)
        if board[r][c] != EMPTY
    ]
    if not occupied:
        center = BOARD_SIZE // 2
        return [(center, center)]

    candidates = set()
    for r, c in occupied:
        r_min = max(0, r - radius)
        r_max = min(BOARD_SIZE - 1, r + radius)
        c_min = max(0, c - radius)
        c_max = min(BOARD_SIZE - 1, c + radius)
        for nr in range(r_min, r_max + 1):
            for nc in range(c_min, c_max + 1):
                if board[nr][nc] == EMPTY:
                    candidates.add((nr, nc))
    return list(candidates)


def make_move(board: Board, row: int, col: int, player: str) -> None:
    """Place a stone for `player` at (row, col), raising ValueError if invalid."""
    if not is_valid_move(board, row, col):
        raise ValueError(f"Invalid move ({row}, {col})")
    board[row][col] = player


def find_winning_line(board: Board, player: str) -> Optional[List[Move]]:
    """Return the coordinates of the winning 5-in-a-row for `player`, or None."""
    for window in _WINDOWS:
        if all(board[r][c] == player for r, c in window):
            return list(window)
    return None


def check_winner(board: Board, player: str) -> bool:
    """Return True if `player` has 5 or more consecutive stones."""
    return find_winning_line(board, player) is not None


def is_board_full(board: Board) -> bool:
    """Return True if no empty cells remain on the board."""
    return all(cell != EMPTY for row in board for cell in row)


def game_over(board: Board) -> bool:
    """Return True if either player has won or the board is full."""
    return (
        check_winner(board, AI_PLAYER)
        or check_winner(board, HUMAN_PLAYER)
        or is_board_full(board)
    )


def evaluate_board(board: Board, maximizing_player_char: str = AI_PLAYER) -> int:
    """Score the board from `maximizing_player_char`'s perspective.

    Evaluates all 5-cell windows containing stones of only one color and adds a
    small center-control tie-breaker.
    """
    opponent = HUMAN_PLAYER if maximizing_player_char == AI_PLAYER else AI_PLAYER
    score = 0
    center = BOARD_SIZE // 2

    for window in _WINDOWS:
        ai_count = 0
        opp_count = 0
        for r, c in window:
            cell = board[r][c]
            if cell == maximizing_player_char:
                ai_count += 1
            elif cell == opponent:
                opp_count += 1

        if opp_count == 0 and ai_count > 0:
            score += PATTERN_WEIGHTS[ai_count]
        elif ai_count == 0 and opp_count > 0:
            # Slightly favor blocking opponent threats when scores are otherwise close.
            score -= int(PATTERN_WEIGHTS[opp_count] * 1.1)

    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            cell = board[r][c]
            if cell != EMPTY:
                centrality = (center - max(abs(r - center), abs(c - center)))
                if cell == maximizing_player_char:
                    score += centrality
                else:
                    score -= centrality

    return score


def _score_move_locally(board: Board, row: int, col: int, player: str) -> int:
    """Quickly estimate move priority for move ordering."""
    opponent = HUMAN_PLAYER if player == AI_PLAYER else AI_PLAYER
    center = BOARD_SIZE // 2
    priority = center - max(abs(row - center), abs(col - center))

    for dr, dc in _DIRECTIONS:
        for target, bonus in ((player, 3), (opponent, 2)):
            streak = 0
            for step in (-1, 1):
                for dist in range(1, WIN_CONDITION):
                    nr = row + dr * dist * step
                    nc = col + dc * dist * step
                    if not is_within_bounds(nr, nc) or board[nr][nc] != target:
                        break
                    streak += 1
            if streak >= 4:
                priority += 50_000 * bonus
            elif streak == 3:
                priority += 2_000 * bonus
            elif streak == 2:
                priority += 150 * bonus
            elif streak == 1:
                priority += 15 * bonus

    return priority


def _ordered_moves(board: Board, player: str) -> List[Move]:
    """Return candidate moves sorted descending by local tactical priority."""
    moves = get_candidate_moves(board)
    moves.sort(key=lambda m: _score_move_locally(board, m[0], m[1], player), reverse=True)
    return moves


def _terminal_score(board: Board, depth: int) -> Optional[int]:
    """Return exact terminal evaluation adjusted by depth, or None if non-terminal."""
    if check_winner(board, AI_PLAYER):
        return WIN_SCORE + depth
    if check_winner(board, HUMAN_PLAYER):
        return -(WIN_SCORE + depth)
    if is_board_full(board):
        return 0
    return None


def _search(
    board: Board,
    depth: int,
    alpha: float,
    beta: float,
    maximizing_player: bool,
    use_pruning: bool,
) -> Tuple[int, Optional[Move]]:
    """Shared Minimax / Alpha-Beta search using in-place move/unmake."""
    terminal = _terminal_score(board, depth)
    if terminal is not None:
        return terminal, None
    if depth == 0:
        return evaluate_board(board, AI_PLAYER), None

    player = AI_PLAYER if maximizing_player else HUMAN_PLAYER
    moves = _ordered_moves(board, player)
    best_move: Optional[Move] = moves[0] if moves else None

    if maximizing_player:
        best_eval = float("-inf")
        for r, c in moves:
            board[r][c] = AI_PLAYER
            eval_score, _ = _search(board, depth - 1, alpha, beta, False, use_pruning)
            board[r][c] = EMPTY

            if eval_score > best_eval:
                best_eval = eval_score
                best_move = (r, c)
            if use_pruning:
                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break
        return int(best_eval), best_move

    best_eval = float("inf")
    for r, c in moves:
        board[r][c] = HUMAN_PLAYER
        eval_score, _ = _search(board, depth - 1, alpha, beta, True, use_pruning)
        board[r][c] = EMPTY

        if eval_score < best_eval:
            best_eval = eval_score
            best_move = (r, c)
        if use_pruning:
            beta = min(beta, eval_score)
            if beta <= alpha:
                break
    return int(best_eval), best_move


def minimax(board: Board, depth: int, maximizing_player: bool) -> Tuple[int, Optional[Move]]:
    """Run plain Minimax search on `board` up to `depth` plies."""
    return _search(board, depth, float("-inf"), float("inf"), maximizing_player, use_pruning=False)


def alphabeta(
    board: Board,
    depth: int,
    alpha: float,
    beta: float,
    maximizing_player: bool,
) -> Tuple[int, Optional[Move]]:
    """Run Minimax search with Alpha-Beta pruning up to `depth` plies."""
    return _search(board, depth, alpha, beta, maximizing_player, use_pruning=True)


def get_best_move(
    board: Board,
    depth: int = 3,
    maximizing_player: bool = True,
    use_alphabeta: bool = True,
) -> Optional[Move]:
    """Return the AI's chosen move for the given board state."""
    if use_alphabeta:
        _, move = alphabeta(board, depth, float("-inf"), float("inf"), maximizing_player)
    else:
        _, move = minimax(board, depth, maximizing_player)
    return move


def _prompt_human_move(board: Board) -> Optional[Move]:
    """Prompt the CLI user until a valid move is entered or the user quits."""
    while True:
        raw = input("Enter row and col (e.g. '7 7'), or 'q' to quit: ").strip()
        if raw.lower() in {"q", "quit", "exit"}:
            return None

        parts = raw.replace(",", " ").split()
        if len(parts) != 2:
            print("Please enter two numbers separated by a space (e.g. 7 7).")
            continue

        try:
            row, col = int(parts[0]), int(parts[1])
        except ValueError:
            print("Invalid numbers. Please enter integers between 0 and 14.")
            continue

        if not is_valid_move(board, row, col):
            print(f"Cell ({row}, {col}) is out of bounds or already occupied.")
            continue

        return row, col


def human_vs_ai(depth: int = 3) -> None:
    """Run an interactive CLI Human vs AI game."""
    board = create_board()
    print_board(board)

    while not game_over(board):
        move = _prompt_human_move(board)
        if move is None:
            print("Game exited.")
            return

        make_move(board, move[0], move[1], HUMAN_PLAYER)
        print_board(board)

        if check_winner(board, HUMAN_PLAYER):
            print("You win!")
            return
        if is_board_full(board):
            print("It's a draw!")
            return

        print("AI is thinking...")
        ai_move = get_best_move(board, depth=depth, maximizing_player=True, use_alphabeta=True)
        if ai_move:
            make_move(board, ai_move[0], ai_move[1], AI_PLAYER)
            print(f"AI plays at {ai_move}")
            print_board(board)

        if check_winner(board, AI_PLAYER):
            print("AI wins!")
            return
        if is_board_full(board):
            print("It's a draw!")
            return


def ai_vs_ai(depth: int = 2) -> None:
    """Run a CLI AI vs AI demonstration match."""
    board = create_board()
    print_board(board)

    turn = AI_PLAYER
    while not game_over(board):
        maximizing = turn == AI_PLAYER
        move = get_best_move(
            board,
            depth=depth,
            maximizing_player=maximizing,
            use_alphabeta=True,
        )
        if move is None:
            break

        make_move(board, move[0], move[1], turn)
        print(f"{turn} plays at {move}")
        print_board(board)

        if check_winner(board, turn):
            print(f"{turn} wins!")
            return
        if is_board_full(board):
            print("It's a draw!")
            return

        turn = HUMAN_PLAYER if turn == AI_PLAYER else AI_PLAYER


def main() -> None:
    """CLI entry point."""
    mode = input("Choose mode (1 = Human vs AI, 2 = AI vs AI): ").strip()
    if mode == "1":
        human_vs_ai()
    elif mode == "2":
        ai_vs_ai()
    else:
        print("Invalid mode. Choose 1 or 2.")


if __name__ == "__main__":
    main()
