// WealthGenie Authentication - Vanilla JavaScript
const API_BASE_URL = "http://localhost:5000/api"

// DOM elements
const loginForm = document.getElementById("login-form")
const emailInput = document.getElementById("email")
const passwordInput = document.getElementById("password")
const errorMessage = document.getElementById("error-message")
const successMessage = document.getElementById("success-message")

// Initialize event listeners
document.addEventListener("DOMContentLoaded", () => {
  loginForm.addEventListener("submit", handleLogin)

  // Check if user is already logged in
  checkAuthStatus()
})

// Show error message
function showError(message) {
  errorMessage.textContent = message
  errorMessage.style.display = "block"
  successMessage.style.display = "none"
}

// Show success message
function showSuccess(message) {
  successMessage.textContent = message
  successMessage.style.display = "block"
  errorMessage.style.display = "none"
}

// Hide messages
function hideMessages() {
  errorMessage.style.display = "none"
  successMessage.style.display = "none"
}

// Handle email/password login
async function handleLogin(event) {
  event.preventDefault()
  hideMessages()

  const email = emailInput.value.trim()
  const password = passwordInput.value.trim()

  if (!email || !password) {
    showError("Please enter both email and password")
    return
  }

  // Disable form during submission
  const submitBtn = loginForm.querySelector('button[type="submit"]')
  submitBtn.disabled = true
  submitBtn.textContent = "Signing In..."

  try {
    const response = await fetch(`${API_BASE_URL}/auth/login`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      credentials: "include", // Include cookies for session management
      body: JSON.stringify({ email, password }),
    })

    const data = await response.json()

    if (response.ok) {
      showSuccess("Login successful! Redirecting to dashboard...")

      // Store user info in localStorage
      localStorage.setItem("user_id", data.user_id)
      localStorage.setItem("user_email", email)

      // Redirect to dashboard after short delay
      setTimeout(() => {
        window.location.href = "dashboard.html"
      }, 1500)
    } else {
      showError(data.error || "Login failed. Please try again.")
    }
  } catch (error) {
    console.error("Login error:", error)
    showError("Network error. Please check your connection and try again.")
  } finally {
    // Re-enable form
    submitBtn.disabled = false
    submitBtn.textContent = "Sign In"
  }
}

// Handle Google OAuth login
async function handleGoogleLogin() {
  // For demo purposes, simulate Google OAuth
  showSuccess("Google OAuth integration coming soon! Use email/password for now.")

  // In a real implementation, this would redirect to Google OAuth
  // window.location.href = `${API_BASE_URL}/auth/google`;
}

// Toggle between login and signup modes
function toggleSignup() {
  // For now, just show a message
  showSuccess("Signup functionality coming soon! Use demo@wealthgenie.com / demo123 to test.")
}

// Check if user is already authenticated
async function checkAuthStatus() {
  const userId = localStorage.getItem("user_id")
  if (userId) {
    // User might already be logged in, check with server
    try {
      const response = await fetch(`${API_BASE_URL}/dashboard/overview`, {
        credentials: "include",
      })

      if (response.ok) {
        // User is authenticated, redirect to dashboard
        window.location.href = "dashboard.html"
      } else {
        // Clear invalid session data
        localStorage.removeItem("user_id")
        localStorage.removeItem("user_email")
      }
    } catch (error) {
      console.error("Auth check error:", error)
      // Clear potentially invalid session data
      localStorage.removeItem("user_id")
      localStorage.removeItem("user_email")
    }
  }
}

// Utility function for API calls
async function apiCall(endpoint, options = {}) {
  const defaultOptions = {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...defaultOptions,
    ...options,
  })

  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.error || "API call failed")
  }

  return response.json()
}
