from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_bcrypt import Bcrypt
from datetime import timedelta
import sqlite3
import os
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
app.config['CORS_ORIGINS'] = ['http://localhost:3000']

CORS(app, 
     origins=app.config['CORS_ORIGINS'],
     supports_credentials=True,
     allow_headers=['Content-Type', 'Authorization'],
     expose_headers=['Content-Type', 'Authorization'])
jwt = JWTManager(app)
bcrypt = Bcrypt(app)

# JWT error handlers
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({'error': 'Token has expired. Please login again.'}), 401

@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify({'error': 'Invalid token. Please login again.'}), 401

@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({'error': 'Authorization token is missing. Please login.'}), 401

@jwt.needs_fresh_token_loader
def token_not_fresh_callback(jwt_header, jwt_payload):
    return jsonify({'error': 'Token is not fresh. Please login again.'}), 401

# Initialize game components (import after app creation to avoid circular imports)
from game_engine import ChessGameEngine
from multi_agent_system import MultiAgentSystem

game_engine = ChessGameEngine()
multi_agent = MultiAgentSystem()

# Database setup
def get_db_path():
    """Get absolute path to database file"""
    db_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(db_dir, 'chess_game.db')

def init_db():
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            mode TEXT NOT NULL,
            player_color TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            result TEXT,
            moves TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Authentication routes
@app.route('/api/auth/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Request body is required'}), 400
            
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if not username or not email or not password:
            return jsonify({'error': 'All fields are required'}), 400
        
        db_path = get_db_path()
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if user exists
        cursor.execute('SELECT id FROM users WHERE username = ? OR email = ?', (username, email))
        if cursor.fetchone():
            conn.close()
            return jsonify({'error': 'User already exists'}), 400
        
        # Hash password and create user
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        cursor.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                      (username, email, hashed_password))
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        
        access_token = create_access_token(identity=user_id)
        return jsonify({
            'message': 'User created successfully',
            'access_token': access_token,
            'user': {'id': user_id, 'username': username, 'email': email}
        }), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Username or email already exists'}), 400
    except Exception as e:
        print(f"Registration error: {str(e)}")  # Log for debugging
        return jsonify({'error': f'Registration failed: {str(e)}'}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({'error': 'Username and password are required'}), 400
        
        db_path = get_db_path()
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, username, email, password FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        
        if not user or not bcrypt.check_password_hash(user[3], password):
            return jsonify({'error': 'Invalid credentials'}), 401
        
        access_token = create_access_token(identity=user[0])
        return jsonify({
            'access_token': access_token,
            'user': {'id': user[0], 'username': user[1], 'email': user[2]}
        }), 200
    except Exception as e:
        print(f"Login error: {str(e)}")
        return jsonify({'error': 'Login failed'}), 500

@app.route('/api/auth/verify', methods=['GET'])
@jwt_required()
def verify():
    try:
        user_id = get_jwt_identity()
        db_path = get_db_path()
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, username, email FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        conn.close()
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'user': {'id': user[0], 'username': user[1], 'email': user[2]}
        }), 200
    except Exception as e:
        print(f"Verify error: {str(e)}")
        return jsonify({'error': 'Verification failed'}), 500

# Game routes
@app.route('/api/game/new', methods=['POST'])
@jwt_required(optional=True)
def new_game():
    try:
        # Debug: Check if token is present
        user_id = get_jwt_identity()
        print(f"Game creation request from user_id: {user_id}")
        print(f"Authorization header present: {bool(request.headers.get('Authorization'))}")
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Request body is required'}), 400
            
        mode = data.get('mode')  # 'human_vs_ai' or 'ai_vs_ai'
        player_color = data.get('player_color')  # 'white' or 'black'
        difficulty = data.get('difficulty')  # 'easy' or 'hard'
        
        # Validate inputs
        if not mode or mode not in ['human_vs_ai', 'ai_vs_ai']:
            return jsonify({'error': 'Invalid mode. Must be "human_vs_ai" or "ai_vs_ai"'}), 400
        
        # For human_vs_ai mode, player_color is required
        # For ai_vs_ai mode, player_color is optional (defaults to white for display)
        if mode == 'human_vs_ai':
            if not player_color or player_color not in ['white', 'black']:
                return jsonify({'error': 'Invalid player_color. Must be "white" or "black"'}), 400
        else:
            # For AI vs AI, default to white if not provided
            if not player_color:
                player_color = 'white'
        
        if not difficulty or difficulty not in ['easy', 'hard']:
            return jsonify({'error': 'Invalid difficulty. Must be "easy" or "hard"'}), 400
        
        game_state = game_engine.create_new_game(mode, player_color, difficulty)
        return jsonify(game_state), 200
    except Exception as e:
        print(f"Game creation error: {str(e)}")  # Log for debugging
        return jsonify({'error': f'Failed to create game: {str(e)}'}), 500

@app.route('/api/game/move', methods=['POST'])
@jwt_required(optional=True)
def make_move():
    try:
        data = request.get_json()
        game_id = data.get('game_id')
        move = data.get('move')  # UCI format like 'e2e4'
        
        result = game_engine.make_move(game_id, move)
        return jsonify(result), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        print(f"Move error: {str(e)}")
        return jsonify({'error': f'Failed to make move: {str(e)}'}), 500

@app.route('/api/game/ai-move', methods=['POST'])
@jwt_required(optional=True)
def get_ai_move():
    try:
        data = request.get_json()
        game_id = data.get('game_id')
        mode = data.get('mode')
        difficulty = data.get('difficulty')
        
        print(f"AI move request - game_id: {game_id}, mode: {mode}, difficulty: {difficulty}")
        
        if not game_id:
            return jsonify({'error': 'game_id is required'}), 400
        
        result = multi_agent.get_best_move(game_id, mode, difficulty, game_engine)
        
        if 'error' in result:
            print(f"AI move error: {result['error']}")
            return jsonify(result), 400
        
        print(f"AI move successful: {result.get('move', 'N/A')}")
        return jsonify(result), 200
    except ValueError as e:
        print(f"AI move ValueError: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        print(f"AI move error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Failed to get AI move: {str(e)}'}), 500

@app.route('/api/game/state/<game_id>', methods=['GET'])
@jwt_required(optional=True)
def get_game_state(game_id):
    try:
        state = game_engine.get_game_state(game_id)
        return jsonify(state), 200
    except ValueError as e:
        # Game not found - return 404 with clear message
        error_msg = str(e)
        print(f"Game not found: {game_id}")
        return jsonify({'error': error_msg}), 404
    except Exception as e:
        print(f"Get game state error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Failed to get game state: {str(e)}'}), 500

@app.route('/api/game/possible-moves', methods=['POST'])
@jwt_required(optional=True)
def get_possible_moves():
    try:
        data = request.get_json()
        game_id = data.get('game_id')
        square = data.get('square')  # like 'e2'
        
        moves = game_engine.get_possible_moves(game_id, square)
        return jsonify({'moves': moves}), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        print(f"Get possible moves error: {str(e)}")
        return jsonify({'error': f'Failed to get possible moves: {str(e)}'}), 500

if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', 5000))
    app.run(debug=True, port=port, host='0.0.0.0')

