import { createContext, useContext, useState, useEffect } from 'react'
import axios from 'axios'

const AuthContext = createContext()

export function useAuth() {
  return useContext(AuthContext)
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  const api = axios.create({
    baseURL: 'http://localhost:5000',
    headers: {
      'Content-Type': 'application/json',
    },
  })

  // Add token to requests
  api.interceptors.request.use((config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
      // Only log for game-related endpoints to reduce console noise
      if (config.url && config.url.includes('/game/')) {
        console.log('Token added to request:', config.url)
      }
    } else {
      console.warn('No token found in localStorage for request:', config.url)
    }
    return config
  }, (error) => {
    return Promise.reject(error)
  })

  // Handle response errors
  api.interceptors.response.use(
    (response) => response,
    (error) => {
      // Don't auto-redirect - let components handle errors
      // Only clear token on 401, but don't redirect automatically
      if (error.response?.status === 401) {
        // Only clear token if it's an auth endpoint or if explicitly needed
        const url = error.config?.url || ''
        if (url.includes('/auth/verify') || url.includes('/auth/login') || url.includes('/auth/register')) {
          localStorage.removeItem('token')
          setUser(null)
        }
      }
      // Always reject so components can handle errors appropriately
      return Promise.reject(error)
    }
  )

  useEffect(() => {
    checkAuth()
  }, [])

  const checkAuth = async () => {
    const token = localStorage.getItem('token')
    if (token) {
      try {
        const response = await api.get('/api/auth/verify')
        setUser(response.data.user)
      } catch (error) {
        localStorage.removeItem('token')
        setUser(null)
      }
    }
    setLoading(false)
  }

  const login = async (username, password) => {
    try {
      const response = await api.post('/api/auth/login', { username, password })
      localStorage.setItem('token', response.data.access_token)
      setUser(response.data.user)
      return { success: true }
    } catch (error) {
      // Handle 422 and other errors
      if (error.response?.status === 401 || error.response?.status === 422) {
        localStorage.removeItem('token')
        setUser(null)
      }
      return {
        success: false,
        error: error.response?.data?.error || error.message || 'Login failed',
      }
    }
  }

  const signup = async (username, email, password) => {
    try {
      const response = await api.post('/api/auth/register', {
        username,
        email,
        password,
      })
      localStorage.setItem('token', response.data.access_token)
      setUser(response.data.user)
      return { success: true }
    } catch (error) {
      // Handle 422 and other errors
      if (error.response?.status === 401 || error.response?.status === 422) {
        localStorage.removeItem('token')
        setUser(null)
      }
      return {
        success: false,
        error: error.response?.data?.error || error.message || 'Signup failed',
      }
    }
  }

  const logout = () => {
    localStorage.removeItem('token')
    setUser(null)
  }

  const value = {
    user,
    login,
    signup,
    logout,
    api,
    loading,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

