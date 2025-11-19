import chess
import chess.engine
import random
import numpy as np
from typing import Dict, List, Optional, Tuple

class ChessAgent:
    """Base class for chess agents"""
    def __init__(self, piece_types: List[chess.PieceType], name: str):
        self.piece_types = piece_types
        self.name = name
    
    def get_piece_moves(self, board: chess.Board, piece_type: chess.PieceType) -> List[chess.Move]:
        """Get all moves for a specific piece type"""
        moves = []
        for move in board.legal_moves:
            piece = board.piece_at(move.from_square)
            if piece and piece.piece_type == piece_type:
                moves.append(move)
        return moves
    
    def evaluate_move(self, board: chess.Board, move: chess.Move, depth: int = 0) -> float:
        """Evaluate a move using advanced heuristics with aggressive winning focus"""
        board.push(move)
        
        # PRIORITY 1: Immediate checkmate - highest priority
        if board.is_checkmate():
            board.pop()
            return 1000000 - (depth * 100)  # Massive bonus, prefer faster wins
        
        # PRIORITY 2: Avoid stalemate
        if board.is_stalemate():
            board.pop()
            return -10000  # Heavy penalty for stalemate
        
        # PRIORITY 3: Check for forced mate sequences (look ahead)
        forced_mate_score = self._check_forced_mate(board, depth)
        if forced_mate_score > 0:
            board.pop()
            return forced_mate_score
        
        # PRIORITY 4: Material advantage (with aggressive bonuses)
        material_score = self._calculate_material(board)
        
        # PRIORITY 5: Tactical opportunities (captures, threats)
        tactical_score = self._calculate_tactics(board)
        
        # PRIORITY 6: Check bonus (aggressive)
        check_score = 200 if board.is_check() else 0
        
        # PRIORITY 7: Advanced position evaluation
        position_score = self._calculate_advanced_position(board, move)
        
        # PRIORITY 8: King safety
        king_safety = self._calculate_king_safety(board)
        
        # PRIORITY 9: Piece activity and control
        activity_score = self._calculate_piece_activity(board)
        
        board.pop()
        
        # Combine with emphasis on winning factors
        total_score = (
            material_score * 1.5 +  # Material is very important
            tactical_score * 2.0 +  # Tactics win games
            check_score * 1.0 +
            position_score * 0.8 +
            king_safety * 0.6 +
            activity_score * 0.5
        )
        
        return total_score
    
    def _check_forced_mate(self, board: chess.Board, depth: int, max_depth: int = 2) -> float:
        """Check if this move leads to a forced mate sequence"""
        if depth >= max_depth:
            return 0
        
        # Check if opponent is in checkmate
        if board.is_checkmate():
            return 500000 - (depth * 1000)  # Huge bonus for forced mate
        
        # Check if we can force checkmate soon
        if board.is_check():
            # Look for immediate mate threats
            for next_move in board.legal_moves:
                board.push(next_move)
                if board.is_checkmate():
                    board.pop()
                    return 200000 - (depth * 500)  # Strong forced mate sequence
                board.pop()
        
        return 0
    
    def _calculate_piece_activity(self, board: chess.Board) -> float:
        """Calculate piece activity and control of key squares"""
        activity = 0.0
        center_squares = [chess.E4, chess.E5, chess.D4, chess.D5]
        
        for square in center_squares:
            if board.attackers(board.turn, square):
                activity += 2.0
        
        # Count active pieces (pieces with many legal moves)
        for move in list(board.legal_moves)[:20]:  # Sample moves
            activity += 0.1
        
        return activity
    
    def _calculate_material(self, board: chess.Board) -> float:
        """Calculate material difference with piece values"""
        piece_values = {
            chess.PAWN: 100,
            chess.KNIGHT: 320,
            chess.BISHOP: 330,
            chess.ROOK: 500,
            chess.QUEEN: 900,
            chess.KING: 20000
        }
        
        white_material = sum(piece_values.get(piece.piece_type, 0) 
                           for piece in board.piece_map().values() 
                           if piece.color == chess.WHITE)
        black_material = sum(piece_values.get(piece.piece_type, 0) 
                            for piece in board.piece_map().values() 
                            if piece.color == chess.BLACK)
        
        # Return from current player's perspective
        if board.turn == chess.WHITE:
            return (white_material - black_material) / 100.0
        else:
            return (black_material - white_material) / 100.0
    
    def _calculate_advanced_position(self, board: chess.Board, move: chess.Move) -> float:
        """Advanced positional evaluation"""
        score = 0.0
        
        # Center control
        center_squares = [chess.E4, chess.E5, chess.D4, chess.D5, 
                         chess.E3, chess.E6, chess.D3, chess.D6]
        if move.to_square in center_squares:
            score += 0.5
        
        # Piece-square tables (simplified)
        piece = board.piece_at(move.to_square)
        if piece:
            # Encourage centralization
            rank = chess.square_rank(move.to_square)
            file = chess.square_file(move.to_square)
            center_dist = abs(rank - 3.5) + abs(file - 3.5)
            score += (7 - center_dist) * 0.1
        
        # Mobility bonus
        board.push(move)
        mobility = len(list(board.legal_moves))
        board.pop()
        score += mobility * 0.05
        
        # Pawn structure
        if piece and piece.piece_type == chess.PAWN:
            score += self._evaluate_pawn_structure(board, move.to_square)
        
        return score
    
    def _evaluate_pawn_structure(self, board: chess.Board, square: int) -> float:
        """Evaluate pawn structure"""
        score = 0.0
        file = chess.square_file(square)
        
        # Check for doubled pawns
        for rank in range(8):
            sq = chess.square(file, rank)
            piece = board.piece_at(sq)
            if piece and piece.piece_type == chess.PAWN and piece.color == board.turn:
                score -= 0.3  # Penalty for doubled pawns
        
        # Check for isolated pawns
        adjacent_files = [file - 1, file + 1]
        has_adjacent_pawn = False
        for adj_file in adjacent_files:
            if 0 <= adj_file < 8:
                for rank in range(8):
                    sq = chess.square(adj_file, rank)
                    piece = board.piece_at(sq)
                    if piece and piece.piece_type == chess.PAWN and piece.color == board.turn:
                        has_adjacent_pawn = True
                        break
        
        if not has_adjacent_pawn:
            score -= 0.5  # Penalty for isolated pawn
        
        return score
    
    def _calculate_king_safety(self, board: chess.Board) -> float:
        """Calculate king safety"""
        score = 0.0
        king_square = board.king(board.turn)
        
        if king_square is not None:
            # Count attackers near king
            attackers = 0
            for square in chess.SQUARES:
                piece = board.piece_at(square)
                if piece and piece.color != board.turn:
                    # Check if piece can attack king
                    if king_square in board.attacks(square):
                        attackers += 1
            
            score -= attackers * 10  # Penalty for king being attacked
        
        return score
    
    def _calculate_tactics(self, board: chess.Board) -> float:
        """Calculate tactical opportunities - aggressive and winning-focused"""
        score = 0.0
        
        # Check for captures (prioritize higher value captures)
        best_capture_value = 0
        for move in board.legal_moves:
            if board.is_capture(move):
                captured = board.piece_at(move.to_square)
                if captured:
                    piece_values = {
                        chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
                        chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 100
                    }
                    capture_value = piece_values.get(captured.piece_type, 0)
                    best_capture_value = max(best_capture_value, capture_value)
                    
                    # Bonus for capturing with lower value piece
                    attacker = board.piece_at(move.from_square)
                    if attacker:
                        attacker_value = piece_values.get(attacker.piece_type, 0)
                        if capture_value > attacker_value:
                            score += (capture_value - attacker_value) * 2  # Huge bonus for winning trades
        
        score += best_capture_value * 1.5
        
        # Check for discovered attacks and pins
        for move in board.legal_moves:
            # Check if move creates a discovered check
            if not board.is_capture(move):
                test_board = board.copy()
                test_board.push(move)
                if test_board.is_check():
                    score += 3.0  # Bonus for discovered check
        
        # Check for forks (attacking multiple pieces)
        for move in board.legal_moves:
            test_board = board.copy()
            test_board.push(move)
            attacked_pieces = 0
            for square in chess.SQUARES:
                piece = test_board.piece_at(square)
                if piece and piece.color != test_board.turn:
                    if square in test_board.attacks(move.to_square):
                        attacked_pieces += 1
            if attacked_pieces >= 2:
                score += 5.0  # Bonus for forks
        
        return score
    
    def _calculate_position(self, board: chess.Board, move: chess.Move) -> float:
        """Legacy position calculation (kept for compatibility)"""
        return self._calculate_advanced_position(board, move)
    
    def propose_move(self, board: chess.Board, depth: int = 0) -> Optional[Tuple[chess.Move, float]]:
        """Propose the best move for this agent's pieces"""
        # Create a copy to avoid state issues
        board_copy = board.copy()
        
        if not board_copy.legal_moves:
            return None
        
        best_move = None
        best_score = float('-inf')
        
        # Get moves for this agent's piece types
        relevant_moves = []
        for move in board_copy.legal_moves:
            piece = board_copy.piece_at(move.from_square)
            if piece and piece.piece_type in self.piece_types:
                relevant_moves.append(move)
        
        # If no moves for this agent's pieces, evaluate all moves
        if not relevant_moves:
            relevant_moves = list(board_copy.legal_moves)
        
        # Evaluate each move with lookahead
        for move in relevant_moves:
            try:
                score = self.evaluate_move(board_copy, move, depth)
                if score > best_score:
                    best_score = score
                    best_move = move
            except Exception as e:
                print(f"Error evaluating move {move.uci()}: {e}")
                continue
        
        if best_move and best_move in board_copy.legal_moves:
            return (best_move, best_score)
        return None

