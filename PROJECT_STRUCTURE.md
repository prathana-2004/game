# Project Structure

## Backend (`/backend`)

### Core Files:
- **app.py**: Main Flask application with authentication and API routes
- **game_engine.py**: Chess game engine using python-chess
- **multi_agent_system.py**: Multi-agent RL system with three specialized agents and arbitrator
- **requirements.txt**: Python dependencies

### Features:
- JWT-based authentication
- SQLite database for users and games
- RESTful API endpoints for game management
- Multi-agent chess AI system
- Stockfish integration for advanced evaluation

## Frontend (`/frontend`)

### Core Files:
- **src/App.jsx**: Main application component with routing
- **src/main.jsx**: Application entry point
- **src/index.css**: Global styles with TailwindCSS

### Pages:
- **Login.jsx**: User login page
- **Signup.jsx**: User registration page
- **Dashboard.jsx**: Home dashboard with project description
- **GameControl.jsx**: Game configuration page (mode, color, difficulty)
- **Game.jsx**: Main chess game interface with 3D board

### Contexts:
- **AuthContext.jsx**: Authentication state management

### Configuration:
- **vite.config.js**: Vite build configuration
- **tailwind.config.js**: TailwindCSS configuration
- **package.json**: Node.js dependencies

## Multi-Agent System Architecture

### Agents:
1. **PawnAgent**: Specialized in pawn strategies
2. **KingQueenAgent**: Focuses on king safety and queen mobility
3. **RookKnightBishopAgent**: Handles piece development and tactics

### Arbitrator:
- Collects proposals from all agents
- Evaluates moves using weighted scoring
- Selects optimal move based on consensus
- Falls back to Stockfish in hard mode

### Game Modes:
- **Human vs AI**: Play against the arbitrated multi-agent system
- **AI vs AI**: Watch arbitrated AI (white) vs random AI (black)

## API Endpoints

### Authentication:
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login
- `GET /api/auth/verify` - Verify JWT token

### Game:
- `POST /api/game/new` - Create new game
- `POST /api/game/move` - Make a move
- `POST /api/game/ai-move` - Get AI move
- `GET /api/game/state/<game_id>` - Get game state
- `POST /api/game/possible-moves` - Get possible moves for a square

