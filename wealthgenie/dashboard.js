// WealthGenie Dashboard - Vanilla JavaScript
const API_BASE_URL = "http://localhost:5000/api"

// Global state
const dashboardData = {
  overview: null,
  income: null,
  expenses: null,
  emis: null,
  suggestions: null,
}

let currentSection = "overview"

// DOM elements
const sidebar = document.getElementById("sidebar")
const sidebarToggle = document.getElementById("sidebarToggle")
const mobileMenuBtn = document.getElementById("mobileMenuBtn")
const chatbotToggle = document.getElementById("chatbotToggle")
const chatbotPanel = document.getElementById("chatbotPanel")
const chatbotClose = document.getElementById("chatbotClose")
const chatbotInput = document.getElementById("chatbotInput")
const chatbotSend = document.getElementById("chatbotSend")
const chatbotMessages = document.getElementById("chatbotMessages")

// Initialize dashboard
document.addEventListener("DOMContentLoaded", () => {
  checkAuth()
  initializeEventListeners()
  loadDashboardData()
  setupChartContainers()
})

// Check authentication
function checkAuth() {
  const userId = localStorage.getItem("user_id")
  const userEmail = localStorage.getItem("user_email")

  if (!userId) {
    window.location.href = "index.html"
    return
  }

  // Update user info in sidebar
  document.getElementById("userName").textContent = userEmail?.split("@")[0] || "User"
  document.getElementById("userEmail").textContent = userEmail || "user@example.com"
}

// Initialize event listeners
function initializeEventListeners() {
  // Navigation
  const navLinks = document.querySelectorAll(".nav-link")
  navLinks.forEach((link) => {
    link.addEventListener("click", (e) => {
      const section = e.currentTarget.dataset.section
      switchSection(section)
    })
  })

  // Mobile menu
  mobileMenuBtn?.addEventListener("click", toggleSidebar)
  sidebarToggle?.addEventListener("click", toggleSidebar)

  // Chatbot
  chatbotToggle?.addEventListener("click", toggleChatbot)
  chatbotClose?.addEventListener("click", closeChatbot)
  chatbotSend?.addEventListener("click", sendChatMessage)
  chatbotInput?.addEventListener("keypress", (e) => {
    if (e.key === "Enter") sendChatMessage()
  })

  // Filter controls
  const filterSelects = document.querySelectorAll(".filter-select")
  filterSelects.forEach((select) => {
    select.addEventListener("change", handleFilterChange)
  })
}

// Navigation functions
function switchSection(sectionName) {
  // Update active nav link
  document.querySelectorAll(".nav-link").forEach((link) => {
    link.classList.remove("active")
  })
  document.querySelector(`[data-section="${sectionName}"]`).classList.add("active")

  // Update content sections
  document.querySelectorAll(".content-section").forEach((section) => {
    section.classList.remove("active")
  })
  document.getElementById(`${sectionName}-section`).classList.add("active")

  // Update header title
  const titles = {
    overview: { title: "Financial Overview", subtitle: "Track your financial health at a glance" },
    income: { title: "Income Analytics", subtitle: "Analyze your income sources and trends" },
    expenses: { title: "Expense Analytics", subtitle: "Monitor your spending patterns" },
    savings: { title: "Savings Tracker", subtitle: "Track your savings goals and progress" },
    categories: { title: "Category Analysis", subtitle: "Understand your spending by category" },
    emis: { title: "EMI & Loan Tracker", subtitle: "Manage your loans and EMI payments" },
    suggestions: { title: "AI Suggestions", subtitle: "Get personalized financial recommendations" },
  }

  const titleInfo = titles[sectionName]
  document.getElementById("sectionTitle").textContent = titleInfo.title
  document.getElementById("sectionSubtitle").textContent = titleInfo.subtitle

  currentSection = sectionName

  // Load section-specific data
  loadSectionData(sectionName)
}

