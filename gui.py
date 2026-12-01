"""Pygame GUI for Gomoku (Five in a Row) with Human vs AI and 2-Player modes."""

from typing import List, Optional, Tuple
import pygame

from game import (
    AI_PLAYER,
    BOARD_SIZE,
    HUMAN_PLAYER,
    Move,
    create_board,
    find_winning_line,
    get_best_move,
    is_board_full,
    is_valid_move,
    make_move,
)

CELL_SIZE = 38
MARGIN = 24
TOP_BAR_HEIGHT = 72
BOARD_PIXELS = BOARD_SIZE * CELL_SIZE
WINDOW_WIDTH = BOARD_PIXELS + MARGIN * 2
WINDOW_HEIGHT = BOARD_PIXELS + MARGIN * 2 + TOP_BAR_HEIGHT
STONE_RADIUS = 14

# Classic wooden board palette
BG_COLOR = (232, 196, 138)
HEADER_BG = (48, 39, 32)
HEADER_TEXT = (248, 244, 236)
SUBTEXT_COLOR = (196, 185, 170)
LINE_COLOR = (55, 42, 30)
BLACK_STONE = (24, 24, 24)
WHITE_STONE = (246, 246, 246)
WHITE_OUTLINE = (150, 150, 150)
LAST_MOVE_COLOR = (220, 68, 55)
WIN_HIGHLIGHT_COLOR = (52, 199, 89)
HOVER_CELL_COLOR = (255, 255, 255, 45)

DIFFICULTY_NAMES = {2: "Easy (D2)", 3: "Medium (D3)", 4: "Hard (D4)"}
DEPTH_KEY_MAP = {
    pygame.K_2: 2,
    pygame.K_3: 3,
    pygame.K_4: 4,
    pygame.K_KP2: 2,
    pygame.K_KP3: 3,
    pygame.K_KP4: 4,
}


def board_to_screen(row: int, col: int) -> Tuple[int, int]:
    """Return the pixel center of cell (row, col) on the Pygame surface."""
    x = MARGIN + col * CELL_SIZE + CELL_SIZE // 2
    y = TOP_BAR_HEIGHT + MARGIN + row * CELL_SIZE + CELL_SIZE // 2
    return x, y


def screen_to_board(x: int, y: int) -> Optional[Move]:
    """Convert pixel coordinates to the clicked grid cell, or None if outside."""
    board_top = TOP_BAR_HEIGHT + MARGIN
    if not (
        MARGIN <= x < MARGIN + BOARD_PIXELS
        and board_top <= y < board_top + BOARD_PIXELS
    ):
        return None
    col = (x - MARGIN) // CELL_SIZE
    row = (y - board_top) // CELL_SIZE
    return row, col


