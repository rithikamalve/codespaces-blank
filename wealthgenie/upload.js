// WealthGenie File Upload - Vanilla JavaScript
const API_BASE_URL = "http://localhost:5000/api"

// DOM elements
const dropZone = document.getElementById("dropZone")
const fileInput = document.getElementById("fileInput")
const filePreview = document.getElementById("filePreview")
const errorMessage = document.getElementById("error-message")
const successMessage = document.getElementById("success-message")
const progressMessage = document.getElementById("progress-message")

// File handling variables
let selectedFile = null

// Initialize event listeners
document.addEventListener("DOMContentLoaded", () => {
  // Check authentication
  checkAuth()

  // File input change
  fileInput.addEventListener("change", handleFileSelect)

  // Drag and drop events
  dropZone.addEventListener("dragover", handleDragOver)
  dropZone.addEventListener("dragleave", handleDragLeave)
  dropZone.addEventListener("drop", handleDrop)
  dropZone.addEventListener("click", () => fileInput.click())
})

// Check if user is authenticated
function checkAuth() {
  const userId = localStorage.getItem("user_id")
  if (!userId) {
    window.location.href = "index.html"
    return
  }
}

// Navigate to dashboard
function goToDashboard() {
  window.location.href = "dashboard.html"
}

// Show error message
function showError(message) {
  errorMessage.textContent = message
  errorMessage.style.display = "block"
  successMessage.style.display = "none"
  progressMessage.style.display = "none"
}

// Show success message
function showSuccess(message) {
  successMessage.textContent = message
  successMessage.style.display = "block"
  errorMessage.style.display = "none"
  progressMessage.style.display = "none"
}

// Show progress message
function showProgress(message) {
  progressMessage.textContent = message
  progressMessage.style.display = "block"
  errorMessage.style.display = "none"
  successMessage.style.display = "none"
}

// Hide all messages
function hideMessages() {
  errorMessage.style.display = "none"
  successMessage.style.display = "none"
  progressMessage.style.display = "none"
}

// Handle drag over
function handleDragOver(event) {
  event.preventDefault()
  dropZone.classList.add("drag-over")
}

// Handle drag leave
function handleDragLeave(event) {
  event.preventDefault()
  dropZone.classList.remove("drag-over")
}

// Handle file drop
function handleDrop(event) {
  event.preventDefault()
  dropZone.classList.remove("drag-over")

  const files = event.dataTransfer.files
  if (files.length > 0) {
    handleFile(files[0])
  }
}

// Handle file selection
function handleFileSelect(event) {
  const files = event.target.files
  if (files.length > 0) {
    handleFile(files[0])
  }
}

// Handle file processing
function handleFile(file) {
  hideMessages()

  // Validate file type
  const allowedTypes = [
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", // .xlsx
    "application/vnd.ms-excel", // .xls
    "text/csv", // .csv
  ]

  if (!allowedTypes.includes(file.type) && !file.name.match(/\.(xlsx|xls|csv)$/i)) {
    showError("Please select a valid Excel (.xlsx, .xls) or CSV file.")
    return
  }

  // Validate file size (max 10MB)
  if (file.size > 10 * 1024 * 1024) {
    showError("File size must be less than 10MB.")
    return
  }

  selectedFile = file
  showProgress("Processing file...")

  // Read and preview file
  const reader = new FileReader()
  reader.onload = (e) => {
    try {
      if (file.name.endsWith(".csv")) {
        previewCSV(e.target.result, file)
      } else {
        // For Excel files, we'll show a simplified preview
        previewExcel(file)
      }
    } catch (error) {
      showError("Error reading file. Please check the file format.")
      console.error("File reading error:", error)
    }
  }

  if (file.name.endsWith(".csv")) {
    reader.readAsText(file)
  } else {
    reader.readAsArrayBuffer(file)
  }
}

