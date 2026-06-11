# Lab Report Intelligence Agent

A production-ready backend system that analyzes lab report PDFs, extracts diagnostic values, compares them against medical benchmarks, and provides AI-powered explanations for abnormal results using RAG (Retrieval-Augmented Generation).

## 🎯 Features

- **PDF Parsing**: Extracts structured lab test data from PDF reports
- **Benchmark Comparison**: Pure Python logic to compare values against reference ranges
- **RAG-based Explanations**: Uses FAISS + Google Gemini to explain abnormal results
- **Medical Knowledge Base**: Curated medical information for accurate explanations
- **REST API**: FastAPI-based API for easy integration

## 🧰 Tech Stack

- **Python 3.11**
- **LangChain** - RAG framework
- **Google Gemini** - LLM for explanations
- **FAISS** - Local vector database
- **PDFPlumber** - PDF parsing
- **SentenceTransformers** - Text embeddings (all-MiniLM-L6-v2)
- **FastAPI** - REST API framework
- **Uvicorn** - ASGI server

## 📂 Project Structure

```
lab_report_agent/
├── app.py                          # FastAPI application
├── parser.py                       # PDF parsing logic
├── comparator.py                   # Benchmark comparison logic
├── rag_pipeline.py                 # RAG pipeline for explanations
├── ingest_medical_knowledge.py    # Vector store ingestion script
├── utils.py                        # Helper functions
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variables template
├── medical_knowledge/              # Medical knowledge base
│   ├── hemoglobin.txt
│   ├── cholesterol.txt
│   ├── glucose.txt
│   ├── creatinine.txt
│   ├── white_blood_cell_count.txt
│   ├── platelet_count.txt
│   └── tsh.txt
└── vector_store/                   # FAISS vector store (created after ingestion)
```

## 🚀 Setup Instructions

### 1. Prerequisites

