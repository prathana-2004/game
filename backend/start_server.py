#!/usr/bin/env python3
"""
Start script for the chess game backend server
"""
import os
import sys

def check_stockfish():
    """Check if Stockfish is available"""
    try:
        import chess.engine
        with chess.engine.SimpleEngine.popen_uci("stockfish") as engine:
            print("✓ Stockfish is available")
            return True
    except Exception as e:
        print(f"⚠ Warning: Stockfish not found: {e}")
        print("  The AI will use fallback algorithms but won't be as strong.")
        print("  Install Stockfish for maximum AI strength:")
        print("  - Windows: Download from https://stockfishchess.org/download/")
        print("  - Linux: sudo apt-get install stockfish")
        print("  - Mac: brew install stockfish")
        return False

def main():
    print("=" * 50)
    print("Chess Multi-Agent AI Backend Server")
    print("=" * 50)
    print()
    
    # Check dependencies
    print("Checking dependencies...")
    try:
        import flask
        import flask_cors
        import flask_jwt_extended
        import chess
        print("✓ All Python dependencies installed")
    except ImportError as e:
        print(f"✗ Missing dependency: {e}")
        print("  Run: pip install -r requirements.txt")
        sys.exit(1)
    
    print()
    check_stockfish()
    print()
    
    # Start the server
    print("Starting Flask server...")
    print("Server will run on http://localhost:5000")
    print("Press CTRL+C to stop")
    print("=" * 50)
    print()
    
    # Import and run the app
    from app import app
    port = int(os.getenv('FLASK_PORT', 5000))
    app.run(debug=True, port=port, host='0.0.0.0')

if __name__ == '__main__':
    main()

