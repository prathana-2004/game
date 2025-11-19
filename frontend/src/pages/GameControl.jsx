import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export default function GameControl() {
  const navigate = useNavigate()
  const { api } = useAuth()
  const [mode, setMode] = useState('human_vs_ai')
  const [playerColor, setPlayerColor] = useState('white')
  const [difficulty, setDifficulty] = useState('hard')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleStartGame = async () => {
    setLoading(true)
    setError('')

    const start = async (retried = false) => {
      const requestData = {
        mode,
        difficulty,
      }
      
      // Only include player_color for human_vs_ai mode
      if (mode === 'human_vs_ai') {
        requestData.player_color = playerColor
      } else {
        // For AI vs AI, default to white
        requestData.player_color = 'white'
      }
      
      console.log('Creating game with data:', requestData)
      
      try {
        const response = await api.post('/api/game/new', requestData)
        
        console.log('Game created successfully:', response.data)
        
        // Persist game context for refresh/direct access
        const gameContext = {
          gameId: response.data.game_id,
          mode,
          playerColor,
          difficulty,
          initialFen: response.data.fen,
        }
        try {
          localStorage.setItem('currentGame', JSON.stringify(gameContext))
        } catch {}

        // Navigate to game with both state and URL params for robustness
        const params = new URLSearchParams({
          gameId: gameContext.gameId,
          mode: gameContext.mode,
          playerColor: gameContext.playerColor,
          difficulty: gameContext.difficulty,
        }).toString()
        navigate(`/game?${params}`, {
          state: gameContext,
        })
      } catch (err) {
        console.error('Game creation error:', err)
        console.error('Error details:', {
          status: err.response?.status,
          data: err.response?.data,
          message: err.message,
          headers: err.response?.headers
        })
        
        // If token invalid/expired, clear it and retry once without token
        if (err.response?.status === 401 && !retried) {
          localStorage.removeItem('token')
          await start(true)
          return
        }
        
        // Handle 422 - validation error
        if (err.response?.status === 422) {
          setError(err.response?.data?.error || 'Invalid request. Please check your game settings.')
          return
        }
        
        // Handle network errors
        if (!err.response) {
          setError('Network error. Please check if the backend server is running.')
          return
        }
        
        // Handle other errors
        const errorMessage = err.response?.data?.error || err.message || 'Failed to start game'
        setError(errorMessage)
      }
    }
    
    try {
      await start(false)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-4xl mx-auto">
        <div className="bg-white rounded-2xl shadow-2xl p-8">
          <h1 className="text-4xl font-bold text-center text-gray-800 mb-8">
            Game Settings
          </h1>

          {error && (
            <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-6">
              {error}
            </div>
          )}

          <div className="space-y-8">
            {/* Mode Selection */}
            <div>
              <label className="block text-xl font-semibold text-gray-700 mb-4">
                1. Select Game Mode
              </label>
              <div className="grid md:grid-cols-2 gap-4">
                <button
                  onClick={() => setMode('human_vs_ai')}
                  className={`p-6 rounded-xl border-2 transition duration-200 ${
                    mode === 'human_vs_ai'
                      ? 'border-primary-600 bg-primary-50'
                      : 'border-gray-300 hover:border-primary-300'
                  }`}
                >
                  <div className="text-3xl mb-2">👤 vs 🤖</div>
                  <div className="font-bold text-gray-800">Human vs AI</div>
                  <div className="text-sm text-gray-600 mt-2">
                    Play against our arbitrated multi-agent AI
                  </div>
                </button>

                <button
                  onClick={() => setMode('ai_vs_ai')}
                  className={`p-6 rounded-xl border-2 transition duration-200 ${
                    mode === 'ai_vs_ai'
                      ? 'border-primary-600 bg-primary-50'
                      : 'border-gray-300 hover:border-primary-300'
                  }`}
                >
                  <div className="text-3xl mb-2">🤖 vs 🤖</div>
                  <div className="font-bold text-gray-800">AI vs AI</div>
                  <div className="text-sm text-gray-600 mt-2">
                    Watch arbitrated AI vs random AI
                  </div>
                </button>
              </div>
            </div>

            {/* Color Selection */}
            {mode === 'human_vs_ai' && (
              <div>
                <label className="block text-xl font-semibold text-gray-700 mb-4">
                  2. Choose Your Color
                </label>
                <div className="grid md:grid-cols-2 gap-4">
                  <button
                    onClick={() => setPlayerColor('white')}
                    className={`p-6 rounded-xl border-2 transition duration-200 ${
                      playerColor === 'white'
                        ? 'border-primary-600 bg-primary-50'
                        : 'border-gray-300 hover:border-primary-300'
                    }`}
                  >
                    <div className="text-3xl mb-2">⚪</div>
                    <div className="font-bold text-gray-800">White</div>
                    <div className="text-sm text-gray-600 mt-2">Play as white (moves first)</div>
                  </button>

                  <button
                    onClick={() => setPlayerColor('black')}
                    className={`p-6 rounded-xl border-2 transition duration-200 ${
                      playerColor === 'black'
                        ? 'border-primary-600 bg-primary-50'
                        : 'border-gray-300 hover:border-primary-300'
                    }`}
                  >
                    <div className="text-3xl mb-2">⚫</div>
                    <div className="font-bold text-gray-800">Black</div>
                    <div className="text-sm text-gray-600 mt-2">Play as black (moves second)</div>
                  </button>
                </div>
              </div>
            )}

            {/* Difficulty Selection */}
            <div>
              <label className="block text-xl font-semibold text-gray-700 mb-4">
                {mode === 'human_vs_ai' ? '3' : '2'}. Select Difficulty
              </label>
              <div className="grid md:grid-cols-2 gap-4">
                <button
                  onClick={() => setDifficulty('easy')}
                  className={`p-6 rounded-xl border-2 transition duration-200 ${
                    difficulty === 'easy'
                      ? 'border-primary-600 bg-primary-50'
                      : 'border-gray-300 hover:border-primary-300'
                  }`}
                >
                  <div className="text-3xl mb-2">😊</div>
                  <div className="font-bold text-gray-800">Easy</div>
                  <div className="text-sm text-gray-600 mt-2">
                    More randomness, easier to beat
                  </div>
                </button>

                <button
                  onClick={() => setDifficulty('hard')}
                  className={`p-6 rounded-xl border-2 transition duration-200 ${
                    difficulty === 'hard'
                      ? 'border-primary-600 bg-primary-50'
                      : 'border-gray-300 hover:border-primary-300'
                  }`}
                >
                  <div className="text-3xl mb-2">🔥</div>
                  <div className="font-bold text-gray-800">Hard</div>
                  <div className="text-sm text-gray-600 mt-2">
                    Maximum strength, nearly unbeatable
                  </div>
                </button>
              </div>
            </div>

            {/* Start Game Button */}
            <div className="pt-4">
              <button
                onClick={handleStartGame}
                disabled={loading}
                className="w-full bg-gradient-to-r from-primary-600 to-primary-700 text-white text-xl font-bold py-4 rounded-xl shadow-lg hover:shadow-xl transform hover:scale-105 transition duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? 'Starting Game...' : 'Start Game →'}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

