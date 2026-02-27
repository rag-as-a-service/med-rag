# Lab Report Intelligence Agent - Quick Start Guide

## 🚀 Quick Setup (5 minutes)

### Step 1: Install Dependencies
```powershell
# Create virtual environment
python -m venv venv

# Activate it
.\venv\Scripts\Activate.ps1

# Install packages
pip install -r requirements.txt
```

### Step 2: Set Your API Key
```powershell
# Create .env file
Copy-Item .env.example .env

# Edit .env and add your Gemini API key
# Get your key from: https://makersuite.google.com/app/apikey
```

### Step 3: Ingest Medical Knowledge
```powershell
python ingest_medical_knowledge.py
```

Expected output:
```
INFO - Starting medical knowledge ingestion...
INFO - Found 7 text files
INFO - ✅ Medical knowledge ingestion completed successfully!
```

### Step 4: Start the Server
```powershell
python app.py
```

Server will start at: `http://localhost:8000`

### Step 5: Test the API

First, create a test PDF:
1. Open `sample_lab_report.txt`
2. Convert to PDF (print to PDF or use any tool)
3. Save as `sample_lab_report.pdf` in project root

Then test:
```powershell
$body = @{
    pdf_path = "D:\PROJECTS\med rag\sample_lab_report.pdf"
    gender = "male"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/analyze" -Method Post `
    -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 10
```

## 🎯 What You Should See

The API will return:
- Overall summary of the lab report
- List of all tests with their values and status (LOW/NORMAL/HIGH)
- Detailed AI-generated explanations for abnormal values
- When to consult a doctor

## 📝 Next Steps

- Visit `http://localhost:8000/docs` for interactive API documentation
- Check [README.md](README.md) for detailed information
- Run `python test_system.py` to verify all components

## 🐛 Common Issues

**"Vector store not found"**
→ Run `python ingest_medical_knowledge.py`

**"GEMINI_API_KEY not found"**
→ Set it in `.env` file

**"PDF file not found"**
→ Use absolute path: `D:\PROJECTS\med rag\sample_lab_report.pdf`

**"No lab test results found"**
→ Ensure PDF contains actual text (not scanned image)

## 💡 Tips

- Use absolute paths for PDF files
- The system works best with structured lab reports
- Only abnormal values get AI explanations
- Check logs for detailed error messages
