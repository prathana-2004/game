import { useState, useEffect, useMemo } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { Chessboard } from 'react-chessboard'
import { Chess } from 'chess.js'

const GAME_CACHE_PREFIX = 'arbiter-game-cache:'

const AGENT_DISPLAY_ORDER = [
  'King & Queen Agent',
  'Rook, Knight, Bishop Agent',
  'Pawn Agent'
]

const normalizeAgentName = (name = '') => {
  if (!name) return 'Unknown'
  const lower = name.toLowerCase()
  if (lower.includes('pawn')) return 'Pawn Agent'
  if (lower.includes('rook') || lower.includes('knight') || lower.includes('bishop')) return 'Rook, Knight, Bishop Agent'
  if (lower.includes('king') || lower.includes('queen')) return 'King & Queen Agent'
  if (lower.includes('stockfish')) return 'Stockfish (Primary)'
  if (lower.includes('immediate')) return 'Immediate Checkmate'
  if (lower.includes('forced')) return 'Forced Mate Sequence'
  return name
}

const formatGameResult = (status = '') => {
  const normalized = status.toLowerCase()
  if (normalized.includes('mate')) return 'checkmate'
  if (normalized.includes('stalemate')) return 'stalemate'
  if (normalized.includes('resign')) return 'resignation'
  if (normalized.includes('timeout') || normalized.includes('time')) return 'timeout'
  if (normalized.includes('draw') || normalized.includes('insufficient') || normalized.includes('repetition')) return 'draw'
  if (!normalized || normalized === 'finished' || normalized === 'active') return 'finished'
  return normalized
}

const getWinnerLabel = (mode, playerColor, winner) => {
  if (!winner) {
    if (mode === 'ai_vs_ai') return 'Arbitrated AI Won'
    if (mode === 'human_vs_ai') return 'Arbitrated AI Won'
    return 'Winner'
  }
  
  const normalizedWinner = winner.toString().toLowerCase()
  const arbitratedColor = mode === 'ai_vs_ai'
    ? 'white'
    : (playerColor === 'white' ? 'black' : 'white')
  
  if (mode === 'ai_vs_ai') {
    return normalizedWinner === arbitratedColor ? 'Arbitrated AI Won' : 'Ordinary AI Won'
  }
  
  if (mode === 'human_vs_ai') {
    if (normalizedWinner === playerColor) return 'You Won'
    return 'Arbitrated AI Won'
  }
  
  return normalizedWinner === 'white' ? 'White Won' : 'Black Won'
}

const getCachedGameData = (gameId) => {
  if (typeof window === 'undefined' || !gameId) return null
  try {
    const raw = localStorage.getItem(`${GAME_CACHE_PREFIX}${gameId}`)
    return raw ? JSON.parse(raw) : null
  } catch (error) {
    console.warn('Failed to parse cached game data', error)
    return null
  }
}

const persistGameCache = (gameId, payload) => {
  if (typeof window === 'undefined' || !gameId) return
  try {
    localStorage.setItem(`${GAME_CACHE_PREFIX}${gameId}`, JSON.stringify(payload))
  } catch (error) {
    console.warn('Failed to persist cached game data', error)
  }
}

const clearCachedGameData = (gameId) => {
  if (typeof window === 'undefined' || !gameId) return
  try {
    localStorage.removeItem(`${GAME_CACHE_PREFIX}${gameId}`)
  } catch {
    // Ignore storage errors
  }
}