function toggleSidebar() {
  sidebar.classList.toggle("open")
  sidebar.classList.toggle("collapsed")
}

// Data loading functions
async function loadDashboardData() {
  try {
    showProgress("Loading dashboard data...")

    // Load overview data
    const overviewResponse = await fetch(`${API_BASE_URL}/dashboard/overview`, {
      credentials: "include",
    })

    if (overviewResponse.ok) {
      dashboardData.overview = await overviewResponse.json()
      updateOverviewSection()
    }

    hideProgress()
  } catch (error) {
    console.error("Error loading dashboard data:", error)
    showError("Failed to load dashboard data. Please refresh the page.")
  }
}

async function loadSectionData(section) {
  if (section === "overview") return

  try {
    let endpoint = ""
    switch (section) {
      case "income":
        endpoint = "/analytics/income"
        break
      case "expenses":
        endpoint = "/analytics/expenses"
        break
      case "emis":
        endpoint = "/emis"
        break
      case "suggestions":
        endpoint = "/ai/suggestions"
        break
      default:
        return
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      credentials: "include",
    })

    if (response.ok) {
      const data = await response.json()
      dashboardData[section] = data
      updateSectionContent(section, data)
    }
  } catch (error) {
    console.error(`Error loading ${section} data:`, error)
  }
}

// Update dashboard sections
function updateOverviewSection() {
  const data = dashboardData.overview
  if (!data) return

  // Update metric cards
  document.getElementById("totalIncome").textContent = formatCurrency(data.total_income)
  document.getElementById("totalExpenses").textContent = formatCurrency(data.total_expenses)
  document.getElementById("netSavings").textContent = formatCurrency(data.savings)
  document.getElementById("totalEMI").textContent = formatCurrency(data.total_emi)

  // Update change indicators
  document.getElementById("incomeChange").textContent = "+12.5%"
  document.getElementById("expenseChange").textContent = "+8.3%"
  document.getElementById("savingsChange").textContent = data.savings > 0 ? "+15.2%" : "0%"
  document.getElementById("emiCount").textContent = `${data.emi_count} loans`

  // Update savings change color
  const savingsChange = document.getElementById("savingsChange")
  savingsChange.className = `metric-change ${data.savings > 0 ? "positive" : "negative"}`

  // Create charts
  createMonthlyTrendChart(data.monthly_data)
  createCategoryBreakdownChart(data.categories)
}

function updateSectionContent(section, data) {
  switch (section) {
    case "income":
      updateIncomeSection(data)
      break
    case "expenses":
      updateExpenseSection(data)
      break
    case "emis":
      updateEMISection(data)
      break
    case "suggestions":
      updateSuggestionsSection(data)
      break
  }
}

function updateIncomeSection(data) {
  document.getElementById("incomeTotal").textContent = formatCurrency(data.total_income)
  document.getElementById("incomeAverage").textContent = formatCurrency(data.avg_monthly)

  const growthRate = (((data.avg_monthly - 50000) / 50000) * 100).toFixed(1)
  document.getElementById("incomeGrowth").textContent = `+${growthRate}%`

  createIncomeLineChart(data.monthly_trend)
  createIncomeSourcesChart(data.income_sources)
}

function updateExpenseSection(data) {
  if (data.highest_expense) {
    document.getElementById("highestCategory").textContent = data.most_expensive_category?.[0] || "-"
    document.getElementById("largestExpense").textContent = formatCurrency(data.highest_expense[1])
  }

  const dailyAvg = data.monthly_trend.reduce((sum, [_, amount]) => sum + amount, 0) / 30
  document.getElementById("dailyAverage").textContent = formatCurrency(dailyAvg)

  createExpenseLineChart(data.monthly_trend)
  createExpenseCategoriesChart(data.categories)
}