// Preview CSV file
function previewCSV(csvText, file) {
  const lines = csvText.split("\n").filter((line) => line.trim())
  if (lines.length < 2) {
    showError("File appears to be empty or invalid.")
    return
  }

  const headers = lines[0].split(",").map((h) => h.trim().replace(/"/g, ""))
  const requiredColumns = ["Date", "Description", "Category", "Amount", "Type"]

  // Check for required columns
  const missingColumns = requiredColumns.filter(
    (col) => !headers.some((header) => header.toLowerCase().includes(col.toLowerCase())),
  )

  if (missingColumns.length > 0) {
    showError(`Missing required columns: ${missingColumns.join(", ")}`)
    return
  }

  // Show preview
  showFilePreview(file, headers, lines.slice(1, 6)) // Show first 5 data rows
  hideMessages()
}

// Preview Excel file (simplified)
function previewExcel(file) {
  // For Excel files, we'll show a generic preview since we can't easily parse them in the browser
  const headers = ["Date", "Description", "Category", "Amount", "Type"]
  const sampleData = [["Loading...", "Please upload to see actual data", "...", "...", "..."]]

  showFilePreview(file, headers, sampleData)
  hideMessages()
}

// Show file preview
function showFilePreview(file, headers, dataRows) {
  // Update file info
  document.getElementById("fileName").textContent = file.name
  document.getElementById("fileSize").textContent = formatFileSize(file.size)

  // Create table headers
  const tableHead = document.getElementById("previewTableHead")
  tableHead.innerHTML = ""
  const headerRow = document.createElement("tr")
  headers.forEach((header) => {
    const th = document.createElement("th")
    th.textContent = header
    headerRow.appendChild(th)
  })
  tableHead.appendChild(headerRow)

  // Create table body
  const tableBody = document.getElementById("previewTableBody")
  tableBody.innerHTML = ""
  dataRows.slice(0, 5).forEach((row) => {
    const tr = document.createElement("tr")
    const cells = typeof row === "string" ? row.split(",") : row
    cells.forEach((cell, index) => {
      if (index < headers.length) {
        const td = document.createElement("td")
        td.textContent = typeof cell === "string" ? cell.trim().replace(/"/g, "") : cell
        tr.appendChild(td)
      }
    })
    tableBody.appendChild(tr)
  })

  // Show preview section
  filePreview.style.display = "block"
  filePreview.scrollIntoView({ behavior: "smooth" })
}

// Format file size
function formatFileSize(bytes) {
  if (bytes === 0) return "0 Bytes"
  const k = 1024
  const sizes = ["Bytes", "KB", "MB", "GB"]
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Number.parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i]
}

// Cancel upload
function cancelUpload() {
  selectedFile = null
  filePreview.style.display = "none"
  fileInput.value = ""
  hideMessages()
}

// Confirm and upload file
async function confirmUpload() {
  if (!selectedFile) {
    showError("No file selected.")
    return
  }

  showProgress("Uploading file...")

  const formData = new FormData()
  formData.append("file", selectedFile)

  try {
    const response = await fetch(`${API_BASE_URL}/upload`, {
      method: "POST",
      credentials: "include",
      body: formData,
    })

    const data = await response.json()

    if (response.ok) {
      showSuccess(`${data.message} Redirecting to dashboard...`)

      // Redirect to dashboard after delay
      setTimeout(() => {
        window.location.href = "dashboard.html"
      }, 2000)
    } else {
      showError(data.error || "Upload failed. Please try again.")
    }
  } catch (error) {
    console.error("Upload error:", error)
    showError("Network error. Please check your connection and try again.")
  }
}

// Handle Google Sheets import
function handleGoogleSheetsImport() {
  showProgress("Google Sheets integration coming soon! Please use Excel/CSV upload for now.")

  // In a real implementation, this would integrate with Google Sheets API
  // window.location.href = `${API_BASE_URL}/auth/google-sheets`;
}