export default function Game() {
  const location = useLocation()
  const navigate = useNavigate()
  const { api } = useAuth()

  // Recover game context from state -> URL -> localStorage
  const search = typeof window !== 'undefined' ? window.location.search : ''
  const params = new URLSearchParams(search)
  const stateCtx = (location.state || {})
  const storedCtx = (() => {
    try { return JSON.parse(localStorage.getItem('currentGame') || 'null') } catch { return null }
  })()
  const gameId = stateCtx.gameId || params.get('gameId') || storedCtx?.gameId
  const mode = stateCtx.mode || params.get('mode') || storedCtx?.mode || 'human_vs_ai'
  const playerColor = stateCtx.playerColor || params.get('playerColor') || storedCtx?.playerColor || 'white'
  const difficulty = stateCtx.difficulty || params.get('difficulty') || storedCtx?.difficulty || 'hard'
  const initialFen = stateCtx.initialFen || storedCtx?.initialFen
  const cachedGameData = useMemo(() => getCachedGameData(gameId), [gameId])
  const initialFenSource = cachedGameData?.fen || cachedGameData?.state?.fen || initialFen
  
  const [game, setGame] = useState(() => {
    try {
      return new Chess(initialFenSource || undefined)
    } catch (error) {
      console.error('Failed to initialize board from cached FEN:', error)
      return new Chess()
    }
  })
  const [gameState, setGameState] = useState(cachedGameData?.state || null)
  const [selectedSquare, setSelectedSquare] = useState(null)
  const [possibleMoves, setPossibleMoves] = useState([])
  const [highlightedSquares, setHighlightedSquares] = useState({})
  const [isPlayerTurn, setIsPlayerTurn] = useState(true)
  const [isThinking, setIsThinking] = useState(false)
  const [agentInfo, setAgentInfo] = useState(null)
  const [agentHistory, setAgentHistory] = useState(cachedGameData?.agentHistory || []) // Track all agent decisions
  const [gameResult, setGameResult] = useState(null)
  const [aiError, setAiError] = useState('')
  const [boardWidth, setBoardWidth] = useState(640)
  
  const liveAgentStats = useMemo(() => {
    // Always return a structure, even if no data yet
    const latestHistory = agentHistory[0]
    const proposalsSource = agentInfo?.all_proposals || latestHistory?.allProposals
    const fallbackAgentNames = latestHistory?.agentNames || []
    const selectedAgent = normalizeAgentName(agentInfo?.selected_agent || latestHistory?.agent || 'Unknown')
    
    const normalizedProposals = {}
    if (proposalsSource && typeof proposalsSource === 'object') {
      Object.entries(proposalsSource).forEach(([rawName, data]) => {
        if (!data || typeof data !== 'object') return
        const normalizedName = normalizeAgentName(rawName)
        // Handle both move objects and UCI strings
        const moveValue = data?.move
        const moveStr = typeof moveValue === 'string' 
          ? moveValue 
          : (moveValue?.uci ? moveValue.uci() : data?.uci || data?.move_uci || '-')
        
        normalizedProposals[normalizedName] = {
          ...data,
          move: moveStr,
          rawName,
          status: data?.status || (data?.filtered ? 'filtered' : 'proposed'),
          filtered: Boolean(data?.filtered),
          filteredReason: data?.filtered_reason || data?.filteredReason || null
        }
      })
    }
    
    const fallbackSet = new Set(
      (fallbackAgentNames || []).map(agentName => normalizeAgentName(agentName))
    )
    
    // Calculate max score from all proposals (use absolute values for scaling)
    const allScores = Object.values(normalizedProposals)
      .map(value => {
        const score = typeof value?.combined_score === 'number' ? value.combined_score : null
        return score !== null ? Math.abs(score) : 0
      })
      .filter(score => score > 0)
    
    const maxScore = allScores.length > 0 
      ? Math.max(...allScores, 1) 
      : 1 // Default to 1 to avoid division by zero
    
    const entries = AGENT_DISPLAY_ORDER.map(name => {
      const normalizedName = normalizeAgentName(name)
      const data = normalizedProposals[normalizedName]
      const hasProposal = Boolean(data)
      const fallbackProposed = fallbackSet.has(normalizedName)
      const proposed = hasProposal || fallbackProposed
      const status = (() => {
        if (normalizedName === selectedAgent) return 'selected'
        if (data?.status) return data.status
        if (proposed) return 'proposed'
        return 'idle'
      })()
      
      return {
        name: normalizedName,
        move: data?.move || '-',
        combined: typeof data?.combined_score === 'number' ? data.combined_score : null,
        agentScore: typeof data?.agent_score === 'number' ? data.agent_score : null,
        stockfishScore: typeof data?.stockfish_score === 'number' ? data.stockfish_score : null,
        isSelected: normalizedName === selectedAgent,
        proposed,
        hasProposal,
        status,
        filteredReason: data?.filteredReason || data?.filtered_reason || null
      }
    })
    
    return {
      selectedAgent,
      entries,
      maxScore,
      hasData: Object.keys(normalizedProposals).length > 0 || fallbackAgentNames.length > 0
    }
  }, [agentInfo, agentHistory])

  // Debug: Log when agent stats update
  useEffect(() => {
    if (liveAgentStats) {
      console.log('LiveAgentStats updated:', {
        selectedAgent: liveAgentStats.selectedAgent,
        maxScore: liveAgentStats.maxScore,
        hasData: liveAgentStats.hasData,
        entries: liveAgentStats.entries.map(e => ({
          name: e.name,
          hasProposal: e.hasProposal,
          combined: e.combined,
          status: e.status
        }))
      })
    }
  }, [liveAgentStats])

  useEffect(() => {
    // Dynamically size the board so it fits the viewport without vertical scrolling
    if (typeof window === 'undefined') return
    const computeWidth = () => {
      const vw = window.innerWidth
      const vh = window.innerHeight
      // Leave space for header and side panels
      const maxBoardHeight = vh - 200
      const maxBoardWidth = vw * 0.65
      const size = Math.max(320, Math.min(maxBoardHeight, maxBoardWidth, 800))
      setBoardWidth(size)
    }
    computeWidth()
    window.addEventListener('resize', computeWidth)
    return () => window.removeEventListener('resize', computeWidth)
  }, [])

  useEffect(() => {
    if (!gameId) {
      navigate('/game-control')
      return
    }
    
    setGameResult(null)
    
    if (cachedGameData?.state) {
      const cachedFen = cachedGameData.fen || cachedGameData.state.fen
      try {
        setGame(new Chess(cachedFen || initialFen || undefined))
      } catch (error) {
        console.warn('Failed to hydrate board from cache, using default position', error)
        setGame(new Chess(initialFen || undefined))
      }
      setGameState(cachedGameData.state)
      const cachedIsWhiteTurn = cachedGameData.state.current_turn === 'white'
      const playerIsWhite = playerColor === 'white'
      setIsPlayerTurn(mode === 'human_vs_ai' && cachedIsWhiteTurn === playerIsWhite)
      setAgentHistory(cachedGameData.agentHistory || [])
    } else {
      try {
        setGame(new Chess(initialFen || undefined))
      } catch (error) {
        console.warn('Failed to reset board, falling back to default', error)
        setGame(new Chess())
      }
      setGameState(null)
      setIsPlayerTurn(true)
      setAgentHistory([])
    }
    
    loadGameState()
  }, [gameId, cachedGameData, initialFen, mode, playerColor, navigate])

  useEffect(() => {
    if (!gameId || !gameState) return
    const payload = {
      state: gameState,
      fen: gameState.fen || (typeof game?.fen === 'function' ? game.fen() : null),
      agentHistory
    }
    persistGameCache(gameId, payload)
  }, [gameId, gameState, agentHistory, game])

  useEffect(() => {
    if (!gameState || gameState.status !== 'active') return
    
    const timer = setTimeout(() => {
      if (mode === 'human_vs_ai' && !isPlayerTurn) {
        makeAIMove()
      } else if (mode === 'ai_vs_ai') {
        makeAIMove()
      }
    }, 500) // Small delay for better UX
    
    return () => clearTimeout(timer)
  }, [isPlayerTurn, mode, gameState?.status, gameState?.current_turn])

  const loadGameState = async () => {
    try {
      const response = await api.get(`/api/game/state/${gameId}`)
      const state = response.data
      
      if (!state || !state.fen) {
        console.error('Invalid game state received:', state)
        setAiError('Invalid game state. Please start a new game.')
        // Don't clear the game - keep the current state visible
        return
      }
      
      setAiError('')
      
      // Validate and create Chess instance with error handling
      try {
        const newGame = new Chess(state.fen)
        
        // Validate the game instance is usable
        if (!newGame || typeof newGame.fen !== 'function') {
          throw new Error('Invalid game instance created')
        }
        
        // Validate the game is in a valid state
        if (newGame.isGameOver() && state.status === 'active') {
          console.warn('Game state mismatch: game is over but status is active')
        }
        
        setGame(newGame)
        setGameState(state)
      } catch (chessError) {
        console.error('Failed to create Chess instance:', chessError, 'FEN:', state.fen)
        setAiError('Invalid board position. Please start a new game.')
        // Try to keep the previous game state if available
        if (game && typeof game.fen === 'function') {
          console.log('Keeping previous game state due to FEN error')
        } else {
          // Last resort: create a default game
          try {
            const fallbackGame = new Chess()
            setGame(fallbackGame)
          } catch (fallbackError) {
            console.error('Failed to create fallback game:', fallbackError)
          }
        }
        return
      }
      
      const isWhiteTurn = state.current_turn === 'white'
      const playerIsWhite = playerColor === 'white'
      setIsPlayerTurn(mode === 'human_vs_ai' && isWhiteTurn === playerIsWhite)
      
      if (state.status === 'finished' || state.result) {
        setGameResult({
          status: formatGameResult(state.result || state.status),
          winner: state.winner,
        })
      }
      
      // Reset highlights when loading new state
      setSelectedSquare(null)
      setPossibleMoves([])
    } catch (error) {
      console.error('Failed to load game state:', error)
      
      // If game not found, show error and offer to start new game
      if (error.response?.status === 500 || error.response?.status === 404) {
        const errorMsg = error.response?.data?.error || 'Game not found'
        if (errorMsg.includes('not found')) {
          setAiError('Game session expired. Please start a new game.')
          // Clear stored game
          localStorage.removeItem('currentGame')
          clearCachedGameData(gameId)
        } else {
          setAiError(errorMsg)
        }
      } else {
        // For other errors, try to keep the game running
        console.warn('Error loading game state, but continuing with current state')
        // Ensure we have a valid game instance
        if (!game || typeof game.fen !== 'function') {
          try {
            const fallbackGame = new Chess()
            setGame(fallbackGame)
          } catch (fallbackError) {
            console.error('Failed to create fallback game after error:', fallbackError)
          }
        }
      }
    }
  }

  const updateHighlightedSquares = (chessGame) => {
    // Update highlights for possible moves
    const highlights = {}
    if (selectedSquare && possibleMoves.length > 0) {
      possibleMoves.forEach(move => {
        const targetSquare = move.slice(2)
        highlights[targetSquare] = 'highlight'
      })
    }
    setHighlightedSquares(highlights)
  }

  const makeAIMove = async () => {
    if (isThinking || gameState?.status !== 'active') {
      console.log('Skipping AI move - isThinking:', isThinking, 'status:', gameState?.status)
      return
    }
    
    setIsThinking(true)
    setAiError('')
    console.log('Making AI move...', { gameId, mode, difficulty })
    
    try {
      // Add timeout to prevent hanging
      const timeoutPromise = new Promise((_, reject) => 
        setTimeout(() => reject(new Error('AI move timeout after 10 seconds')), 10000)
      )
      
      const movePromise = api.post('/api/game/ai-move', {
        game_id: gameId,
        mode,
        difficulty,
      })
      
      const response = await Promise.race([movePromise, timeoutPromise])
      
      console.log('AI move response:', response.data)
      console.log('AI move info:', response.data.info)
      
      if (response.data.move) {
        // Update agent history FIRST before making the move to ensure it's captured
        if (response.data.info) {
          const info = response.data.info || {}
          console.log('Setting agentInfo with proposals:', Object.keys(info.all_proposals || {}))
          setAgentInfo(info)
          
          // Update agent history (with comprehensive error handling)
          try {
            const agentNamesRaw = info.agent_names || (info.all_proposals ? Object.keys(info.all_proposals) : [])
            const normalizedAgentNames = Array.isArray(agentNamesRaw)
              ? agentNamesRaw.filter(Boolean).map(name => normalizeAgentName(name))
              : []
            const selectedAgentName = normalizeAgentName(info.selected_agent || 'Unknown')
            
            // Log proposal details for debugging
            if (info.all_proposals) {
              console.log('Proposals received:', Object.entries(info.all_proposals).map(([name, data]) => ({
                name,
                move: data?.move,
                combined_score: data?.combined_score,
                agent_score: data?.agent_score,
                stockfish_score: data?.stockfish_score
              })))
            }
            
            const newHistory = {
              agent: selectedAgentName,
              move: response.data.move || 'N/A',
              proposals: info.proposal_count || (normalizedAgentNames.length || 0),
              agentNames: normalizedAgentNames,
              allProposals: info.all_proposals || {},
              selectedAgentRaw: info.selected_agent,
              timestamp: Date.now()
            }
            
            // Update history immediately to trigger stats recalculation
            setAgentHistory(prev => {
              const updated = [newHistory, ...prev].slice(0, 50)
              console.log('Updated agent history:', updated.length, 'entries', 'Latest:', newHistory)
              return updated
            })
          } catch (historyError) {
            console.error('Error updating agent history:', historyError)
            // Still create a minimal history entry
            setAgentHistory(prev => [{
              agent: 'Unknown',
              move: response.data.move || 'N/A',
              proposals: 0,
              agentNames: [],
              allProposals: {},
              selectedAgentRaw: null,
              timestamp: Date.now()
            }, ...prev].slice(0, 50))
          }
        } else {
          // Even if no info, create a history entry for tracking
          setAgentHistory(prev => [{
            agent: 'Unknown',
            move: response.data.move || 'N/A',
            proposals: 0,
            agentNames: [],
             allProposals: {},
             selectedAgentRaw: null,
            timestamp: Date.now()
          }, ...prev].slice(0, 50))
        }
        
        // Now make the move
        await makeMove(response.data.move)
        setAiError('')
      } else if (response.data.error) {
        console.error('AI move error:', response.data.error)
        setAiError(response.data.error)
        // Still try to continue with fallback
      } else {
        console.error('No move in response:', response.data)
        setAiError('AI did not return a move')
      }
    } catch (error) {
      console.error('Failed to get AI move:', error)
      const errorMsg = error.response?.data?.error || error.message || 'Failed to get AI move'
      setAiError(errorMsg)
      
      // If timeout or error, try to reload game state
      if (error.message?.includes('timeout')) {
        console.log('AI move timed out, reloading game state...')
        try {
          await loadGameState()
        } catch (reloadError) {
          console.error('Failed to reload after timeout:', reloadError)
        }
      }
    } finally {
      setIsThinking(false)
    }
  }

  const makeMove = async (moveUCI) => {
    try {
      const response = await api.post('/api/game/move', {
        game_id: gameId,
        move: moveUCI,
      })
      
      if (response.data.valid && response.data.fen) {
        try {
          const newGame = new Chess(response.data.fen)
          // Validate the game instance before setting it
          if (newGame && typeof newGame.fen === 'function') {
            setGame(newGame)
          } else {
            console.warn('Invalid game instance created, will reload from server')
          }
        } catch (chessError) {
          console.error('Failed to create Chess instance after move:', chessError)
          // Still try to load game state from server
        }
        
        // Always reload game state to ensure sync
        try {
          await loadGameState()
        } catch (reloadError) {
          console.error('Failed to reload game state after move:', reloadError)
          // Try to at least update the game with the FEN from response
          if (response.data.fen) {
            try {
              const fallbackGame = new Chess(response.data.fen)
              if (fallbackGame && typeof fallbackGame.fen === 'function') {
                setGame(fallbackGame)
              }
            } catch (fenError) {
              console.error('Failed to create fallback game:', fenError)
            }
          }
        }
        
        if (response.data.status === 'finished' || response.data.result) {
          setGameResult({
            status: formatGameResult(response.data.result || response.data.status),
            winner: response.data.winner,
          })
        }
      } else {
        console.error('Invalid move response:', response.data)
        // Reload game state to sync
        try {
          await loadGameState()
        } catch (reloadError) {
          console.error('Failed to reload after invalid move response:', reloadError)
        }
      }
    } catch (error) {
      console.error('Failed to make move:', error)
      // Try to reload game state to recover
      try {
        await loadGameState()
      } catch (reloadError) {
        console.error('Failed to reload game state after move error:', reloadError)
        // Last resort: try to keep current game state if possible
        if (game && typeof game.fen === 'function') {
          console.log('Keeping current game state as fallback')
        } else {
          // If game is invalid, try to create a new one
          try {
            const fallbackGame = new Chess()
            setGame(fallbackGame)
          } catch (fallbackError) {
            console.error('Failed to create fallback game:', fallbackError)
          }
        }
      }
    }
  }

  const onSquareClick = async (square) => {
    if (mode !== 'human_vs_ai' || !isPlayerTurn || isThinking) return
    
    if (selectedSquare === square) {
      setSelectedSquare(null)
      setPossibleMoves([])
      return
    }

    const piece = game.get(square)
    if (piece && piece.color === (playerColor === 'white' ? 'w' : 'b')) {
      setSelectedSquare(square)
      try {
        const response = await api.post('/api/game/possible-moves', {
          game_id: gameId,
          square,
        })
        setPossibleMoves(response.data.moves || [])
      } catch (error) {
        console.error('Failed to get possible moves:', error)
      }
    } else if (selectedSquare) {
      const moveUCI = selectedSquare + square
      // Check for promotion moves
      const fullMove = possibleMoves.find(m => m.startsWith(selectedSquare + square))
      if (fullMove || possibleMoves.includes(moveUCI)) {
        await makeMove(fullMove || moveUCI)
        setSelectedSquare(null)
        setPossibleMoves([])
        updateHighlightedSquares(game)
      }
    }
  }

  const onPieceDrop = async (sourceSquare, targetSquare) => {
    if (mode !== 'human_vs_ai' || !isPlayerTurn || isThinking) return false
    
    try {
      const response = await api.post('/api/game/possible-moves', {
        game_id: gameId,
        square: sourceSquare,
      })
      const moves = response.data.moves || []
      const moveUCI = moves.find(m => m.startsWith(sourceSquare + targetSquare)) || (sourceSquare + targetSquare)
      
      if (moves.some(m => m.startsWith(sourceSquare + targetSquare))) {
        await makeMove(moveUCI)
        setSelectedSquare(null)
        setPossibleMoves([])
        updateHighlightedSquares(game)
        return true
      }
    } catch (error) {
      console.error('Failed to validate move:', error)
    }
    return false
  }
  const squareStyles = useMemo(() => {
    const styles = {}
    
    // Highlight selected square
    if (selectedSquare) {
      styles[selectedSquare] = {
        backgroundColor: 'rgba(59, 130, 246, 0.45)',
        border: '3px solid rgba(59, 130, 246, 0.8)'
      }
    }
    
    // Highlight check/checkmate in red
    if (gameState?.is_check) {
      const kingSquare = findKingSquare(game, gameState.current_turn)
      if (kingSquare) {
        styles[kingSquare] = {
          ...styles[kingSquare],
          backgroundColor: 'rgba(239, 68, 68, 0.7)',
          border: '3px solid rgba(239, 68, 68, 1)',
          boxShadow: '0 0 10px rgba(239, 68, 68, 0.8)'
        }
      }
    }
    
    // Highlight possible moves with box style
    if (possibleMoves && possibleMoves.length > 0) {
      possibleMoves.forEach(move => {
        const target = move.slice(2)
        const source = move.slice(0, 2)
        const targetPiece = game.get(target)
        
        // Check if it's a capture
        if (targetPiece) {
          // Capture move - red/orange box
          styles[target] = {
            ...styles[target],
            border: '3px solid rgba(239, 68, 68, 0.9)',
            backgroundColor: 'rgba(239, 68, 68, 0.3)',
            boxShadow: '0 0 8px rgba(239, 68, 68, 0.6)'
          }
        } else {
          // Regular move - green box
          styles[target] = {
            ...styles[target],
            border: '3px solid rgba(34, 197, 94, 0.8)',
            backgroundColor: 'rgba(34, 197, 94, 0.2)',
            boxShadow: '0 0 6px rgba(34, 197, 94, 0.4)'
          }
        }
      })
    }
    
    return styles
  }, [selectedSquare, possibleMoves, gameState?.is_check, gameState?.current_turn, game])
  
  // Helper function to find king square (use function declaration so it's hoisted)
  function findKingSquare(chessGame, color) {
    const squares = [
      'a1', 'b1', 'c1', 'd1', 'e1', 'f1', 'g1', 'h1',
      'a2', 'b2', 'c2', 'd2', 'e2', 'f2', 'g2', 'h2',
      'a3', 'b3', 'c3', 'd3', 'e3', 'f3', 'g3', 'h3',
      'a4', 'b4', 'c4', 'd4', 'e4', 'f4', 'g4', 'h4',
      'a5', 'b5', 'c5', 'd5', 'e5', 'f5', 'g5', 'h5',
      'a6', 'b6', 'c6', 'd6', 'e6', 'f6', 'g6', 'h6',
      'a7', 'b7', 'c7', 'd7', 'e7', 'f7', 'g7', 'h7',
      'a8', 'b8', 'c8', 'd8', 'e8', 'f8', 'g8', 'h8',
    ]
    for (let square of squares) {
      const piece = chessGame.get(square)
      if (piece && piece.type === 'k' && piece.color === (color === 'white' ? 'w' : 'b')) {
        return square
      }
    }
    return null
  }

  const customBoardStyle = {
    borderRadius: '12px',
    boxShadow: '0 20px 60px rgba(0,0,0,0.3), 0 0 0 1px rgba(0,0,0,0.1)',
  }

  const resetBoardFromCache = (fallbackFen) => {
    try {
      const fenToUse = fallbackFen || cachedGameData?.fen || cachedGameData?.state?.fen || initialFen || undefined
      const resetGame = new Chess(fenToUse)
      setGame(resetGame)
    } catch (error) {
      console.error('Failed to reset board from cache:', error)
      try {
        setGame(new Chess())
      } catch (fallbackError) {
        console.error('Failed to reset to default board:', fallbackError)
      }
    }
  }

  const renderBoardFallback = (title, message, showReset = true) => (
    <div className="flex items-center justify-center h-[600px] text-white">
      <div className="text-center">
        <div className="text-xl mb-2 font-semibold">{title}</div>
        {message && <div className="text-sm mb-4 text-white/80">{message}</div>}
        <div className="flex flex-col sm:flex-row gap-3 justify-center">
          <button
            onClick={loadGameState}
            className="bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700"
          >
            Reload Game
          </button>
          {showReset && (
            <button
              onClick={() => resetBoardFromCache()}
              className="bg-white/20 text-white px-4 py-2 rounded-lg hover:bg-white/30"
            >
              Reset Board
            </button>
          )}
        </div>
      </div>
    </div>
  )

  const renderBoard = () => {
    if (!game) {
      console.warn('Game instance missing while rendering board')
      return renderBoardFallback('Board not initialized', 'Click reload to recover the board state.')
    }

    if (typeof game.fen !== 'function') {
      console.warn('game.fen is not a function')
      return renderBoardFallback('Board state invalid', 'Unable to read the board state. Reloading will usually fix it.')
    }

    let fen
    try {
      fen = game.fen()
    } catch (error) {
      console.error('Failed to compute FEN while rendering board:', error)
      return renderBoardFallback('Unable to render board', error.message || 'Unknown error.')
    }

    if (!fen || typeof fen !== 'string') {
      console.warn('Invalid FEN received while rendering:', fen)
      return renderBoardFallback('Invalid board position', 'The board state was corrupted. Reload to sync with the server.')
    }

    return (
      <div className="mx-auto flex justify-center items-center">
        <div style={{ width: boardWidth, height: boardWidth, maxWidth: '100%' }}>
          <Chessboard
            position={fen}
            onSquareClick={onSquareClick}
            onPieceDrop={onPieceDrop}
            customSquareStyles={squareStyles}
            boardOrientation={playerColor === 'black' ? 'black' : 'white'}
            arePiecesDraggable={mode === 'human_vs_ai' && isPlayerTurn && !isThinking}
            customBoardStyle={{ ...customBoardStyle, width: '100%', height: '100%' }}
          />
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen p-4 bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="flex justify-between items-center mb-6">
          <button
            onClick={() => navigate('/dashboard')}
            className="bg-white/10 text-white px-4 py-2 rounded-lg hover:bg-white/20 transition"
          >
            ← Back to Dashboard
          </button>
          <div className="text-white">
            <div className="text-sm opacity-75">Mode: {mode === 'human_vs_ai' ? 'Human vs AI' : 'AI vs AI'}</div>
            <div className="text-sm opacity-75">Difficulty: {difficulty}</div>
            {mode === 'ai_vs_ai' && (
              <div className="mt-2 flex gap-4 text-xs">
                <div className="flex items-center gap-1">
                  <div className="w-3 h-3 bg-blue-500 rounded"></div>
                  <span>Arbitrated AI</span>
                </div>
                <div className="flex items-center gap-1">
                  <div className="w-3 h-3 bg-gray-400 rounded"></div>
                  <span>Random AI</span>
                </div>
              </div>
            )}
          </div>
        </div>

        <div className="grid lg:grid-cols-3 gap-6 lg:h-[calc(100vh-140px)]">
          {/* Chess Board */}
          <div className="lg:col-span-2 flex flex-col h-full">
            <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-4 lg:p-6 shadow-2xl relative flex-1 flex items-center justify-center" style={customBoardStyle}>
              {isThinking && (
                <div className="absolute inset-0 flex items-center justify-center bg-black/50 rounded-2xl z-10">
                  <div className="text-white text-xl font-bold">AI is thinking...</div>
                </div>
              )}
              
              <div className="relative w-full flex justify-center items-center">
                {renderBoard()}
              </div>
            </div>

          </div>

          {/* Side Panel */}
          <div className="space-y-4 lg:h-full lg:overflow-y-auto">
            {/* Game Status */}
            <div className="bg-white/10 backdrop-blur-lg rounded-xl p-6 text-white">
              <h3 className="text-xl font-bold mb-4">Game Status</h3>
              <div className="space-y-2">
                <div>
                  <span className="opacity-75">Turn: </span>
                  <span className="font-semibold">
                    {gameState?.current_turn === 'white' ? '⚪ White' : '⚫ Black'}
                  </span>
                </div>
                <div>
                  <span className="opacity-75">Status: </span>
                  <span className="font-semibold capitalize">{gameState?.status || 'Loading...'}</span>
                </div>
                {gameState?.is_check && gameState?.status === 'active' && (
                  <div className="text-red-400 font-semibold bg-red-900/30 px-3 py-2 rounded border-2 border-red-500">
                    ⚠️ CHECK!
                  </div>
                )}
                {gameState?.result === 'checkmate' && (
                  <div className="text-red-400 font-bold bg-red-900/40 px-3 py-2 rounded border-2 border-red-600 text-lg">
                    🔴 CHECKMATE!
                  </div>
                )}
                {aiError && (
                  <div className="text-red-400 text-sm mb-2 p-2 bg-red-900/20 rounded">
                    {aiError}
                    {aiError.includes('expired') || aiError.includes('not found') ? (
                      <div className="mt-2">
                        <button
                          onClick={() => navigate('/game-control')}
                          className="bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700 text-sm"
                        >
                          Start New Game
                        </button>
                      </div>
                    ) : null}
                  </div>
                )}
                {mode === 'human_vs_ai' && !isPlayerTurn && gameState?.status === 'active' && !aiError && (
                  <button
                    onClick={makeAIMove}
                    disabled={isThinking}
                    className="mt-3 bg-primary-600 text-white px-4 py-2 rounded-lg disabled:opacity-50 hover:bg-primary-700"
                  >
                    {isThinking ? 'AI is thinking...' : 'Force AI Move'}
                  </button>
                )}
                {mode === 'human_vs_ai' && (
                  <div className="mt-4 pt-4 border-t border-white/20">
                    <div className="opacity-75 text-sm">Your Color:</div>
                    <div className="font-semibold">
                      {playerColor === 'white' ? '⚪ White' : '⚫ Black'}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Agents Panel */}
            {(mode === 'human_vs_ai' || mode === 'ai_vs_ai') && (
              <div className="bg-white/10 backdrop-blur-lg rounded-xl p-6 text-white">
                <h3 className="text-2xl font-bold mb-4 text-amber-200">Agents</h3>
                
                {/* Agent Performance Bars - live per move */}
                <div className="space-y-4">
                  {liveAgentStats ? (
                    liveAgentStats.entries.map(entry => {
                      // Calculate percentage based on relative strength
                      let rawPercent = 0
                      if (entry.hasProposal && entry.combined !== null && liveAgentStats.maxScore > 0) {
                        const absScore = Math.abs(entry.combined)
                        rawPercent = Math.min(100, Math.max(0, (absScore / liveAgentStats.maxScore) * 100))
                      }
                      
                      // Visual percentage: minimum 8% for visibility, scale up based on strength
                      const visualPercent = entry.hasProposal && entry.combined !== null
                        ? Math.max(8, Math.min(100, rawPercent || 8))
                        : (entry.status === 'idle' ? 4 : 6)
                      
                      const barColor = entry.isSelected
                        ? 'bg-amber-400'
                        : entry.status === 'filtered'
                          ? 'bg-rose-400'
                          : entry.hasProposal
                            ? 'bg-emerald-400'
                            : 'bg-gray-500'
                      
                      const statusText = entry.isSelected
                        ? 'Selected (Played)'
                        : entry.status === 'filtered'
                          ? 'Filtered (Draw avoided)'
                          : entry.hasProposal
                            ? 'Proposed'
                            : 'Idle'
                      
                      const statusDetail = (() => {
                        if (entry.isSelected) {
                          return 'Move executed on board'
                        }
                        if (entry.status === 'filtered') {
                          return 'Filtered out to prevent a draw sequence'
                        }
                        if (entry.hasProposal) {
                          return entry.combined !== null
                            ? `Score: ${entry.combined.toFixed(1)}`
                            : 'Awaiting Stockfish score'
                        }
                        return 'No proposal this move'
                      })()
                      
                      return (
                        <div key={entry.name} className="p-3 bg-white/5 rounded-lg border border-white/10">
                          <div className="flex items-center justify-between text-sm font-semibold">
                            <span>{entry.name}</span>
                            <span className={entry.isSelected ? 'text-amber-300' : entry.status === 'filtered' ? 'text-rose-300' : entry.hasProposal ? 'text-emerald-300' : 'text-gray-400'}>
                              {statusText}
                            </span>
                          </div>
                          <div className="text-xs text-white/70 mt-1">
                            Move:{' '}
                            <span className="font-mono">
                              {entry.move}
                            </span>
                          </div>
                          <div className="flex items-center justify-between text-xs font-semibold mt-2">
                            <span className={entry.hasProposal ? 'text-emerald-300' : 'text-gray-400'}>
                              {entry.hasProposal && entry.combined !== null
                                ? `${Math.round(rawPercent)}% Proposal Strength`
                                : 'No proposal yet'}
                            </span>
                            {entry.combined !== null && entry.hasProposal && (
                              <span className="text-white/90 font-mono">
                                {entry.combined > 0 ? '+' : ''}{entry.combined.toFixed(1)}
                              </span>
                            )}
                          </div>
                          <div className="relative w-full h-4 bg-white/10 rounded-full mt-2 overflow-hidden shadow-inner">
                            <div
                              className={`${barColor} h-full transition-all duration-500 ease-out rounded-full`}
                              style={{ width: `${visualPercent}%` }}
                            >
                              {entry.hasProposal && entry.combined !== null && rawPercent > 15 && (
                                <span className="absolute inset-0 flex items-center justify-center text-[10px] font-bold text-white">
                                  {Math.round(rawPercent)}%
                                </span>
                              )}
                            </div>
                          </div>
                          <div className="text-[11px] text-white/60 mt-1">
                            {statusDetail}
                            {entry.filteredReason && (
                              <span className="ml-1 text-rose-200">
                                ({entry.filteredReason === 'draw_avoidance' ? 'Draw avoided' : entry.filteredReason})
                              </span>
                            )}
                          </div>
                        </div>
                      )
                    })
                  ) : (
                    <div className="text-sm text-gray-400 text-center py-4">
                      Agent stats appear once the AI makes the first move.
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Game Result Modal */}
        {gameResult && (
          <div 
            className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-[9999]"
            style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0 }}
            onClick={(e) => {
              // Prevent closing on background click - require button click
              e.stopPropagation()
            }}
          >
            <div 
              className="bg-white rounded-2xl p-8 max-w-md w-full mx-4 shadow-2xl relative z-[10000]"
              onClick={(e) => e.stopPropagation()}
            >
              <h2 className="text-3xl font-bold text-center mb-6 text-gray-900">Game Over!</h2>
              <div className="text-center mb-6">
                {gameResult.status === 'checkmate' && (
                  <div>
                    <div className="text-6xl mb-4">🎉</div>
                    <div className="text-2xl font-bold text-gray-800">
                      {getWinnerLabel(mode, playerColor, gameResult.winner)}
                    </div>
                    <div className="text-gray-600 mt-2">Checkmate!</div>
                  </div>
                )}
                {gameResult.status === 'stalemate' && (
                  <div>
                    <div className="text-6xl mb-4">🤝</div>
                    <div className="text-2xl font-bold text-gray-800">Stalemate</div>
                    <div className="text-gray-600 mt-2">It's a draw!</div>
                  </div>
                )}
                {gameResult.status && !['checkmate', 'stalemate'].includes(gameResult.status) && (
                  <div>
                    <div className="text-6xl mb-4">🤝</div>
                    <div className="text-2xl font-bold text-gray-800">
                      {gameResult.status === 'draw' ? 'Draw' : getWinnerLabel(mode, playerColor, gameResult.winner)}
                    </div>
                    <div className="text-gray-600 mt-2 capitalize">{gameResult.status.replace('_', ' ')}</div>
                  </div>
                )}
                {!gameResult.status && (
                  <div>
                    <div className="text-6xl mb-4">🏁</div>
                    <div className="text-2xl font-bold text-gray-800">Game Finished</div>
                    <div className="text-gray-600 mt-2">Result unavailable.</div>
                  </div>
                )}
              </div>
              <div className="flex gap-4">
                <button
                  onClick={() => {
                    setGameResult(null)
                    navigate('/game-control')
                  }}
                  className="flex-1 bg-primary-600 text-white py-3 rounded-lg font-semibold hover:bg-primary-700 transition"
                >
                  New Game
                </button>
                <button
                  onClick={() => {
                    setGameResult(null)
                    navigate('/dashboard')
                  }}
                  className="flex-1 bg-gray-300 text-gray-800 py-3 rounded-lg font-semibold hover:bg-gray-400 transition"
                >
                  Dashboard
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