function updateEMISection(data) {
  const emis = data.emis || []
  const totalMonthly = emis.reduce((sum, emi) => sum + emi.monthly_amount, 0)

  document.getElementById("totalMonthlyEMI").textContent = formatCurrency(totalMonthly)
  document.getElementById("activeLoans").textContent = emis.length

  // Calculate EMI burden (assuming 60k monthly income)
  const emiBurden = ((totalMonthly / 60000) * 100).toFixed(1)
  document.getElementById("emiBurden").textContent = `${emiBurden}%`

  populateEMITable(emis)
}

function updateSuggestionsSection(data) {
  const suggestions = data.suggestions || []
  populateSuggestions(suggestions)
}

// Chart creation functions using Canvas
function createMonthlyTrendChart(monthlyData) {
  const container = document.getElementById("monthlyTrendChart")
  container.innerHTML = ""

  const canvas = document.createElement("canvas")
  canvas.width = container.offsetWidth
  canvas.height = 300
  container.appendChild(canvas)

  const ctx = canvas.getContext("2d")

  // Sample data processing
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
  const incomeData = [60000, 62000, 58000, 65000, 63000, 67000]
  const expenseData = [45000, 48000, 42000, 50000, 47000, 52000]

  drawLineChart(ctx, canvas.width, canvas.height, {
    labels: months,
    datasets: [
      { label: "Income", data: incomeData, color: "#34b67a" },
      { label: "Expenses", data: expenseData, color: "#ea580c" },
    ],
  })
}

function createCategoryBreakdownChart(categories) {
  const container = document.getElementById("categoryBreakdownChart")
  container.innerHTML = ""

  const canvas = document.createElement("canvas")
  canvas.width = container.offsetWidth
  canvas.height = 300
  container.appendChild(canvas)

  const ctx = canvas.getContext("2d")

  // Sample category data
  const categoryData = [
    { label: "Food", value: 15000, color: "#4a90e2" },
    { label: "Transport", value: 8000, color: "#34b67a" },
    { label: "Bills", value: 12000, color: "#f5a623" },
    { label: "Entertainment", value: 5000, color: "#ea580c" },
    { label: "Shopping", value: 7000, color: "#9013fe" },
  ]

  drawPieChart(ctx, canvas.width, canvas.height, categoryData)
}

function createIncomeLineChart(monthlyTrend) {
  const container = document.getElementById("incomeLineChart")
  container.innerHTML = ""

  const canvas = document.createElement("canvas")
  canvas.width = container.offsetWidth
  canvas.height = 300
  container.appendChild(canvas)

  const ctx = canvas.getContext("2d")

  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
  const data = [60000, 62000, 58000, 65000, 63000, 67000]

  drawLineChart(ctx, canvas.width, canvas.height, {
    labels: months,
    datasets: [{ label: "Income", data: data, color: "#34b67a" }],
  })
}

function createIncomeSourcesChart(incomeSources) {
  const container = document.getElementById("incomeSourcesChart")
  container.innerHTML = ""

  const canvas = document.createElement("canvas")
  canvas.width = container.offsetWidth
  canvas.height = 300
  container.appendChild(canvas)

  const ctx = canvas.getContext("2d")

  const sourceData = [
    { label: "Salary", value: 60000, color: "#4a90e2" },
    { label: "Freelance", value: 15000, color: "#34b67a" },
    { label: "Investments", value: 5000, color: "#f5a623" },
  ]

  drawPieChart(ctx, canvas.width, canvas.height, sourceData)
}

function createExpenseLineChart(monthlyTrend) {
  const container = document.getElementById("expenseLineChart")
  container.innerHTML = ""

  const canvas = document.createElement("canvas")
  canvas.width = container.offsetWidth
  canvas.height = 300
  container.appendChild(canvas)

  const ctx = canvas.getContext("2d")

  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
  const data = [45000, 48000, 42000, 50000, 47000, 52000]

  drawLineChart(ctx, canvas.width, canvas.height, {
    labels: months,
    datasets: [{ label: "Expenses", data: data, color: "#ea580c" }],
  })
}

