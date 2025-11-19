import { useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export default function Dashboard() {
  const navigate = useNavigate()
  const { user, logout } = useAuth()

  return (
    <div className="min-h-screen p-8">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-4xl font-bold text-white">♟️ Multi-Agent Chess AI</h1>
          <div className="flex items-center gap-4">
            <span className="text-white">Welcome, {user?.username}</span>
            <button
              onClick={logout}
              className="bg-red-500 text-white px-4 py-2 rounded-lg hover:bg-red-600 transition"
            >
              Logout
            </button>
          </div>
        </div>

        {/* Main Content */}
        <div className="bg-white rounded-2xl shadow-2xl p-8 mb-8">
          <div className="text-center mb-8">
            <h2 className="text-3xl font-bold text-gray-800 mb-4">
              Arbitrated Multi-Agent Chess System
            </h2>
            <p className="text-gray-600 text-lg max-w-3xl mx-auto">
              Experience the power of reinforcement learning with our advanced multi-agent chess AI system.
              Three specialized agents work together through an intelligent arbitrator to create an unbeatable opponent.
            </p>
          </div>

          {/* Features Grid */}
          <div className="grid md:grid-cols-3 gap-6 mb-8">
            <div className="bg-gradient-to-br from-primary-50 to-primary-100 p-6 rounded-xl">
              <div className="text-4xl mb-4">♟️</div>
              <h3 className="text-xl font-bold text-gray-800 mb-2">Pawn Agent</h3>
              <p className="text-gray-600">
                Specialized in pawn strategies, promotions, and pawn structure optimization.
              </p>
            </div>

            <div className="bg-gradient-to-br from-primary-50 to-primary-100 p-6 rounded-xl">
              <div className="text-4xl mb-4">👑</div>
              <h3 className="text-xl font-bold text-gray-800 mb-2">King & Queen Agent</h3>
              <p className="text-gray-600">
                Focuses on king safety, queen mobility, and endgame tactics.
              </p>
            </div>

            <div className="bg-gradient-to-br from-primary-50 to-primary-100 p-6 rounded-xl">
              <div className="text-4xl mb-4">🏰</div>
              <h3 className="text-xl font-bold text-gray-800 mb-2">Rook, Knight, Bishop Agent</h3>
              <p className="text-gray-600">
                Handles piece development, tactical combinations, and positional play.
              </p>
            </div>
          </div>

          {/* How It Works */}
          <div className="bg-gray-50 p-6 rounded-xl mb-8">
            <h3 className="text-2xl font-bold text-gray-800 mb-4">How It Works</h3>
            <ol className="list-decimal list-inside space-y-3 text-gray-700">
              <li>Each specialized agent analyzes the board and proposes its best move</li>
              <li>The arbitrator evaluates all proposals using advanced scoring algorithms</li>
              <li>The most optimal move is selected based on weighted consensus</li>
              <li>Stockfish integration provides additional evaluation for maximum strength</li>
            </ol>
          </div>

          {/* CTA Button */}
          <div className="text-center">
            <button
              onClick={() => navigate('/game-control')}
              className="bg-gradient-to-r from-primary-600 to-primary-700 text-white text-xl font-bold px-12 py-4 rounded-xl shadow-lg hover:shadow-xl transform hover:scale-105 transition duration-200"
            >
              Start New Game →
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

