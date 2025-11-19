# Quick Start Guide

## Prerequisites
- Python 3.8+ installed
- Node.js 16+ installed
- Stockfish chess engine installed

## Step 1: Install Stockfish

### Windows:
1. Download Stockfish from https://stockfishchess.org/download/
2. Extract and add to your system PATH, or place `stockfish.exe` in a location accessible by Python

### Linux:
```bash
sudo apt-get install stockfish
```

### Mac:
```bash
brew install stockfish
```

## Step 2: Backend Setup

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt

# Create .env file (optional, defaults will work for development)
# Copy .env.example to .env and edit if needed

python app.py
```

Or use the startup script:
```bash
python start_server.py
```

Backend will run on http://localhost:5000

**Important:** Make sure Stockfish is installed for the AI to be at maximum strength!

## Step 3: Frontend Setup

Open a new terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend will run on http://localhost:3000

## Step 4: Use the Application

1. Open http://localhost:3000 in your browser
2. Sign up for a new account or login
3. Click "Start New Game" on the dashboard
4. Select your game preferences:
   - Mode: Human vs AI or AI vs AI
   - Color: White or Black (if Human vs AI)
   - Difficulty: Easy or Hard
5. Click "Start Game" and enjoy!

## Troubleshooting

### Stockfish not found:
- Make sure Stockfish is installed and in your PATH
- Or update the path in `backend/multi_agent_system.py` line 246

### Port already in use:
- Backend: Change port in `backend/app.py` or set `FLASK_PORT` in `.env`
- Frontend: Change port in `frontend/vite.config.js`

### CORS errors:
- Make sure backend is running on port 5000
- Check `backend/app.py` CORS configuration

### Database errors:
- Delete `backend/chess_game.db` to reset the database
- The database will be recreated automatically