function createExpenseCategoriesChart(categories) {
  const container = document.getElementById("expenseCategoriesChart")
  container.innerHTML = ""

  const canvas = document.createElement("canvas")
  canvas.width = container.offsetWidth
  canvas.height = 300
  container.appendChild(canvas)

  const ctx = canvas.getContext("2d")

  const categoryData = [
    { label: "Food", value: 15000, color: "#4a90e2" },
    { label: "Transport", value: 8000, color: "#34b67a" },
    { label: "Bills", value: 12000, color: "#f5a623" },
    { label: "Entertainment", value: 5000, color: "#ea580c" },
    { label: "Shopping", value: 7000, color: "#9013fe" },
  ]

  drawPieChart(ctx, canvas.width, canvas.height, categoryData)
}

function createCategoryPieChart() {
  const container = document.getElementById("categoryPieChart")
  container.innerHTML = ""

  const canvas = document.createElement("canvas")
  canvas.width = container.offsetWidth
  canvas.height = 300
  container.appendChild(canvas)

  const ctx = canvas.getContext("2d")

  const categoryData = [
    { label: "Grocery", value: 12000, color: "#4a90e2" },
    { label: "Food", value: 8000, color: "#34b67a" },
    { label: "Transport", value: 6000, color: "#f5a623" },
    { label: "Entertainment", value: 4000, color: "#ea580c" },
    { label: "Bills", value: 10000, color: "#9013fe" },
    { label: "Shopping", value: 5000, color: "#d0021b" },
  ]

  drawPieChart(ctx, canvas.width, canvas.height, categoryData)
  populateCategoryItems(categoryData)
}

// Chart drawing functions
function drawLineChart(ctx, width, height, data) {
  const padding = 60
  const chartWidth = width - 2 * padding
  const chartHeight = height - 2 * padding

  // Clear canvas
  ctx.clearRect(0, 0, width, height)

  // Find max value for scaling
  const maxValue = Math.max(...data.datasets.flatMap((d) => d.data))
  const minValue = Math.min(...data.datasets.flatMap((d) => d.data))
  const valueRange = maxValue - minValue

  // Draw grid lines
  ctx.strokeStyle = "#e0e0e0"
  ctx.lineWidth = 1

  // Horizontal grid lines
  for (let i = 0; i <= 5; i++) {
    const y = padding + (chartHeight / 5) * i
    ctx.beginPath()
    ctx.moveTo(padding, y)
    ctx.lineTo(width - padding, y)
    ctx.stroke()

    // Y-axis labels
    const value = maxValue - (valueRange / 5) * i
    ctx.fillStyle = "#666"
    ctx.font = "12px Inter"
    ctx.textAlign = "right"
    ctx.fillText(formatCurrency(value, true), padding - 10, y + 4)
  }

  // Vertical grid lines
  for (let i = 0; i < data.labels.length; i++) {
    const x = padding + (chartWidth / (data.labels.length - 1)) * i
    ctx.beginPath()
    ctx.moveTo(x, padding)
    ctx.lineTo(x, height - padding)
    ctx.stroke()

    // X-axis labels
    ctx.fillStyle = "#666"
    ctx.font = "12px Inter"
    ctx.textAlign = "center"
    ctx.fillText(data.labels[i], x, height - padding + 20)
  }

  // Draw datasets
  data.datasets.forEach((dataset) => {
    ctx.strokeStyle = dataset.color
    ctx.lineWidth = 3
    ctx.beginPath()

    dataset.data.forEach((value, index) => {
      const x = padding + (chartWidth / (data.labels.length - 1)) * index
      const y = padding + chartHeight - ((value - minValue) / valueRange) * chartHeight

      if (index === 0) {
        ctx.moveTo(x, y)
      } else {
        ctx.lineTo(x, y)
      }

      // Draw data points
      ctx.fillStyle = dataset.color
      ctx.beginPath()
      ctx.arc(x, y, 4, 0, 2 * Math.PI)
      ctx.fill()
    })

    ctx.stroke()
  })

  // Draw legend
  let legendY = 20
  data.datasets.forEach((dataset) => {
    ctx.fillStyle = dataset.color
    ctx.fillRect(width - 150, legendY, 12, 12)
    ctx.fillStyle = "#333"
    ctx.font = "12px Inter"
    ctx.textAlign = "left"
    ctx.fillText(dataset.label, width - 130, legendY + 9)
    legendY += 20
  })
}