class PawnAgent(ChessAgent):
    """Agent specialized in pawn moves"""
    def __init__(self):
        super().__init__([chess.PAWN], "Pawn Agent")
    
    def evaluate_move(self, board: chess.Board, move: chess.Move, depth: int = 0) -> float:
        """Enhanced pawn evaluation"""
        base_score = super().evaluate_move(board, move, depth)
        
        # Pawn promotion bonus
        if move.promotion:
            base_score += 800  # Huge bonus for promotion
        
        # Pawn advancement
        rank = chess.square_rank(move.to_square)
        if board.turn == chess.WHITE:
            base_score += rank * 2  # Encourage advancement
        else:
            base_score += (7 - rank) * 2
        
        # Pawn captures
        if board.is_capture(move):
            base_score += 5
        
        # Passed pawn bonus
        if self._is_passed_pawn(board, move.to_square):
            base_score += 10
        
        return base_score
    
    def _is_passed_pawn(self, board: chess.Board, square: int) -> bool:
        """Check if pawn is passed (no enemy pawns in front)"""
        piece = board.piece_at(square)
        if not piece or piece.piece_type != chess.PAWN:
            return False
        
        file = chess.square_file(square)
        rank = chess.square_rank(square)
        enemy_color = not piece.color
        
        # Check files adjacent and same
        for check_file in [file - 1, file, file + 1]:
            if 0 <= check_file < 8:
                if piece.color == chess.WHITE:
                    # Check ranks ahead
                    for check_rank in range(rank + 1, 8):
                        sq = chess.square(check_file, check_rank)
                        p = board.piece_at(sq)
                        if p and p.piece_type == chess.PAWN and p.color == enemy_color:
                            return False
                else:
                    # Check ranks behind
                    for check_rank in range(0, rank):
                        sq = chess.square(check_file, check_rank)
                        p = board.piece_at(sq)
                        if p and p.piece_type == chess.PAWN and p.color == enemy_color:
                            return False
        
        return True