- Python 3.11 or higher
- Google Gemini API key ([Get it here](https://makersuite.google.com/app/apikey))

### 2. Install Dependencies

```powershell
# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

### 3. Set API Key

Create a `.env` file in the project root:

```powershell
# Copy the example file
Copy-Item .env.example .env

# Edit .env and add your Gemini API key
# GEMINI_API_KEY=your_actual_api_key_here
```

Or set it directly:

```powershell
$env:GEMINI_API_KEY = "your_actual_api_key_here"
```

### 4. Ingest Medical Knowledge

This step creates the FAISS vector store from medical knowledge documents:

```powershell
python ingest_medical_knowledge.py
```

You should see output like:
```
INFO - Starting medical knowledge ingestion...
INFO - Loading embedding model...
INFO - Found 7 text files
INFO - Loading hemoglobin.txt
INFO - Loading cholesterol.txt
...
INFO - Creating vector store...
INFO - Saving vector store to vector_store
INFO - ✅ Medical knowledge ingestion completed successfully!
```

### 5. Start the API Server

```powershell
python app.py
```

Or use uvicorn directly:

```powershell
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at: `http://localhost:8000`

API Documentation (Swagger UI): `http://localhost:8000/docs`

## 📝 API Usage

### Health Check

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get
```

### Analyze Lab Report

```powershell
$body = @{
    pdf_path = "path/to/your/lab_report.pdf"
    gender = "male"  # optional: "male", "female", or "default"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/analyze" -Method Post `
    -ContentType "application/json" -Body $body
```

### Chat About Lab Results

Ask questions and have conversations about your lab results with the LLM:

```powershell
$body = @{
    question = "Why might my hemoglobin be low?"
    lab_results = @{
        Hemoglobin = @{
            value = 10.2
            unit = "g/dL"
            status = "LOW"
        }
    }
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Uri "http://localhost:8000/chat" -Method Post `
    -ContentType "application/json" -Body $body
```

### Chat Endpoint Examples

**Basic question about a test:**

```powershell
$body = @{
    question = "What does it mean if glucose is high?"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/chat" -Method Post `
    -ContentType "application/json" -Body $body
```

**Question with lab context:**

```powershell
$body = @{
    question = "My glucose is 145. Should I be concerned?"
    lab_results = @{
        Glucose = @{
            value = 145
            unit = "mg/dL"
            status = "HIGH"
        }
    }
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Uri "http://localhost:8000/chat" -Method Post `
    -ContentType "application/json" -Body $body
```

**Or using raw JSON:**

```powershell
$json = @'
{
  "question": "My glucose is 145. Should I be concerned?",
  "lab_results": {
    "Glucose": {
      "value": 145,
      "unit": "mg/dL",
      "status": "HIGH"
    }
  }
}
'@

Invoke-RestMethod -Uri "http://localhost:8000/chat" -Method Post `
    -ContentType "application/json" -Body $json
```

### Using curl (if installed)

```bash
curl -X POST "http://localhost:8000/analyze" \
  -H "Content-Type: application/json" \
  -d "{\"pdf_path\": \"path/to/lab_report.pdf\", \"gender\": \"male\"}"
```

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d "{\"question\": \"Why might my hemoglobin be low?\"}"
```

### Chat Response Format

```json
{
  "question": "Why might my hemoglobin be low?",
  "answer": "Low hemoglobin (also called anemia) means there aren't enough red blood cells or hemoglobin to carry oxygen throughout your body. This can cause fatigue, weakness, or shortness of breath. Common causes include iron deficiency, vitamin B12 deficiency, or chronic conditions. It's important to discuss this with your healthcare provider to determine the underlying cause and appropriate treatment."
}
```

### Important: JSON Format Notes

When using the chat endpoint with `lab_results`:
- Always use quotes around property names in JSON: `"value"` not `value =`
- Use colons `:` not equals `=` in JSON objects
- Use `ConvertTo-Json -Depth 10` in PowerShell to properly serialize nested objects
- Or provide raw JSON strings directly

### Analyze Response Format

```json
{
  "overall_summary": "Out of 5 tests, 2 results are outside normal ranges...",
  "total_tests": 5,
  "abnormal_tests": 2,
  "tests": [
    {
      "test_name": "Hemoglobin",
      "value": 10.2,
      "unit": "g/dL",
      "status": "LOW",
      "reference_range": "13.0-17.0",
      "explanation": {
        "summary": "Hemoglobin measures oxygen-carrying protein in blood...",
        "possible_meaning": "Low hemoglobin indicates anemia...",
        "when_to_consult_doctor": "Consult your doctor to determine the cause..."
      }
    },
    {
      "test_name": "Glucose",
      "value": 95,
      "unit": "mg/dL",
      "status": "NORMAL",
      "reference_range": "70-100",
      "explanation": null
    }
  ]
}
```

## 🧪 Testing with Sample Data

### Create a Test PDF

Since the system needs a real PDF to parse, you can create a simple test lab report:

1. Create a text file with lab results:

```
Laboratory Report

Patient Name: John Doe
Date: 2024-01-15

Test Results:

Test Name          Value    Unit     Reference Range
Hemoglobin         10.2     g/dL     13.0-17.0
Glucose            145      mg/dL    70-100
Cholesterol        185      mg/dL    0-200
Creatinine         1.1      mg/dL    0.7-1.3
```

2. Convert it to PDF using any tool (Microsoft Word, Google Docs, print to PDF, etc.)

3. Save as `sample_lab_report.pdf`

4. Test the API:

```powershell
$body = @{
    pdf_path = "D:\PROJECTS\med rag\sample_lab_report.pdf"
    gender = "male"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/analyze" -Method Post `
    -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 10
```

## 📋 Supported Lab Tests

The system has built-in support for:

- **Hemoglobin** (Hgb, Hb)
- **Cholesterol** (Total Cholesterol)
- **Glucose** (Blood Sugar)
- **Creatinine**
- **White Blood Cell Count** (WBC)
- **Platelet Count**
- **TSH** (Thyroid Stimulating Hormone)
- **ALT** (Alanine Aminotransferase)
- **AST** (Aspartate Aminotransferase)

### Adding More Tests

1. Add a knowledge document to `medical_knowledge/`:
   ```
   medical_knowledge/new_test.txt
   ```

2. Add default reference ranges to `comparator.py`:
   ```python
   DEFAULT_RANGES = {
       "New Test": {
           "default": {"min": 10, "max": 50, "unit": "mg/dL"}
       }
   }
   ```

3. Re-run ingestion:
   ```powershell
   python ingest_medical_knowledge.py
   ```

## 🔧 Configuration

### Adjusting RAG Parameters

In `rag_pipeline.py`, you can modify:

```python
# Number of similar documents to retrieve
docs = self.vector_store.similarity_search(query, k=3)  # Change k

# LLM temperature (0.0 = deterministic, 1.0 = creative)
self.llm = ChatGoogleGenerativeAI(
    model="gemini-pro",
    temperature=0.3  # Adjust temperature
)
```

### Adjusting Embedding Chunk Size

In `ingest_medical_knowledge.py`:

```python
self.text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,      # Adjust chunk size
    chunk_overlap=50,    # Adjust overlap
)
```

## 🛡️ Important Notes

### Medical Disclaimer

**This system is for informational purposes only and does NOT:**
- Provide medical diagnoses
- Prescribe treatments
- Replace professional medical advice

**Always consult qualified healthcare providers for medical decisions.**

### Security Considerations

For production deployment:
- Add authentication (JWT, OAuth)
- Implement rate limiting
- Use HTTPS
- Validate and sanitize inputs
- Store API keys securely (use secrets management)
- Add logging and monitoring

### Limitations

- PDF parsing works best with well-formatted reports
- Accuracy depends on PDF structure and quality
- LLM responses may vary (temperature setting affects consistency)
- Limited to tests in the knowledge base

## 🐛 Troubleshooting

### Vector Store Not Found

```
FileNotFoundError: Vector store not found
```

**Solution**: Run the ingestion script:
```powershell
python ingest_medical_knowledge.py
```

### PDF Parsing Issues

```
No lab test results found in PDF
```

**Solutions**:
- Ensure the PDF contains actual text (not scanned images)
- Check that the PDF format matches expected patterns
- Add custom parsing patterns in `parser.py`

### API Key Error

```
GEMINI_API_KEY not found
```

**Solution**: Set the API key in `.env` file or environment variable

### Import Errors

```
ModuleNotFoundError: No module named 'langchain'
```

**Solution**: Install dependencies:
```powershell
pip install -r requirements.txt
```

## 📊 System Architecture

```
┌─────────────┐
│   PDF File  │
└──────┬──────┘
       │
       ▼
┌─────────────────────┐
│   PDF Parser        │  ← PDFPlumber extracts tables & text
│   (parser.py)       │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│   Benchmark         │  ← Pure Python comparison logic
│   Comparator        │     (NO LLM)
│   (comparator.py)   │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│   RAG Pipeline      │  ← Retrieves context from FAISS
│   (rag_pipeline.py) │     Generates explanations with Gemini
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│   JSON Response     │
└─────────────────────┘
```

## 🤝 Contributing

To extend this system:

1. **Add more lab tests**: Update knowledge base and comparator
2. **Improve PDF parsing**: Enhance pattern matching in `parser.py`
3. **Add more LLM providers**: Implement alternative LLM backends
4. **Add caching**: Cache LLM responses for repeated queries

## 📄 License

This project is for educational and research purposes.

## 🙋 Support

For issues or questions:
1. Check the troubleshooting section
2. Review logs for error messages
3. Verify all setup steps were completed

---

**Built with ❤️ for better health insights**
