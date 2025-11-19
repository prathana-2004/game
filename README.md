# Multi-Agent Chess AI System

A full-stack web application featuring an arbitrated multi-agent reinforcement learning chess system. Play against an advanced AI that uses three specialized agents (Pawn Agent, King & Queen Agent, and Rook/Knight/Bishop Agent) coordinated by an intelligent arbitrator.

## Features

- **Multi-Agent AI System**: Three specialized agents work together through an arbitrator
- **Human vs AI Mode**: Challenge the arbitrated AI system
- **AI vs AI Mode**: Watch the arbitrated AI compete against a random AI
- **Beautiful 3D Chess Interface**: Modern, interactive chess board with move highlighting
- **User Authentication**: Secure sign up and login system
- **Game History**: Track your games and moves
- **Difficulty Levels**: Easy and Hard modes

## Architecture

### Backend (Python/Flask)
- Flask REST API
- Multi-agent reinforcement learning system
- Python-chess for game logic
- Stockfish integration for evaluation
- SQLite database for user and game data
- JWT authentication

### Frontend (React/TailwindCSS)
- React with React Router
- TailwindCSS for styling
- React Chessboard for chess visualization
- Responsive design

## Installation

### Prerequisites
- Python 3.8+
- Node.js 16+
- Stockfish chess engine (install separately)

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment:
```bash
python -m venv venv
```

3. Activate the virtual environment:
- Windows: `venv\Scripts\activate`
- Linux/Mac: `source venv/bin/activate`

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Set up environment variables:
```bash
cp .env.example .env
# Edit .env and set your JWT_SECRET_KEY
```

6. Install Stockfish:
- Windows: Download from [stockfishchess.org](https://stockfishchess.org/download/) and add to PATH
- Linux: `sudo apt-get install stockfish`
- Mac: `brew install stockfish`

7. Run the backend server:
```bash
python app.py
```

Or use the startup script (recommended):
```bash
python start_server.py
```

The backend will run on `http://localhost:5000`

**Note:** Make sure Stockfish is installed for maximum AI strength. The AI will still work without it but won't be as strong.

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Run the development server:
```bash
npm run dev
```

The frontend will run on `http://localhost:3000`

## Usage

1. Start both backend and frontend servers
2. Open `http://localhost:3000` in your browser
3. Sign up or login
4. Click "Start New Game" on the dashboard
5. Select game mode, color, and difficulty
6. Play chess!

## Project Structure

```
game/
├── backend/
│   ├── app.py                 # Flask application
│   ├── game_engine.py         # Chess game engine
│   ├── multi_agent_system.py  # Multi-agent RL system
│   ├── requirements.txt       # Python dependencies
│   └── .env.example          # Environment variables template
├── frontend/
│   ├── src/
│   │   ├── pages/            # React pages
│   │   ├── contexts/         # React contexts
│   │   ├── App.jsx           # Main app component
│   │   └── main.jsx          # Entry point
│   ├── package.json          # Node dependencies
│   └── vite.config.js        # Vite configuration
└── README.md
```

## Multi-Agent System

The system consists of:

1. **Pawn Agent**: Specialized in pawn strategies, promotions, and pawn structure
2. **King & Queen Agent**: Focuses on king safety, queen mobility, and endgame tactics
3. **Rook, Knight, Bishop Agent**: Handles piece development, tactical combinations, and positional play
4. **Arbitrator**: Evaluates all agent proposals and selects the optimal move using weighted scoring and Stockfish evaluation

## Technologies

- **Backend**: Flask, Python-chess, Stockfish, PyTorch, Stable-Baselines3
- **Frontend**: React, TailwindCSS, React Chessboard, Vite
- **Database**: SQLite
- **Authentication**: JWT

## License

This project is for educational purposes.