class KingQueenAgent(ChessAgent):
    """Agent specialized in king and queen moves"""
    def __init__(self):
        super().__init__([chess.KING, chess.QUEEN], "King & Queen Agent")
    
    def evaluate_move(self, board: chess.Board, move: chess.Move, depth: int = 0) -> float:
        """Enhanced king/queen evaluation"""
        base_score = super().evaluate_move(board, move, depth)
        
        piece = board.piece_at(move.from_square)
        if piece:
            if piece.piece_type == chess.QUEEN:
                # Queen mobility and centralization
                board.push(move)
                queen_moves = len([m for m in board.legal_moves 
                                 if board.piece_at(m.from_square) and 
                                 board.piece_at(m.from_square).piece_type == chess.QUEEN])
                board.pop()
                base_score += queen_moves * 0.2
                
                # Queen centralization
                rank = chess.square_rank(move.to_square)
                file = chess.square_file(move.to_square)
                center_dist = abs(rank - 3.5) + abs(file - 3.5)
                base_score += (7 - center_dist) * 0.3
            
            elif piece.piece_type == chess.KING:
                # King safety
                if board.is_check():
                    base_score += 50  # Get out of check
                
                # Castling bonus
                if move.from_square == chess.E1 and move.to_square in [chess.G1, chess.C1]:
                    base_score += 3
                elif move.from_square == chess.E8 and move.to_square in [chess.G8, chess.C8]:
                    base_score += 3
                
                # Endgame: king activity
                if self._is_endgame(board):
                    rank = chess.square_rank(move.to_square)
                    file = chess.square_file(move.to_square)
                    center_dist = abs(rank - 3.5) + abs(file - 3.5)
                    base_score += (7 - center_dist) * 0.5
        
        return base_score
    
    def _is_endgame(self, board: chess.Board) -> bool:
        """Check if position is endgame"""
        queens = sum(1 for p in board.piece_map().values() if p.piece_type == chess.QUEEN)
        return queens == 0

class RookKnightBishopAgent(ChessAgent):
    """Agent specialized in rook, knight, and bishop moves"""
    def __init__(self):
        super().__init__([chess.ROOK, chess.KNIGHT, chess.BISHOP], "Rook, Knight, Bishop Agent")
    
    def evaluate_move(self, board: chess.Board, move: chess.Move, depth: int = 0) -> float:
        """Enhanced rook/knight/bishop evaluation"""
        base_score = super().evaluate_move(board, move, depth)
        
        piece = board.piece_at(move.from_square)
        if piece:
            # Piece mobility
            board.push(move)
            piece_moves = len([m for m in board.legal_moves 
                             if m.from_square == move.to_square])
            board.pop()
            base_score += piece_moves * 0.1
            
            # Capture value
            if board.is_capture(move):
                captured_piece = board.piece_at(move.to_square)
                piece_values = {
                    chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
                    chess.ROOK: 5, chess.QUEEN: 9
                }
                base_score += piece_values.get(captured_piece.piece_type, 0) * 2
            
            # Piece development
            if piece.piece_type in [chess.KNIGHT, chess.BISHOP]:
                if move.from_square in [chess.B1, chess.G1, chess.C1, chess.F1, 
                                        chess.B8, chess.G8, chess.C8, chess.F8]:
                    base_score += 1
        
        return base_score