class GomokuApp:
    """Interactive Pygame Gomoku application."""

    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Gomoku - Five in a Row")
        self.title_font = pygame.font.SysFont("segoeui", 24, bold=True)
        self.info_font = pygame.font.SysFont("segoeui", 15)
        self.clock = pygame.time.Clock()

        self.vs_ai = True
        self.ai_depth = 3
        self.reset_game()

    def reset_game(self) -> None:
        """Reset board state for a fresh match."""
        self.board = create_board()
        self.current_player = HUMAN_PLAYER  # Human (White) plays first in Human vs AI
        self.last_move: Optional[Move] = None
        self.winning_line: Optional[List[Move]] = None
        self.winner: Optional[str] = None
        self.is_draw = False
        self.ai_pending = False

    def _status_text(self) -> str:
        if self.winner == HUMAN_PLAYER:
            return "You Win! (White)" if self.vs_ai else "White Wins!"
        if self.winner == AI_PLAYER:
            return "AI Wins! (Black)" if self.vs_ai else "Black Wins!"
        if self.is_draw:
            return "Draw! Board is full."
        if self.vs_ai:
            if self.ai_pending:
                return "AI is thinking..."
            return "Your Turn (White)"
        return "White's Turn" if self.current_player == HUMAN_PLAYER else "Black's Turn"

    def _draw_header(self) -> None:
        pygame.draw.rect(self.screen, HEADER_BG, (0, 0, WINDOW_WIDTH, TOP_BAR_HEIGHT))
        status_surf = self.title_font.render(self._status_text(), True, HEADER_TEXT)
        self.screen.blit(status_surf, (20, 10))

        mode_label = f"Mode: {'Human vs AI' if self.vs_ai else '2 Players'}"
        diff_label = (
            f" | {DIFFICULTY_NAMES.get(self.ai_depth, f'D{self.ai_depth}')}"
            if self.vs_ai
            else ""
        )
        controls = f"{mode_label}{diff_label}   •   R: Restart  |  M: Mode  |  2/3/4: AI Depth"
        info_surf = self.info_font.render(controls, True, SUBTEXT_COLOR)
        self.screen.blit(info_surf, (20, 44))

    def _draw_board(self, hover_pos: Optional[Move]) -> None:
        self.screen.fill(BG_COLOR, (0, TOP_BAR_HEIGHT, WINDOW_WIDTH, WINDOW_HEIGHT - TOP_BAR_HEIGHT))

        # Simple 15x15 square cell grid (like a standard Tic-Tac-Toe grid)
        left = MARGIN
        top = TOP_BAR_HEIGHT + MARGIN
        right = left + BOARD_PIXELS
        bottom = top + BOARD_PIXELS

        # Hover highlight inside the hovered square + stone preview
        if hover_pos and not self.winner and not self.is_draw and not self.ai_pending:
            hr, hc = hover_pos
            if is_valid_move(self.board, hr, hc):
                cell_rect = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                cell_rect.fill(HOVER_CELL_COLOR)
                self.screen.blit(cell_rect, (left + hc * CELL_SIZE, top + hr * CELL_SIZE))

                hx, hy = board_to_screen(hr, hc)
                preview = pygame.Surface((STONE_RADIUS * 2, STONE_RADIUS * 2), pygame.SRCALPHA)
                color = (255, 255, 255, 110) if self.current_player == HUMAN_PLAYER else (24, 24, 24, 90)
                pygame.draw.circle(preview, color, (STONE_RADIUS, STONE_RADIUS), STONE_RADIUS)
                self.screen.blit(preview, (hx - STONE_RADIUS, hy - STONE_RADIUS))

        for i in range(BOARD_SIZE + 1):
            offset = i * CELL_SIZE
            width = 2 if i in (0, BOARD_SIZE) else 1
            pygame.draw.line(self.screen, LINE_COLOR, (left, top + offset), (right, top + offset), width)
            pygame.draw.line(self.screen, LINE_COLOR, (left + offset, top), (left + offset, bottom), width)

        # Stones
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                cell = self.board[r][c]
                if cell == ".":
                    continue
                cx, cy = board_to_screen(r, c)
                if cell == AI_PLAYER:
                    pygame.draw.circle(self.screen, BLACK_STONE, (cx, cy), STONE_RADIUS)
                else:
                    pygame.draw.circle(self.screen, WHITE_STONE, (cx, cy), STONE_RADIUS)
                    pygame.draw.circle(self.screen, WHITE_OUTLINE, (cx, cy), STONE_RADIUS, 1)

        # Last move indicator
        if self.last_move:
            lx, ly = board_to_screen(*self.last_move)
            pygame.draw.circle(self.screen, LAST_MOVE_COLOR, (lx, ly), 4)

        # Winning line highlight
        if self.winning_line:
            p1 = board_to_screen(*self.winning_line[0])
            p2 = board_to_screen(*self.winning_line[-1])
            pygame.draw.line(self.screen, WIN_HIGHLIGHT_COLOR, p1, p2, 4)
            for wr, wc in self.winning_line:
                wx, wy = board_to_screen(wr, wc)
                pygame.draw.circle(self.screen, WIN_HIGHLIGHT_COLOR, (wx, wy), STONE_RADIUS + 2, 2)

    def _apply_move(self, row: int, col: int, player: str) -> None:
        make_move(self.board, row, col, player)
        self.last_move = (row, col)

        win_line = find_winning_line(self.board, player)
        if win_line:
            self.winning_line = win_line
            self.winner = player
        elif is_board_full(self.board):
            self.is_draw = True
        else:
            self.current_player = AI_PLAYER if player == HUMAN_PLAYER else HUMAN_PLAYER

    def _handle_keydown(self, key: int) -> None:
        if key == pygame.K_r:
            self.reset_game()
        elif key == pygame.K_m:
            self.vs_ai = not self.vs_ai
            self.reset_game()
        elif key in DEPTH_KEY_MAP:
            self.ai_depth = DEPTH_KEY_MAP[key]

    def run(self) -> None:
        """Main GUI loop."""
        running = True
        while running:
            hover_pos = screen_to_board(*pygame.mouse.get_pos())
            self._draw_header()
            self._draw_board(hover_pos)
            pygame.display.flip()

            if self.ai_pending and not self.winner and not self.is_draw:
                pygame.event.pump()
                move = get_best_move(
                    self.board,
                    depth=self.ai_depth,
                    maximizing_player=True,
                    use_alphabeta=True,
                )
                if move:
                    self._apply_move(move[0], move[1], AI_PLAYER)
                self.ai_pending = False
                continue

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    self._handle_keydown(event.key)
                elif (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                    and not self.winner
                    and not self.is_draw
                    and not self.ai_pending
                ):
                    pos = screen_to_board(*event.pos)
                    if pos and is_valid_move(self.board, pos[0], pos[1]):
                        self._apply_move(pos[0], pos[1], self.current_player)
                        if self.vs_ai and not self.winner and not self.is_draw:
                            self.ai_pending = True

            self.clock.tick(60)

        pygame.quit()


def main() -> None:
    """Launch the Gomoku Pygame GUI."""
    GomokuApp().run()


if __name__ == "__main__":
    main()