function drawPieChart(ctx, width, height, data) {
  const centerX = width / 2
  const centerY = height / 2
  const radius = Math.min(width, height) / 2 - 40

  // Clear canvas
  ctx.clearRect(0, 0, width, height)

  const total = data.reduce((sum, item) => sum + item.value, 0)
  let currentAngle = -Math.PI / 2

  // Draw pie slices
  data.forEach((item) => {
    const sliceAngle = (item.value / total) * 2 * Math.PI

    ctx.beginPath()
    ctx.moveTo(centerX, centerY)
    ctx.arc(centerX, centerY, radius, currentAngle, currentAngle + sliceAngle)
    ctx.closePath()
    ctx.fillStyle = item.color
    ctx.fill()

    // Draw labels
    const labelAngle = currentAngle + sliceAngle / 2
    const labelX = centerX + Math.cos(labelAngle) * (radius + 20)
    const labelY = centerY + Math.sin(labelAngle) * (radius + 20)

    ctx.fillStyle = "#333"
    ctx.font = "12px Inter"
    ctx.textAlign = "center"
    ctx.fillText(item.label, labelX, labelY)

    // Draw percentage
    const percentage = ((item.value / total) * 100).toFixed(1)
    ctx.fillText(`${percentage}%`, labelX, labelY + 15)

    currentAngle += sliceAngle
  })
}

// Populate data functions
function populateEMITable(emis) {
  const tbody = document.getElementById("emiTableBody")
  tbody.innerHTML = ""

  emis.forEach((emi) => {
    const row = document.createElement("tr")

    const progressPercentage = emi.completion_percentage || 0

    row.innerHTML = `
      <td>${emi.loan_name}</td>
      <td>${formatCurrency(emi.monthly_amount)}</td>
      <td>${emi.remaining_months} months</td>
      <td>
        <div class="progress-bar">
          <div class="progress-fill" style="width: ${progressPercentage}%"></div>
        </div>
        <span class="progress-text">${progressPercentage.toFixed(1)}%</span>
      </td>
      <td>${formatCurrency(emi.remaining_amount || 0)}</td>
    `

    tbody.appendChild(row)
  })
}

function populateSuggestions(suggestions) {
  const grid = document.getElementById("suggestionsGrid")
  grid.innerHTML = ""

  suggestions.forEach((suggestion) => {
    const card = document.createElement("div")
    card.className = `suggestion-card ${suggestion.impact.toLowerCase()}-impact`

    card.innerHTML = `
      <div class="suggestion-header">
        <h4 class="suggestion-title">${suggestion.title}</h4>
        <span class="suggestion-impact ${suggestion.impact.toLowerCase()}">${suggestion.impact}</span>
      </div>
      <p class="suggestion-description">${suggestion.description}</p>
    `

    grid.appendChild(card)
  })
}

function populateCategoryItems(categoryData) {
  const container = document.getElementById("categoryItems")
  container.innerHTML = ""

  categoryData.forEach((category) => {
    const item = document.createElement("div")
    item.className = "category-item"

    item.innerHTML = `
      <span class="category-name">${category.label}</span>
      <span class="category-amount">${formatCurrency(category.value)}</span>
    `

    container.appendChild(item)
  })
}

