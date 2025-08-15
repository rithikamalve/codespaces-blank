// WealthGenie API Utilities - Centralized API Management
const API_CONFIG = {
  BASE_URL: "http://localhost:5000/api",
  TIMEOUT: 30000,
  RETRY_ATTEMPTS: 3,
}

// API utility class
class WealthGenieAPI {
  constructor() {
    this.baseURL = API_CONFIG.BASE_URL
    this.timeout = API_CONFIG.TIMEOUT
  }

  // Generic API call method with error handling and retries
  async apiCall(endpoint, options = {}, retryCount = 0) {
    const defaultOptions = {
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
      },
    }

    const config = { ...defaultOptions, ...options }

    try {
      const controller = new AbortController()
      const timeoutId = setTimeout(() => controller.abort(), this.timeout)

      const response = await fetch(`${this.baseURL}${endpoint}`, {
        ...config,
        signal: controller.signal,
      })

      clearTimeout(timeoutId)

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new APIError(errorData.error || `HTTP ${response.status}`, response.status, errorData)
      }

      return await response.json()
    } catch (error) {
      if (error.name === "AbortError") {
        throw new APIError("Request timeout", 408)
      }

      // Retry logic for network errors
      if (retryCount < API_CONFIG.RETRY_ATTEMPTS && this.shouldRetry(error)) {
        console.log(`Retrying API call to ${endpoint}, attempt ${retryCount + 1}`)
        await this.delay(1000 * (retryCount + 1)) // Exponential backoff
        return this.apiCall(endpoint, options, retryCount + 1)
      }

      throw error
    }
  }

  // Check if error should trigger a retry
  shouldRetry(error) {
    return (
      error instanceof TypeError || // Network error
      (error instanceof APIError && error.status >= 500) // Server error
    )
  }

  // Delay utility for retries
  delay(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms))
  }

  // Authentication APIs
  async login(email, password) {
    return this.apiCall("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    })
  }

  async signup(email, password) {
    return this.apiCall("/auth/signup", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    })
  }

  async logout() {
    return this.apiCall("/auth/logout", {
      method: "POST",
    })
  }

  // File upload API
  async uploadFile(file) {
    const formData = new FormData()
    formData.append("file", file)

    return this.apiCall("/upload", {
      method: "POST",
      headers: {}, // Remove Content-Type to let browser set it for FormData
      body: formData,
    })
  }

  // Dashboard APIs
  async getDashboardOverview() {
    return this.apiCall("/dashboard/overview")
  }

  async getIncomeAnalytics() {
    return this.apiCall("/analytics/income")
  }

  async getExpenseAnalytics() {
    return this.apiCall("/analytics/expenses")
  }

  async getEMIs() {
    return this.apiCall("/emis")
  }

  async getAISuggestions() {
    return this.apiCall("/ai/suggestions")
  }

  // Chatbot API
  async sendChatMessage(message) {
    return this.apiCall("/chatbot", {
      method: "POST",
      body: JSON.stringify({ message }),
    })
  }

  // Health check
  async healthCheck() {
    try {
      const response = await fetch(`${this.baseURL.replace("/api", "")}/health`, {
        method: "GET",
        credentials: "include",
      })
      return response.ok
    } catch {
      return false
    }
  }
}

// Custom API Error class
class APIError extends Error {
  constructor(message, status = 500, data = {}) {
    super(message)
    this.name = "APIError"
    this.status = status
    this.data = data
  }
}

// Global API instance
const api = new WealthGenieAPI()

// Connection status manager
class ConnectionManager {
  constructor() {
    this.isOnline = navigator.onLine
    this.listeners = []

    // Listen for online/offline events
    window.addEventListener("online", () => {
      this.isOnline = true
      this.notifyListeners("online")
    })

    window.addEventListener("offline", () => {
      this.isOnline = false
      this.notifyListeners("offline")
    })

    // Periodic health check
    this.startHealthCheck()
  }

  addListener(callback) {
    this.listeners.push(callback)
  }

  removeListener(callback) {
    this.listeners = this.listeners.filter((listener) => listener !== callback)
  }

  notifyListeners(status) {
    this.listeners.forEach((callback) => callback(status))
  }

  async startHealthCheck() {
    setInterval(async () => {
      if (this.isOnline) {
        const isHealthy = await api.healthCheck()
        if (!isHealthy) {
          this.notifyListeners("api-down")
        }
      }
    }, 30000) // Check every 30 seconds
  }
}

// Global connection manager
const connectionManager = new ConnectionManager()

// Utility functions for common API patterns
const APIUtils = {
  // Handle API errors with user-friendly messages
  handleError(error, context = "") {
    console.error(`API Error ${context}:`, error)

    let userMessage = "An unexpected error occurred. Please try again."

    if (error instanceof APIError) {
      switch (error.status) {
        case 401:
          userMessage = "Please log in to continue."
          // Redirect to login if needed
          if (window.location.pathname !== "/" && window.location.pathname !== "/index.html") {
            localStorage.removeItem("user_id")
            localStorage.removeItem("user_email")
            window.location.href = "index.html"
          }
          break
        case 403:
          userMessage = "You don't have permission to perform this action."
          break
        case 404:
          userMessage = "The requested resource was not found."
          break
        case 408:
          userMessage = "Request timeout. Please check your connection and try again."
          break
        case 429:
          userMessage = "Too many requests. Please wait a moment and try again."
          break
        case 500:
          userMessage = "Server error. Please try again later."
          break
        default:
          userMessage = error.message || userMessage
      }
    } else if (error instanceof TypeError) {
      userMessage = "Network error. Please check your internet connection."
    }

    return userMessage
  },

  // Show loading state
  showLoading(element, message = "Loading...") {
    if (element) {
      element.innerHTML = `
        <div class="loading-spinner">
          <div class="spinner"></div>
          <span>${message}</span>
        </div>
      `
    }
  },

  // Show error state
  showError(element, message, retryCallback = null) {
    if (element) {
      element.innerHTML = `
        <div class="error-state">
          <svg class="error-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L4.082 16.5c-.77.833.192 2.5 1.732 2.5z"/>
          </svg>
          <p>${message}</p>
          ${retryCallback ? '<button class="retry-btn" onclick="' + retryCallback + '">Try Again</button>' : ""}
        </div>
      `
    }
  },

  // Format currency consistently
  formatCurrency(amount, options = {}) {
    const defaults = {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }

    return new Intl.NumberFormat("en-IN", { ...defaults, ...options }).format(amount)
  },

  // Format dates consistently
  formatDate(date, options = {}) {
    const defaults = {
      year: "numeric",
      month: "short",
      day: "numeric",
    }

    return new Date(date).toLocaleDateString("en-IN", { ...defaults, ...options })
  },

  // Debounce function for search/filter inputs
  debounce(func, wait) {
    let timeout
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout)
        func(...args)
      }
      clearTimeout(timeout)
      timeout = setTimeout(later, wait)
    }
  },

  // Local storage helpers with error handling
  setLocalStorage(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value))
    } catch (error) {
      console.error("Failed to save to localStorage:", error)
    }
  },

  getLocalStorage(key, defaultValue = null) {
    try {
      const item = localStorage.getItem(key)
      return item ? JSON.parse(item) : defaultValue
    } catch (error) {
      console.error("Failed to read from localStorage:", error)
      return defaultValue
    }
  },
}

// Export for use in other files
if (typeof module !== "undefined" && module.exports) {
  module.exports = { api, APIError, connectionManager, APIUtils }
} else {
  // Browser environment
  window.WealthGenieAPI = { api, APIError, connectionManager, APIUtils }
}