class Arbitrator:
    """Arbitrator that chooses the best move from agent proposals - Enhanced for maximum strength"""
    def __init__(self):
        self.agents = [
            PawnAgent(),
            KingQueenAgent(),
            RookKnightBishopAgent()
        ]
        self._stockfish_path = "stockfish"
        # Make Stockfish extremely strong even on "easy" and brutally strong on "hard"
        self._stockfish_time = {
            'easy': 2.0,   # Longer thinking time even on easy
            'hard': 4.5    # Brutal depth on hard for instant conversions
        }
        self._stockfish_depth = {
            'easy': 22,    # Deep analysis even on easy
            'hard': 34     # Maximum depth search on hard
        }
    
    def arbitrate(self, board: chess.Board, difficulty: str = 'hard') -> Optional[Tuple[chess.Move, Dict]]:
        """
        Arbitrate between agent proposals and select best move using Stockfish evaluation.
        Enhanced for maximum effectiveness and immediate wins.
        Follows the architecture: Multi-Agent Layer -> Arbitration Layer -> Output
        """
        difficulty = difficulty.lower()
        
        # Create a copy to avoid state issues
        board_copy = board.copy()
        
        # Validate board has legal moves
        if not board_copy.legal_moves:
            return None
        
        # STEP 0: IMMEDIATE WIN DETECTION - Check for checkmate moves first
        print("Arbitrator: Checking for immediate winning moves...")
        immediate_win = self._find_immediate_checkmate(board_copy)
        if immediate_win:
            print(f"Arbitrator: Found immediate checkmate! {immediate_win.uci()}")
            # Still get agent proposals for UI display
            agent_proposals = self._get_all_agent_proposals(board_copy)
            all_proposals = {}
            if agent_proposals:
                # Evaluate agent proposals quickly
                try:
                    stockfish_scores = self._evaluate_proposals_with_stockfish(board_copy, agent_proposals, difficulty)
                    for agent_name, proposal_data in agent_proposals.items():
                        move = proposal_data['move']
                        agent_score = proposal_data['agent_score']
                        stockfish_score = stockfish_scores.get(agent_name, None)
                        combined = agent_score + (stockfish_score * 0.1 if stockfish_score else 0)
                        all_proposals[agent_name] = {
                            'move': move.uci(),
                            'agent_score': round(agent_score, 2),
                            'stockfish_score': stockfish_score,
                            'combined_score': round(combined, 2),
                            'status': 'proposed',
                            'filtered': False
                        }
                except:
                    pass
            
            # Add immediate checkmate as the selected proposal
            all_proposals['Immediate Checkmate'] = {
                'move': immediate_win.uci(),
                'agent_score': 10000.0,
                'stockfish_score': 20000,
                'combined_score': 30000.0,
                'status': 'selected',
                'filtered': False
            }
            
            return (immediate_win, {
                'selected_agent': 'Immediate Checkmate',
                'all_proposals': all_proposals,
                'arbitration_method': 'Direct Win Detection',
                'proposal_count': len(all_proposals),
                'agent_names': list(all_proposals.keys())
            })
        
        # STEP 1: MULTI-AGENT LAYER - Always get proposals from all specialized agents
        print("Arbitrator: Getting proposals from all agents...")
        proposals = self._get_all_agent_proposals(board_copy)
        
        # STEP 2: Get Stockfish's optimal move (for comparison)
        print("Arbitrator: Getting Stockfish optimal move...")
        stockfish_move = self._get_stockfish_optimal_move(board_copy, difficulty)
        
        # Check for forced mate sequences using Stockfish
        forced_mate = self._find_forced_mate_sequence(board_copy, difficulty)
        
        # Initialize stockfish_scores
        stockfish_scores = {}
        
        # If we have agent proposals, evaluate them with Stockfish
        if proposals:
            print(f"Arbitrator: Evaluating {len(proposals)} agent proposals with Stockfish...")
            try:
                stockfish_scores = self._evaluate_proposals_with_stockfish(board_copy, proposals, difficulty)
                
                # Add Stockfish's direct move as a proposal if it's different from agent proposals
                if stockfish_move:
                    stockfish_move_uci = stockfish_move.uci()
                    # Check if any agent already proposed this move
                    stockfish_already_proposed = any(
                        prop_data['move'].uci() == stockfish_move_uci 
                        for prop_data in proposals.values()
                    )
                    
                    if not stockfish_already_proposed:
                        # Evaluate Stockfish's move
                        try:
                            test_board = board_copy.copy()
                            test_board.push(stockfish_move)
                            with chess.engine.SimpleEngine.popen_uci(self._stockfish_path) as engine:
                                try:
                                    engine.configure({"Skill Level": 20, "UCI_LimitStrength": False})
                                except:
                                    pass
                                limit = chess.engine.Limit(time=0.5, depth=15)
                                info = engine.analyse(test_board, limit)
                                if 'score' in info:
                                    score_obj = info['score']
                                    if score_obj.is_mate():
                                        mate_score = score_obj.mate()
                                        sf_score = 20000 - (abs(mate_score) * 100) if mate_score > 0 else -20000 + (abs(mate_score) * 100)
                                    else:
                                        sf_score = score_obj.score()
                                        if board_copy.turn == chess.BLACK:
                                            sf_score = -sf_score
                                else:
                                    sf_score = 0
                        except:
                            sf_score = 1000  # Default high score for Stockfish direct move
                        
                        proposals['Stockfish (Primary)'] = {
                            'move': stockfish_move,
                            'agent_score': 0,  # Stockfish doesn't use agent scoring
                            'stockfish_score': sf_score
                        }
                        stockfish_scores['Stockfish (Primary)'] = sf_score
                
                # Add forced mate as a proposal if found
                if forced_mate:
                    forced_mate_uci = forced_mate.uci()
                    forced_already_proposed = any(
                        prop_data['move'].uci() == forced_mate_uci 
                        for prop_data in proposals.values()
                    )
                    if not forced_already_proposed:
                        proposals['Forced Mate Sequence'] = {
                            'move': forced_mate,
                            'agent_score': 5000,
                            'stockfish_score': 15000
                        }
                        stockfish_scores['Forced Mate Sequence'] = 15000
                
            except Exception as e:
                print(f"Arbitrator: Error evaluating proposals: {e}")
                stockfish_scores = {}
        
        # If no agent proposals, use fallback
        if not proposals:
            print("Arbitrator: No agent proposals, using fallback")
            return self._fallback_move(board_copy, difficulty)
        
        # STEP 3: ARBITRATION LAYER - Evaluate proposals using Stockfish (if not already done)
        evaluated_proposals = {}
        
        try:
            # Use Stockfish to evaluate each agent's proposal (if not already evaluated)
            if not stockfish_scores:
                print(f"Arbitrator: Evaluating {len(proposals)} proposals with Stockfish...")
                stockfish_scores = self._evaluate_proposals_with_stockfish(board_copy, proposals, difficulty)
            
            # Combine agent scores with Stockfish evaluation
            for agent_name, proposal_data in proposals.items():
                move = proposal_data['move']
                agent_score = proposal_data['agent_score']
                stockfish_score = stockfish_scores.get(agent_name, None)
                
                # Weighted combination: Stockfish evaluation is primary, agent score is secondary
                # Enhanced to prioritize winning moves aggressively
                if stockfish_score is not None:
                    # Stockfish score is in centipawns (positive = good for white, negative = good for black)
                    # Adjust based on whose turn it is
                    if board_copy.turn == chess.WHITE:
                        base_score = stockfish_score
                    else:
                        base_score = -stockfish_score  # Invert for black
                    
                    # Aggressive weighting: Stockfish is 90%, agent is 10%
                    # But if Stockfish shows a winning position, prioritize it even more
                    if abs(stockfish_score) > 500:  # Significant advantage
                        combined_score = base_score * 1.2 + (agent_score * 0.05)  # Even more weight on Stockfish
                    elif abs(stockfish_score) > 200:  # Moderate advantage
                        combined_score = base_score * 1.1 + (agent_score * 0.08)
                    else:
                        combined_score = base_score + (agent_score * 0.1)  # Standard weighting
                    
                    # Bonus for moves that lead to check
                    test_board = board_copy.copy()
                    test_board.push(move)
                    if test_board.is_check():
                        combined_score += 50  # Bonus for checks
                    if test_board.is_checkmate():
                        combined_score += 10000  # Massive bonus for checkmate
                    
                    # Penalize drawish moves (avoid draws at all costs)
                    if test_board.is_stalemate():
                        combined_score -= 5000  # Heavy penalty for stalemate
                    if test_board.is_repetition(3):
                        combined_score -= 2000  # Penalty for threefold repetition
                    if test_board.is_insufficient_material():
                        combined_score -= 1000  # Penalty for insufficient material draws
                    
                    evaluated_proposals[agent_name] = {
                        'move': move,
                        'agent_score': agent_score,
                        'stockfish_score': stockfish_score,
                        'combined_score': combined_score
                    }
                    print(f"  {agent_name}: {move.uci()} - Stockfish: {stockfish_score}, Combined: {combined_score:.2f}")
                else:
                    # If Stockfish evaluation failed, use agent score only
                    # But still check for tactical advantages
                    test_board = board_copy.copy()
                    test_board.push(move)
                    tactical_bonus = 0
                    if test_board.is_check():
                        tactical_bonus += 50
                    if test_board.is_checkmate():
                        tactical_bonus += 10000
                    
                    evaluated_proposals[agent_name] = {
                        'move': move,
                        'agent_score': agent_score,
                        'stockfish_score': None,
                        'combined_score': agent_score + tactical_bonus
                    }
                    print(f"  {agent_name}: {move.uci()} - Agent only: {agent_score:.2f} (Stockfish failed, tactical: {tactical_bonus})")
        
        except Exception as e:
            print(f"Arbitrator: Stockfish evaluation error: {e}, using agent scores only")
            # Fallback to agent scores if Stockfish fails
            for agent_name, proposal_data in proposals.items():
                evaluated_proposals[agent_name] = {
                    'move': proposal_data['move'],
                    'agent_score': proposal_data['agent_score'],
                    'stockfish_score': None,
                    'combined_score': proposal_data['agent_score']
                }
        
        # Snapshot every evaluated proposal before filtering so UI can show all agents
        proposal_snapshot = {}
        for agent_name, proposal_data in evaluated_proposals.items():
            move_san = proposal_data['move'].uci() if proposal_data['move'] else None
            proposal_snapshot[agent_name] = {
                'move': move_san,
                'agent_score': round(proposal_data['agent_score'], 2) if isinstance(proposal_data['agent_score'], (int, float)) else proposal_data['agent_score'],
                'stockfish_score': proposal_data['stockfish_score'],
                'combined_score': round(proposal_data['combined_score'], 2) if isinstance(proposal_data['combined_score'], (int, float)) else proposal_data['combined_score'],
                'filtered': False,
                'filtered_reason': None,
                'status': 'proposed'
            }

        # STEP 4: Select best proposal based on combined scores, avoiding draws
        if not evaluated_proposals:
            print("Arbitrator: No evaluated proposals, using fallback")
            return self._fallback_move(board_copy, difficulty)
        
        # Filter out moves that lead to draws
        non_draw_proposals = {}
        for agent_name, proposal_data in evaluated_proposals.items():
            move = proposal_data['move']
            test_board = board_copy.copy()
            test_board.push(move)
            
            # Skip moves that lead to draws
            if test_board.is_stalemate() or test_board.is_repetition(3):
                print(f"  Skipping {agent_name}'s move {move.uci()} - leads to draw")
                continue
            
            non_draw_proposals[agent_name] = proposal_data
        
        # Mark proposals filtered out for draw avoidance
        for filtered_name in set(evaluated_proposals.keys()) - set(non_draw_proposals.keys()):
            if filtered_name in proposal_snapshot:
                proposal_snapshot[filtered_name]['filtered'] = True
                proposal_snapshot[filtered_name]['filtered_reason'] = 'draw_avoidance'
                proposal_snapshot[filtered_name]['status'] = 'filtered'

        # If we have non-draw moves, use them; otherwise use all moves (last resort)
        proposals_to_use = non_draw_proposals if non_draw_proposals else evaluated_proposals
        
        # Select the proposal with the highest combined score
        best_agent = max(proposals_to_use.items(), key=lambda x: x[1]['combined_score'])
        best_agent_name = best_agent[0]
        best_move = best_agent[1]['move']
        
        # Final validation
        if best_move and best_move in board_copy.legal_moves:
            print(f"Arbitrator: Selected {best_agent_name} with move {best_move.uci()} (draw avoidance: {len(non_draw_proposals) > 0})")
            
            # Mark the winning agent as selected
            if best_agent_name in proposal_snapshot:
                proposal_snapshot[best_agent_name]['status'] = 'selected'
                proposal_snapshot[best_agent_name]['filtered'] = False
                proposal_snapshot[best_agent_name]['filtered_reason'] = None
            
            return (best_move, {
                'selected_agent': best_agent_name,
                'all_proposals': proposal_snapshot,
                'arbitration_method': 'Stockfish + Agent Evaluation (Draw Avoidance)',
                'proposal_count': len(proposals_to_use),
                'agent_names': list(proposals_to_use.keys())  # List of agents that made proposals
            })
        
        # If best proposal is invalid, use fallback
        print("Arbitrator: Best proposal invalid, using fallback")
        return self._fallback_move(board_copy, difficulty)
    
    def _get_all_agent_proposals(self, board: chess.Board) -> Dict:
        """Get proposals from all agents"""
        proposals = {}
        for agent in self.agents:
            try:
                proposal = agent.propose_move(board, depth=3)
                if proposal:
                    move, agent_score = proposal
                    if move and move in board.legal_moves:
                        proposals[agent.name] = {
                            'move': move,
                            'agent_score': agent_score,
                            'stockfish_score': None
                        }
                        print(f"  {agent.name}: Proposed {move.uci()} (agent score: {agent_score:.2f})")
            except Exception as e:
                print(f"  Error getting proposal from {agent.name}: {e}")
                continue
        return proposals
    
    def _evaluate_proposals_with_stockfish(self, board: chess.Board, proposals: Dict, difficulty: str) -> Dict[str, float]:
        """
        Evaluate each agent's proposal using Stockfish with aggressive settings.
        Returns a dictionary mapping agent names to Stockfish evaluation scores (in centipawns).
        """
        scores = {}
        
        try:
            # Maximum time for unbeatable evaluation
            time_limit = self._stockfish_time.get(difficulty, 1.0)
            if difficulty == 'easy':
                time_limit = min(time_limit, 1.0)  # 1 second for easy
            else:
                time_limit = min(time_limit, 2.0)  # 2 seconds for hard (unbeatable)
            
            with chess.engine.SimpleEngine.popen_uci(self._stockfish_path) as engine:
                try:
                    # Maximum strength configuration
                    engine.configure({
                        "Skill Level": 20,
                        "UCI_LimitStrength": False,
                        "Contempt": 0  # No contempt, play to win
                    })
                except:
                    try:
                        engine.configure({"Skill Level": 20})  # Fallback
                    except:
                        pass
                
                # Evaluate each proposal with more depth
                for agent_name, proposal_data in proposals.items():
                    move = proposal_data['move']
                    
                    try:
                        # Make the move on a copy of the board
                        test_board = board.copy()
                        test_board.push(move)
                        
                        # Use maximum time per proposal for unbeatable evaluation
                        # In hard mode, use more time; in easy, distribute evenly
                        if difficulty == 'hard':
                            eval_time = min(time_limit / max(len(proposals), 1), 1.0)  # Up to 1s per move
                        else:
                            eval_time = min(time_limit / max(len(proposals), 1), 0.5)  # Up to 500ms per move
                        
                        limit = chess.engine.Limit(time=eval_time, depth=20)  # Deep analysis for consistency
                        info = engine.analyse(test_board, limit)
                        
                        # Extract evaluation score (in centipawns)
                        if 'score' in info:
                            score_obj = info['score']
                            if score_obj.is_mate():
                                # Convert mate scores - prioritize faster mates
                                mate_score = score_obj.mate()
                                if mate_score > 0:
                                    # Positive mate = winning for white
                                    # Closer to mate (smaller number) = better
                                    scores[agent_name] = 20000 - (abs(mate_score) * 100)  # Faster mates get higher scores
                                else:
                                    # Negative mate = winning for black
                                    scores[agent_name] = -20000 + (abs(mate_score) * 100)
                            else:
                                # Regular evaluation - use as is
                                scores[agent_name] = score_obj.score()
                                
                                # Bonus for positions with check
                                if test_board.is_check():
                                    scores[agent_name] += 50  # Small bonus for checks
                        else:
                            # Fallback: use play to get a move and estimate
                            result = engine.play(test_board, limit)
                            # If we can't get evaluation, use a default based on position
                            scores[agent_name] = 0
                        
                        test_board.pop()  # Restore board
                    except Exception as e:
                        print(f"    Error evaluating {agent_name} proposal: {e}")
                        scores[agent_name] = None
                
        except FileNotFoundError:
            print(f"Stockfish not found at path: {self._stockfish_path}")
        except Exception as e:
            print(f"Stockfish evaluation error: {e}")
            import traceback
            traceback.print_exc()
        
        return scores
    
    def _find_immediate_checkmate(self, board: chess.Board) -> Optional[chess.Move]:
        """Find immediate checkmate moves"""
        for move in board.legal_moves:
            test_board = board.copy()
            test_board.push(move)
            if test_board.is_checkmate():
                return move
        return None
    
    def _find_forced_mate_sequence(self, board: chess.Board, difficulty: str) -> Optional[chess.Move]:
        """Use Stockfish to find forced mate sequences with deep analysis"""
        try:
            time_limit = 2.0 if difficulty == 'hard' else 1.0
            
            with chess.engine.SimpleEngine.popen_uci(self._stockfish_path) as engine:
                try:
                    engine.configure({
                        "Skill Level": 20,
                        "UCI_LimitStrength": False,
                        "Threads": 4,
                        "Hash": 512
                    })
                except:
                    try:
                        engine.configure({"Skill Level": 20})
                    except:
                        pass
                
                # Deep analysis for mate sequences
                limit = chess.engine.Limit(time=time_limit, depth=25)
                result = engine.play(board, limit)
                
                # Verify this move leads to a strong position
                if result.move:
                    test_board = board.copy()
                    test_board.push(result.move)
                    
                    # Deep analysis of resulting position
                    info = engine.analyse(test_board, chess.engine.Limit(time=0.5, depth=20))
                    if 'score' in info:
                        score_obj = info['score']
                        if score_obj.is_mate():
                            mate_score = score_obj.mate()
                            if (board.turn == chess.WHITE and mate_score > 0) or \
                               (board.turn == chess.BLACK and mate_score < 0):
                                return result.move
                        else:
                            # If evaluation is very high, it's likely a winning move
                            eval_score = score_obj.score()
                            if (board.turn == chess.WHITE and eval_score > 300) or \
                               (board.turn == chess.BLACK and eval_score < -300):
                                return result.move
                
        except Exception as e:
            print(f"Forced mate detection error: {e}")
        
        return None
    
    def _get_stockfish_optimal_move(self, board: chess.Board, difficulty: str) -> Optional[chess.Move]:
        """Get Stockfish move with maximum strength settings for unbeatable play, avoiding draws"""
        try:
            # Create a copy to avoid state issues
            board_copy = board.copy()
            
            # Validate board has legal moves
            if not board_copy.legal_moves:
                return None
            
            time_limit = self._stockfish_time.get(difficulty, 1.0)
            depth_limit = self._stockfish_depth.get(difficulty, 15)
            
            with chess.engine.SimpleEngine.popen_uci(self._stockfish_path) as engine:
                # Configure engine for ABSOLUTE MAXIMUM strength, avoiding draws
                try:
                    engine.configure({
                        "Skill Level": 20,           # Maximum skill
                        "UCI_LimitStrength": False,  # No strength limit
                        "Contempt": 0,               # No contempt, play to win (avoid draws)
                        "Threads": 4,                # Use multiple threads if available
                        "Hash": 512                  # Large hash table for better analysis
                    })
                except:
                    try:
                        engine.configure({"Skill Level": 20})
                    except:
                        pass
                
                # Use both time and depth limits for maximum strength
                limit = chess.engine.Limit(time=time_limit, depth=depth_limit)
                result = engine.play(board_copy, limit)
                
                # Validate the move is legal and doesn't lead to a draw
                if result.move and result.move in board_copy.legal_moves:
                    # Check if this move leads to a draw (threefold repetition, stalemate, etc.)
                    test_board = board_copy.copy()
                    test_board.push(result.move)
                    
                    # Avoid moves that lead to immediate draws
                    if test_board.is_stalemate():
                        print(f"Stockfish move leads to stalemate, finding alternative...")
                        # Try to find a non-draw move
                        return self._find_non_draw_move(board_copy, engine, difficulty)
                    
                    # Check for threefold repetition
                    if test_board.is_repetition(3):
                        print(f"Stockfish move leads to threefold repetition, finding alternative...")
                        return self._find_non_draw_move(board_copy, engine, difficulty)
                    
                    return result.move
                else:
                    print(f"Stockfish returned invalid move: {result.move}")
                    return None
        except FileNotFoundError:
            print(f"Stockfish not found at path: {self._stockfish_path}")
            return None
        except Exception as e:
            print(f"Stockfish optimal move error: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _find_non_draw_move(self, board: chess.Board, engine, difficulty: str) -> Optional[chess.Move]:
        """Find a move that doesn't lead to a draw"""
        legal_moves = list(board.legal_moves)
        if not legal_moves:
            return None
        
        # Evaluate all moves and pick the best non-draw move
        best_move = None
        best_score = float('-inf')
        
        for move in legal_moves:
            test_board = board.copy()
            test_board.push(move)
            
            # Skip draw moves
            if test_board.is_stalemate() or test_board.is_repetition(3):
                continue
            
            # Evaluate the position
            try:
                info = engine.analyse(test_board, chess.engine.Limit(time=0.1, depth=10))
                if 'score' in info:
                    score_obj = info['score']
                    if score_obj.is_mate():
                        # Mate is always best
                        return move
                    else:
                        eval_score = score_obj.score()
                        if board.turn == chess.WHITE:
                            score = eval_score
                        else:
                            score = -eval_score
                        
                        if score > best_score:
                            best_score = score
                            best_move = move
            except:
                continue
        
        # If we found a non-draw move, return it
        if best_move:
            return best_move
        
        # Last resort: return any legal move (shouldn't happen)
        return legal_moves[0] if legal_moves else None
    
    def _get_stockfish_move(self, board: chess.Board, difficulty: str) -> Optional[chess.Move]:
        """Get Stockfish move with appropriate settings (legacy method)"""
        return self._get_stockfish_optimal_move(board, difficulty)
    
    def _get_stockfish_move_aggressive(self, board: chess.Board) -> Optional[chess.Move]:
        """Get Stockfish move with maximum aggression for hard mode - win as fast as possible"""
        try:
            # Create a copy to avoid state issues
            board_copy = board.copy()
            
            # Validate board has legal moves
            if not board_copy.legal_moves:
                return None
            
            with chess.engine.SimpleEngine.popen_uci(self._stockfish_path) as engine:
                # Maximum strength settings for unbeatable play
                try:
                    engine.configure({
                        "Skill Level": 20,
                        "UCI_LimitStrength": False,
                        "Contempt": 0,
                        "Threads": 4,
                        "Hash": 512
                    })
                except:
                    try:
                        engine.configure({"Skill Level": 20})
                    except:
                        pass
                
                # Use maximum time and depth for unbeatable moves
                limit = chess.engine.Limit(time=3.0, depth=25)
                
                # Get the best move directly
                result = engine.play(board_copy, limit)
                
                # Validate the move is legal
                if result.move and result.move in board_copy.legal_moves:
                    return result.move
                else:
                    print(f"Stockfish aggressive returned invalid move: {result.move}")
                    return None
        except FileNotFoundError:
            print(f"Stockfish not found at path: {self._stockfish_path}")
            return None
        except Exception as e:
            print(f"Stockfish aggressive error: {e}")
            import traceback
            traceback.print_exc()
            # Fallback to regular Stockfish
            return self._get_stockfish_move(board, 'hard')
    
    def _fallback_move(self, board: chess.Board, difficulty: str) -> Optional[Tuple[chess.Move, Dict]]:
        """Fallback move selection"""
        # Create a copy to avoid state issues
        board_copy = board.copy()
        
        legal_moves = list(board_copy.legal_moves)
        if not legal_moves:
            return None
        
        # Try Stockfish one more time
        try:
            move = self._get_stockfish_move(board_copy, difficulty)
            if move and move in board_copy.legal_moves:
                return (move, {'selected_agent': 'Stockfish (Fallback)', 'all_proposals': {}})
        except Exception:
            pass
        
        # Last resort: best agent move
        best_move = None
        best_score = float('-inf')
        for agent in self.agents:
            proposal = agent.propose_move(board_copy, depth=0)
            if proposal:
                move, score = proposal
                if move and move in board_copy.legal_moves and score > best_score:
                    best_score = score
                    best_move = move
        
        if best_move and best_move in board_copy.legal_moves:
            return (best_move, {'selected_agent': 'Best Agent', 'all_proposals': {}})
        
        # Absolute last resort: random (should always work)
        if legal_moves:
            move = random.choice(legal_moves)
            if move in board_copy.legal_moves:
                return (move, {'selected_agent': 'Random', 'all_proposals': {}})
        
        return None

class RandomAI:
    """Simple random AI for AI vs AI mode"""
    def get_move(self, board: chess.Board) -> Optional[chess.Move]:
        """Get a random legal move"""
        # Create a copy to avoid state issues
        board_copy = board.copy()
        legal_moves = list(board_copy.legal_moves)
        if legal_moves:
            move = random.choice(legal_moves)
            # Validate move is legal
            if move in board_copy.legal_moves:
                return move
        return None

class MultiAgentSystem:
    """Main multi-agent system coordinator"""
    def __init__(self):
        self.arbitrator = Arbitrator()
        self.random_ai = RandomAI()
    
    def get_best_move(self, game_id: str, mode: str, difficulty: str, 
                     game_engine) -> Dict:
        """Get the best move from the multi-agent system"""
        if game_id not in game_engine.games:
            raise ValueError(f"Game {game_id} not found")
        
        game = game_engine.games[game_id]
        board = game['board']
        
        # Create a copy of the board to avoid state issues
        board_copy = board.copy()
        
        # Validate board state
        if not board_copy.legal_moves:
            return {'error': 'No legal moves available'}
        
        def validate_and_return_move(move, agent_name, info):
            """Validate move is legal before returning"""
            if move and move in board_copy.legal_moves:
                return {
                    'move': move.uci(),
                    'agent': agent_name,
                    'info': info
                }
            else:
                print(f"Invalid move {move.uci() if move else 'None'} from {agent_name}, using fallback")
                # Fallback to random legal move
                legal_moves = list(board_copy.legal_moves)
                if legal_moves:
                    fallback_move = random.choice(legal_moves)
                    return {
                        'move': fallback_move.uci(),
                        'agent': 'Fallback (Invalid Move)',
                        'info': {'selected_agent': 'Fallback', 'all_proposals': {}}
                    }
                return {'error': 'No valid moves available'}
        
        if mode == 'ai_vs_ai':
            # AI vs AI mode: Arbitrated AI (white) vs Random AI (black)
            if board_copy.turn == chess.WHITE:
                # Use arbitrated AI for white
                print("AI vs AI: White (Arbitrated AI) to move")
                result = self.arbitrator.arbitrate(board_copy, difficulty)
                if result:
                    move, info = result
                    return validate_and_return_move(move, 'Arbitrated AI', info)
            else:
                # Use random AI for black
                print("AI vs AI: Black (Random AI) to move")
                move = self.random_ai.get_move(board_copy)
                if move:
                    return validate_and_return_move(move, 'Random AI', {})
        else:
            # Human vs AI mode - MUST use arbitrated AI (multi-agent system)
            # This is mandatory - never use random AI in human vs AI mode
            print("Human vs AI: Arbitrated AI to move")
            result = self.arbitrator.arbitrate(board_copy, difficulty)
            if result:
                move, info = result
                return validate_and_return_move(move, 'Arbitrated AI', info)
            else:
                # If arbitrator returns None, try fallback (should not happen in normal operation)
                print("ERROR: Arbitrator returned None in human vs AI mode, using fallback")
                legal_moves = list(board_copy.legal_moves)
                if legal_moves:
                    fallback_move = random.choice(legal_moves)
                    return {
                        'move': fallback_move.uci(),
                        'agent': 'Fallback (Error)',
                        'info': {
                            'selected_agent': 'Fallback',
                            'all_proposals': {},
                            'error': 'Arbitrator failed, using random fallback'
                        }
                    }
        
        return {'error': 'No move available'}
