"""Unit tests for the Gomoku game engine and AI search."""

import unittest

import game


class TestGomokuEngine(unittest.TestCase):
    def test_create_board_dimensions_and_empty(self):
        board = game.create_board()
        self.assertEqual(len(board), game.BOARD_SIZE)
        self.assertTrue(all(len(row) == game.BOARD_SIZE for row in board))
        self.assertTrue(all(cell == game.EMPTY for row in board for cell in row))

    def test_make_move_validation(self):
        board = game.create_board()
        game.make_move(board, 7, 7, game.HUMAN_PLAYER)
        self.assertEqual(board[7][7], game.HUMAN_PLAYER)

        with self.assertRaises(ValueError):
            game.make_move(board, 7, 7, game.AI_PLAYER)
        with self.assertRaises(ValueError):
            game.make_move(board, -1, 0, game.AI_PLAYER)
        with self.assertRaises(ValueError):
            game.make_move(board, game.BOARD_SIZE, 0, game.AI_PLAYER)

    def test_check_winner_all_directions(self):
        directions = [
            (0, 1),   # horizontal
            (1, 0),   # vertical
            (1, 1),   # main diagonal
            (1, -1),  # anti-diagonal
        ]
        for dr, dc in directions:
            with self.subTest(direction=(dr, dc)):
                board = game.create_board()
                start_r, start_c = 5, 5
                for k in range(game.WIN_CONDITION):
                    game.make_move(board, start_r + k * dr, start_c + k * dc, game.AI_PLAYER)
                self.assertTrue(game.check_winner(board, game.AI_PLAYER))
                self.assertFalse(game.check_winner(board, game.HUMAN_PLAYER))
                line = game.find_winning_line(board, game.AI_PLAYER)
                self.assertIsNotNone(line)
                self.assertEqual(len(line), game.WIN_CONDITION)

    def test_four_in_a_row_is_not_a_win(self):
        board = game.create_board()
        for c in range(4):
            game.make_move(board, 7, 4 + c, game.HUMAN_PLAYER)
        self.assertFalse(game.check_winner(board, game.HUMAN_PLAYER))
        self.assertFalse(game.game_over(board))

    def test_draw_detection(self):
        board = game.create_board()
        # Checkerboard-like pattern with alternating 2-stone blocks cannot form 5 in a row
        for r in range(game.BOARD_SIZE):
            for c in range(game.BOARD_SIZE):
                symbol = game.AI_PLAYER if ((r // 2 + c // 2) % 2 == 0) else game.HUMAN_PLAYER
                board[r][c] = symbol
        # Break any accidental diagonal 5s just in case by alternating rows deterministically
        for r in range(game.BOARD_SIZE):
            for c in range(game.BOARD_SIZE):
                if (r % 4) < 2:
                    board[r][c] = game.AI_PLAYER if (c % 2 == 0) else game.HUMAN_PLAYER
                else:
                    board[r][c] = game.HUMAN_PLAYER if (c % 2 == 0) else game.AI_PLAYER

        self.assertFalse(game.check_winner(board, game.AI_PLAYER))
        self.assertFalse(game.check_winner(board, game.HUMAN_PLAYER))
        self.assertTrue(game.is_board_full(board))
        self.assertTrue(game.game_over(board))

    def test_candidate_moves_empty_board_returns_center(self):
        board = game.create_board()
        self.assertEqual(game.get_candidate_moves(board), [(7, 7)])

    def test_ai_takes_immediate_winning_move(self):
        board = game.create_board()
        for c in range(4):
            game.make_move(board, 7, 3 + c, game.AI_PLAYER)
        game.make_move(board, 8, 3, game.HUMAN_PLAYER)
        game.make_move(board, 8, 4, game.HUMAN_PLAYER)

        move = game.get_best_move(board, depth=2, maximizing_player=True, use_alphabeta=True)
        self.assertIn(move, {(7, 2), (7, 7)})

    def test_ai_blocks_opponent_four_in_a_row(self):
        board = game.create_board()
        # Human has an open 4: .OOOO. at row 7, cols 4..7 (blocked at col 3 -> forced at col 8)
        game.make_move(board, 7, 3, game.AI_PLAYER)
        for c in range(4, 8):
            game.make_move(board, 7, c, game.HUMAN_PLAYER)
        game.make_move(board, 6, 4, game.AI_PLAYER)

        move = game.get_best_move(board, depth=3, maximizing_player=True, use_alphabeta=True)
        self.assertEqual(move, (7, 8))

    def test_alphabeta_matches_minimax_on_forced_tactic(self):
        board = game.create_board()
        for c in range(4):
            game.make_move(board, 5, 5 + c, game.AI_PLAYER)
        game.make_move(board, 6, 5, game.HUMAN_PLAYER)

        mm_score, mm_move = game.minimax(board, depth=2, maximizing_player=True)
        ab_score, ab_move = game.alphabeta(
            board, depth=2, alpha=float("-inf"), beta=float("inf"), maximizing_player=True
        )
        self.assertEqual(mm_score, ab_score)
        self.assertIn(ab_move, {(5, 4), (5, 9)})
        self.assertIn(mm_move, {(5, 4), (5, 9)})


if __name__ == "__main__":
    unittest.main()
