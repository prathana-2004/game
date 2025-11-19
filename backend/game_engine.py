import chess
import chess.engine
import uuid
from typing import Dict, List, Optional

class ChessGameEngine:
    def __init__(self):
        self.games: Dict[str, Dict] = {}
        self.stockfish_path = "stockfish"  # Default path, can be configured
    
    def create_new_game(self, mode: str, player_color: str, difficulty: str) -> Dict:
        """Create a new chess game"""
        game_id = str(uuid.uuid4())
        board = chess.Board()
        
        game_state = {
            'game_id': game_id,
            'board': board,
            'mode': mode,
            'player_color': player_color,
            'difficulty': difficulty,
            'current_turn': 'white',
            'moves': [],
            'status': 'active',
            'result': None,
            'winner': None
        }
        
        self.games[game_id] = game_state
        return {
            'game_id': game_id,
            'fen': board.fen(),
            'mode': mode,
            'player_color': player_color,
            'difficulty': difficulty,
            'current_turn': 'white',
            'status': 'active'
        }
    
    def get_game_state(self, game_id: str) -> Dict:
        """Get current game state"""
        if game_id not in self.games:
            raise ValueError(f"Game {game_id} not found. The game may have expired or the server was restarted.")
        
        game = self.games[game_id]
        board = game['board']
        
        # Check game status
        status = self._check_game_status(board)
        game['status'] = status['status']
        game['result'] = status['result']
        game['winner'] = status['winner']
        
        return {
            'game_id': game_id,
            'fen': board.fen(),
            'mode': game['mode'],
            'player_color': game['player_color'],
            'difficulty': game['difficulty'],
            'current_turn': 'white' if board.turn else 'black',
            'status': game['status'],
            'result': game['result'],
            'winner': game['winner'],
            'moves': game['moves'],
            'is_check': board.is_check(),
            'is_checkmate': board.is_checkmate(),
            'is_stalemate': board.is_stalemate(),
            'is_draw': self._is_draw(board)
        }
    
    def make_move(self, game_id: str, move_uci: str) -> Dict:
        """Make a move on the board"""
        if game_id not in self.games:
            raise ValueError(f"Game {game_id} not found")
        
        game = self.games[game_id]
        board = game['board']
        
        try:
            move = chess.Move.from_uci(move_uci)
            
            # Double-check move is legal
            if move not in board.legal_moves:
                print(f"Illegal move attempted: {move_uci} on board {board.fen()}")
                print(f"Legal moves: {[m.uci() for m in list(board.legal_moves)[:10]]}")
                return {'error': f'Illegal move: {move_uci}', 'valid': False}
            
            # Validate move is pseudo-legal before pushing
            try:
                board.push(move)
            except ValueError as ve:
                print(f"Move validation error: {ve} for move {move_uci}")
                return {'error': f'Invalid move: {str(ve)}', 'valid': False}
            game['moves'].append(move_uci)
            
            # Check game status after move
            status = self._check_game_status(board)
            game['status'] = status['status']
            game['result'] = status['result']
            game['winner'] = status['winner']
            
            return {
                'valid': True,
                'move': move_uci,
                'fen': board.fen(),
                'current_turn': 'white' if board.turn else 'black',
                'status': game['status'],
                'result': game['result'],
                'winner': game['winner'],
                'is_check': board.is_check(),
                'is_checkmate': board.is_checkmate(),
                'is_stalemate': board.is_stalemate()
            }
        except ValueError:
            return {'error': 'Invalid move format', 'valid': False}
    
    def get_possible_moves(self, game_id: str, square: str) -> List[str]:
        """Get all possible moves for a piece on a given square"""
        if game_id not in self.games:
            raise ValueError(f"Game {game_id} not found")
        
        game = self.games[game_id]
        board = game['board']
        
        try:
            square_index = chess.parse_square(square)
            moves = []
            for move in board.legal_moves:
                if move.from_square == square_index:
                    moves.append(move.uci())
            return moves
        except ValueError:
            return []
    
    def get_all_possible_moves(self, game_id: str) -> Dict[str, List[str]]:
        """Get all possible moves for all pieces"""
        if game_id not in self.games:
            raise ValueError(f"Game {game_id} not found")
        
        game = self.games[game_id]
        board = game['board']
        
        all_moves = {}
        for move in board.legal_moves:
            from_square = chess.square_name(move.from_square)
            if from_square not in all_moves:
                all_moves[from_square] = []
            all_moves[from_square].append(move.uci())
        
        return all_moves
    
    def _is_draw(self, board: chess.Board) -> bool:
        """Check if the game is a draw"""
        return (board.is_stalemate() or 
                board.is_insufficient_material() or 
                board.is_seventyfive_moves() or 
                board.is_fivefold_repetition())
    
    def _check_game_status(self, board: chess.Board) -> Dict:
        """Check the current game status"""
        if board.is_checkmate():
            winner = 'black' if board.turn else 'white'
            return {
                'status': 'finished',
                'result': 'checkmate',
                'winner': winner
            }
        elif board.is_stalemate():
            return {
                'status': 'finished',
                'result': 'stalemate',
                'winner': None
            }
        elif board.is_insufficient_material():
            return {
                'status': 'finished',
                'result': 'insufficient_material',
                'winner': None
            }
        elif board.is_seventyfive_moves():
            return {
                'status': 'finished',
                'result': 'seventy_five_moves',
                'winner': None
            }
        elif board.is_fivefold_repetition():
            return {
                'status': 'finished',
                'result': 'repetition',
                'winner': None
            }
        else:
            return {
                'status': 'active',
                'result': None,
                'winner': None
            }