// Savings section functions
function updateSavingsSection() {
  // Update savings rate meter
  const savingsRate = 22 // Sample rate
  document.getElementById("savingsRateValue").textContent = `${savingsRate}%`

  const status = savingsRate > 20 ? "On Track" : savingsRate > 10 ? "Getting Better" : "Needs Improvement"
  document.getElementById("savingsRateStatus").textContent = status

  // Update comparison bars
  const income = 60000
  const expenses = 47000
  const maxAmount = Math.max(income, expenses)

  const incomeBar = document.getElementById("incomeBar")
  const expenseBar = document.getElementById("expenseBar")

  incomeBar.style.width = `${(income / maxAmount) * 100}%`
  expenseBar.style.width = `${(expenses / maxAmount) * 100}%`

  document.getElementById("incomeBarValue").textContent = formatCurrency(income)
  document.getElementById("expenseBarValue").textContent = formatCurrency(expenses)
}

// Chatbot functions
function toggleChatbot() {
  chatbotPanel.classList.toggle("open")
}

function closeChatbot() {
  chatbotPanel.classList.remove("open")
}

async function sendChatMessage() {
  const message = chatbotInput.value.trim()
  if (!message) return

  // Add user message
  addChatMessage(message, "user")
  chatbotInput.value = ""

  try {
    const response = await fetch(`${API_BASE_URL}/chatbot`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ message }),
    })

    const data = await response.json()

    // Add bot response
    setTimeout(() => {
      addChatMessage(data.response || "I'm sorry, I couldn't process that request.", "bot")
    }, 500)
  } catch (error) {
    console.error("Chatbot error:", error)
    addChatMessage("I'm experiencing technical difficulties. Please try again later.", "bot")
  }
}

function addChatMessage(content, sender) {
  const messageDiv = document.createElement("div")
  messageDiv.className = `message ${sender}-message`

  const contentDiv = document.createElement("div")
  contentDiv.className = "message-content"
  contentDiv.textContent = content

  messageDiv.appendChild(contentDiv)
  chatbotMessages.appendChild(messageDiv)

  // Scroll to bottom
  chatbotMessages.scrollTop = chatbotMessages.scrollHeight
}

// Utility functions
function formatCurrency(amount, short = false) {
  if (amount === 0) return "₹0"

  if (short && amount >= 100000) {
    return `₹${(amount / 100000).toFixed(1)}L`
  } else if (short && amount >= 1000) {
    return `₹${(amount / 1000).toFixed(1)}K`
  }

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount)
}

function handleFilterChange(event) {
  const filterId = event.target.id
  const value = event.target.value

  console.log(`Filter changed: ${filterId} = ${value}`)
  // Implement filter logic based on the filter type
}

function refreshData() {
  loadDashboardData()
  loadSectionData(currentSection)
}

function goToUpload() {
  window.location.href = "upload.html"
}

function logout() {
  localStorage.removeItem("user_id")
  localStorage.removeItem("user_email")

  fetch(`${API_BASE_URL}/auth/logout`, {
    method: "POST",
    credentials: "include",
  }).finally(() => {
    window.location.href = "index.html"
  })
}

function showProgress(message) {
  // Implementation for showing progress messages
  console.log("Progress:", message)
}

function hideProgress() {
  // Implementation for hiding progress messages
}

function showError(message) {
  // Implementation for showing error messages
  console.error("Error:", message)
}

// Setup chart containers and initialize sections
function setupChartContainers() {
  // Initialize sections that need immediate setup
  setTimeout(() => {
    updateSavingsSection()
    createCategoryPieChart()
  }, 100)
}

// Handle window resize for responsive charts
window.addEventListener("resize", () => {
  // Redraw charts on window resize
  setTimeout(() => {
    if (dashboardData.overview) {
      createMonthlyTrendChart(dashboardData.overview.monthly_data)
      createCategoryBreakdownChart(dashboardData.overview.categories)
    }
  }, 100)
})
