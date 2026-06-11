# Complete Codebase Summary: Lab Report Intelligence Agent

## 📋 Table of Contents
1. [Project Overview](#project-overview)
2. [Architecture Overview](#architecture-overview)
3. [Detailed Component Documentation](#detailed-component-documentation)
4. [File-by-File Breakdown](#file-by-file-breakdown)
5. [Data Flow](#data-flow)
6. [Key Algorithms](#key-algorithms)

---

## Project Overview

**Lab Report Intelligence Agent** is a production-ready Python backend system that:
- Parses lab report PDFs to extract test values
- Compares extracted values against medical reference ranges
- Uses RAG (Retrieval-Augmented Generation) with FAISS vector database and Google Gemini LLM to generate medical explanations
- Provides REST API for PDF analysis and interactive chat about lab results

**Key Capabilities:**
- Extracts 9+ common lab tests (Hemoglobin, Glucose, Cholesterol, Creatinine, WBC, Platelets, TSH, ALT, AST)
- Gender-aware reference range comparison
- Non-deterministic explanations via LLM (with medical knowledge context retrieval)
- Chat interface for questions about lab results
- Complete HTTP API with Swagger documentation

---

## Architecture Overview

```
PDF Input
    ↓
┌─────────────────────────┐
│  PDF Parser (parser.py) │
│  - Extract text/tables  │
│  - Regex pattern matching
│  - Normalize test names │
└────────────┬────────────┘
             ↓
    ┌────────────────────────────┐
    │ Test Results Dictionary    │
    │ {TestName: {...data...}}   │
    └────────────┬───────────────┘
                 ↓
    ┌────────────────────────────────┐
    │ Benchmark Comparator           │
    │ (comparator.py)                │
    │ - Compare against ranges       │
    │ - Determine status (LOW/NORMAL/HIGH)
    │ - Pure Python (NO LLM)         │
    └────────────┬───────────────────┘
                 ↓
    ┌────────────────────────────┐
    │ Comparison Results         │
    │ {TestName: status:...}     │
    └────────────┬───────────────┘
                 ↓
    ┌──────────────────────────────┐
    │ RAG Pipeline (rag_pipeline.py)
    │ - Filter abnormal results    │
    │ - Query FAISS vector store   │
    │ - Call Google Gemini API     │
    │ - Generate explanations      │
    └────────────┬─────────────────┘
                 ↓
    ┌──────────────────────────┐
    │ Final Response (app.py)   │
    │ - JSON with tests + explanations
    └──────────────────────────┘
```

---

## Detailed Component Documentation

### 1. **app.py** - FastAPI Application Server
**Purpose:** Main REST API server that orchestrates the entire pipeline

#### Request Models (Pydantic)
```python
AnalyzeRequest
├── pdf_path: str (required) - Path to lab report PDF
└── gender: Optional[str] - 'male', 'female', or 'default' (default: 'default')

ChatRequest
├── question: str (required) - User's question about lab results
└── lab_results: Optional[Dict] - Contextual lab test results
```

#### Response Models (Pydantic)
```python
TestExplanation
├── summary: str - What the test measures
├── possible_meaning: str - What HIGH/LOW means
└── when_to_consult_doctor: str - When to seek professional help

TestResult
├── test_name: str
├── value: float
├── unit: str
├── status: str ('LOW', 'NORMAL', 'HIGH')
├── reference_range: str (e.g., "13.0-17.0")
└── explanation: Optional[TestExplanation]

AnalyzeResponse
├── overall_summary: str
├── total_tests: int
├── abnormal_tests: int
└── tests: List[TestResult]

ChatResponse
├── question: str
└── answer: str
```

#### Endpoints

**GET `/`** - Root health check
- Returns: `{status, service name, version}`

**GET `/health`** - Health check
- Returns: `{status, rag_pipeline_ready status}`

**POST `/analyze`** - Analyze PDF lab report
```
Flow:
1. Validate PDF path and file type
2. Parse PDF using LabReportParser
3. Extract test results
4. Compare using BenchmarkComparator
5. Generate explanations using MedicalRAGPipeline (only for abnormal tests)
6. Build and return AnalyzeResponse

Returns: AnalyzeResponse with all test results and explanations
```

**POST `/chat`** - Interactive chat about medical results
```
Flow:
1. Validate RAG pipeline is initialized
2. Call MedicalRAGPipeline.chat() with question and lab context
3. RAG retrieves relevant context from FAISS vector store
4. LLM generates response based on retrieved context
5. Return ChatResponse

Returns: ChatResponse with answer
```

#### Key Functions

**`startup_event()`** - Initializes on server start
- Loads GEMINI_API_KEY from environment
- Initializes MedicalRAGPipeline
- Raises error if API key missing

**`generate_overall_summary(total_tests, abnormal_count)`** - Generates summary message
- Returns human-friendly summary of results
- Different messages based on abnormal count (0, 1, multiple)

#### Error Handling
- HTTP 404: PDF file not found
- HTTP 400: Invalid file type (not PDF) or no test results found
- HTTP 503: RAG pipeline not initialized
- HTTP 500: Generic processing errors

---

### 2. **parser.py** - PDF Parsing Module
**Purpose:** Extracts structured lab test data from PDF files

#### Class: `LabReportParser`

**Attributes:**
- `test_patterns`: List of regex patterns for common lab tests
  - Hemoglobin: `(hemoglobin|hgb|hb)`
  - Cholesterol: `(cholesterol|chol)`
  - Glucose: `(glucose|glu)`
  - Creatinine: `(creatinine|creat)`

#### Method: `parse_pdf(pdf_path)`
```
Input: Path to PDF file
Process:
  1. Open PDF with pdfplumber
  2. Extract text from all pages
  3. Extract tables from each page
  4. Parse tables using _parse_table()
  5. Parse free text using _parse_text()
  6. Combine all extracted tests
Output: Dict[test_name: {value, unit, range}]
```

#### Method: `_parse_table(table)`
**Purpose:** Extract test data from PDF tables
```
Process:
  1. Find header row (first row)
  2. Identify column indices by keywords:
     - Test column: 'test', 'name', 'parameter'
     - Value column: 'value', 'result'
     - Unit column: 'unit', 'units'
     - Range column: 'range', 'reference', 'ref', 'normal'
  3. Iterate through data rows
  4. Extract test name, value, unit, range
  5. Parse numeric values using _extract_numeric()
Output: Dict of extracted tests
```

#### Method: `_parse_text(text)`
**Purpose:** Extract test data from unstructured text
```
Process:
  1. Split text into lines
  2. For each line, try all regex patterns
  3. Extract matched groups:
     - Group 0: Test name
     - Group 1: Numeric value
     - Group 2: Unit
     - Group 3: Reference range
  4. Normalize test names
  5. Parse numeric values
Output: Dict of extracted tests
```

#### Helper Methods

**`_find_column_index(header, keywords)`**
- Searches header for column matching keyword list
- Returns column index or None

**`_clean_text(text)`**
- Strips whitespace
- Converts to string

**`_extract_numeric(text)`**
- Removes non-numeric characters (except decimal point)
- Returns float or None if parsing fails

**`_normalize_test_name(name)`**
- Converts to lowercase
- Maps abbreviations to full names:
  - 'hgb', 'hb' → 'Hemoglobin'
  - 'chol' → 'Cholesterol'
  - 'glu' → 'Glucose'
  - 'creat' → 'Creatinine'
- Returns title-cased name

---

### 3. **comparator.py** - Benchmark Comparison Module
**Purpose:** Pure Python logic to compare test values against reference ranges (NO LLM)

#### Class: `BenchmarkComparator`

**Class Attribute: `DEFAULT_RANGES`**
Pre-defined medical reference ranges for 9 tests:

```python
DEFAULT_RANGES = {
    "Hemoglobin": {
        "male": {"min": 13.0, "max": 17.0, "unit": "g/dL"},
        "female": {"min": 12.0, "max": 15.5, "unit": "g/dL"},
        "default": {"min": 12.0, "max": 17.0, "unit": "g/dL"}
    },
    "Cholesterol": {"default": {"min": 0, "max": 200, "unit": "mg/dL"}},
    "Glucose": {"default": {"min": 70, "max": 100, "unit": "mg/dL"}},
    "Creatinine": {
        "male": {"min": 0.7, "max": 1.3, "unit": "mg/dL"},
        "female": {"min": 0.6, "max": 1.1, "unit": "mg/dL"},
        "default": {"min": 0.6, "max": 1.3, "unit": "mg/dL"}
    },
    "White Blood Cell Count": {"default": {"min": 4.5, "max": 11.0, "unit": "10^3/uL"}},
    "Platelet Count": {"default": {"min": 150, "max": 400, "unit": "10^3/uL"}},
    "TSH": {"default": {"min": 0.4, "max": 4.0, "unit": "mIU/L"}},
    "ALT": {"default": {"min": 7, "max": 56, "unit": "U/L"}},
    "AST": {"default": {"min": 10, "max": 40, "unit": "U/L"}}
}
```

**Constructor: `__init__(gender: str = "default")`**
- Stores gender preference ('male', 'female', 'default')
- Used for gender-specific ranges

#### Method: `compare_all(test_results)`
**Purpose:** Compare all test results against benchmarks
```
Input: {TestName: {value, unit, range}, ...}
Process:
  1. Iterate through all test results
  2. For each test, call compare_single()
  3. Handle errors gracefully (return UNKNOWN status)
Output: {TestName: {value, unit, status, reference_range}, ...}
```

#### Method: `compare_single(test_name, value, range_str)`
**Purpose:** Compare a single test value
```
Process:
  1. Try to parse range_str using _parse_range()
  2. If parsing fails, get default range using _get_default_range()
  3. If no range found, return UNKNOWN status
  4. Call _determine_status() to compare value
Output: {status: "LOW"/"NORMAL"/"HIGH", reference_range: "min-max"}
```

#### Helper Methods

**`_parse_range(range_str)`**
- Tries multiple regex patterns to extract min/max values:
  - Pattern: `"13.0-17.0"` (hyphen)
  - Pattern: `"13.0 to 17.0"` (with 'to')
  - Pattern: `"13.0 – 17.0"` (en-dash)
- Returns: Tuple[float, float] or (None, None)

**`_get_default_range(test_name)`**
- Looks up test in DEFAULT_RANGES
- Returns gender-specific range if available, else default
- Returns: Tuple[float, float] or (None, None)

**`_determine_status(value, min_val, max_val)`**
- Logic:
  - value < min_val → "LOW"
  - value > max_val → "HIGH"
  - min_val ≤ value ≤ max_val → "NORMAL"

#### Method: `get_abnormal_tests(comparison_results)`
**Purpose:** Filter and return only abnormal results
```
Input: comparison_results from compare_all()
Process:
  1. Iterate through all results
  2. Keep only tests with status "LOW" or "HIGH"
Output: {TestName: {value, unit, status, reference_range}, ...}
```

---

### 4. **rag_pipeline.py** - RAG (Retrieval-Augmented Generation) Pipeline
**Purpose:** Generate medical explanations using vector retrieval + LLM

#### Class: `MedicalRAGPipeline`

**Class Attribute: `EXPLANATION_PROMPT`**
System prompt for Gemini API:
```
- Role: Medical information assistant
- Constraints:
  ✗ Do NOT diagnose
  ✗ Do NOT prescribe treatment
  ✗ Do NOT provide medical advice
  ✓ Only explain what HIGH/LOW means
  ✓ Keep explanation short and calming
  ✓ Use plain language
- Output format: JSON with {summary, possible_meaning, when_to_consult_doctor}
```

**Constructor: `__init__()`**
```
Initialization steps:
  1. Load GEMINI_API_KEY from environment
  2. Configure Gemini SDK with API key
  3. Initialize Gemini model:
     - Model: "gemini-1.5-flash"
     - Temperature: 0.3 (deterministic)
  4. Load HuggingFace embeddings:
     - Model: "sentence-transformers/all-MiniLM-L6-v2"
  5. Load FAISS vector store from disk
  6. Create PromptTemplate with 6 variables:
     - retrieved_context
     - test_name
     - value
     - unit
     - status
     - reference_range
```

#### Method: `_load_vector_store()`
```
Process:
  1. Get vector store path from get_vector_store_path()
  2. Check if path exists (error if not)
  3. Load FAISS database using:
     - Path: vector_store/
     - Embeddings: HuggingFaceEmbeddings (same as ingestion)
     - allow_dangerous_deserialization=True (required for FAISS)
Output: Loaded FAISS vector store object
```

#### Method: `explain_abnormal_result(test_name, value, unit, status, reference_range)`
**Purpose:** Generate explanation for a single abnormal test
```
Process:
  1. Create search query: "{test_name} {status} abnormal meaning causes"
  2. Similarity search in FAISS vector store (k=3 documents):
     - Retrieves top 3 most relevant chunks from medical knowledge
  3. Combine retrieved documents into context string
  4. Format prompt using EXPLANATION_PROMPT template with:
     - retrieved_context (from similarity search)
     - test_name, value, unit, status, reference_range
  5. Call Gemini API with formatted prompt:
     - model.generate_content(prompt)
  6. Process response:
     - Strip markdown code blocks if present
     - Parse JSON response
     - Validate required fields:
       - summary
       - possible_meaning
       - when_to_consult_doctor
  7. Handle errors with fallback explanation
Output: Dict with {summary, possible_meaning, when_to_consult_doctor}
```

#### Method: `explain_multiple(abnormal_results)`
**Purpose:** Generate explanations for multiple abnormal tests
```
Input: abnormal_results Dict from BenchmarkComparator.get_abnormal_tests()
Process:
  1. Iterate through abnormal results
  2. Call explain_abnormal_result() for each test
  3. Collect all explanations in dictionary
Output: {TestName: {explanation_dict}, ...}
```

#### Method: `_get_fallback_explanation(test_name, status)`
**Purpose:** Return generic explanation when LLM fails
- Returns static JSON with placeholders
- Used when Gemini API call fails or response is invalid

#### Method: `chat(question, lab_results=None)`
**Purpose:** Answer free-form questions about medical tests/lab results
```
Process:
  1. Similarity search: query FAISS with user's question (k=5 documents)
  2. Retrieve top 5 most relevant medical knowledge chunks
  3. Build context:
     - Retrieved context from vector store
     - Optional: formatted lab_results if provided
  4. Create chat prompt:
     - System instructions: provide medical info only, don't diagnose/prescribe
     - Retrieved medical context
     - Lab results context (if provided)
     - User's question
  5. Call Gemini API with chat prompt
  6. Return response text
Output: String answer from LLM
```

---

### 5. **ingest_medical_knowledge.py** - Vector Store Ingestion Script
**Purpose:** Pre-processes medical knowledge documents and creates FAISS vector database

#### Class: `MedicalKnowledgeIngestor`

**Constructor: `__init__()`**
```
Initialization:
  1. Get medical_knowledge directory path
  2. Get vector_store directory path
  3. Load HuggingFace embeddings (same as rag_pipeline):
     - Model: "sentence-transformers/all-MiniLM-L6-v2"
     - Produces 384-dimensional vectors per text chunk
  4. Initialize text splitter:
     - chunk_size: 500 characters per chunk
     - chunk_overlap: 50 characters (overlap between chunks)
     - Ensures context continuity between chunks
```

#### Method: `load_documents()`
**Purpose:** Load all .txt files from medical_knowledge/ directory
```
Process:
  1. Check if medical_knowledge directory exists
  2. Find all .txt files in directory
  3. For each file:
     - Open and read entire content
     - Create LangChain Document object with:
       - page_content: file text
       - metadata:
         - source: filename
         - test_name: filename without extension
  4. Error handling: log errors but continue with other files
Output: List[Document] objects
```

#### Method: `split_documents(documents)`
**Purpose:** Split documents into semantic chunks
```
Process:
  1. Use RecursiveCharacterTextSplitter to break documents into ~500 char chunks
  2. Chunks overlap by 50 characters (for context preservation)
  3. Preserves document metadata in chunks
Output: List[Document] chunks
```

#### Method: `create_vector_store(chunks)`
**Purpose:** Create FAISS vector database from document chunks
```
Process:
  1. Use HuggingFace embeddings to convert text chunks to vectors
  2. Create FAISS index from vectors:
     - Each chunk gets a 384-dimensional vector
     - FAISS stores vectors for fast similarity search
  3. FAISS also stores mapping back to original text
Output: FAISS vector store object
```

#### Method: `save_vector_store(vector_store)`
**Purpose:** Save FAISS vector store to disk
```
Process:
  1. Ensure vector_store/ directory exists
  2. Save FAISS index to disk:
     - Saves index file (binary vector database)
     - Saves metadata
Output: Files written to vector_store/ directory
```

#### Method: `ingest()`
**Purpose:** Execute complete ingestion pipeline
```
Orchestration:
  1. load_documents()
  2. split_documents()
  3. create_vector_store()
  4. save_vector_store()
  5. Log success or error
```

#### Main Entry Point
```python
def main():
    logger.info("Starting medical knowledge ingestion...")
    ingestor = MedicalKnowledgeIngestor()
    ingestor.ingest()
    # Output: "✅ Medical knowledge ingestion completed successfully!"
```

**Run:** `python ingest_medical_knowledge.py`
**Duration:** ~1-2 minutes (depending on document size and CPU)
**Output:** `vector_store/` directory with FAISS index files

---

### 6. **utils.py** - Utility Functions
**Purpose:** Common helper functions and logging configuration

#### Logging Setup
```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
```
- Global logger instance used across all modules
- Log level: INFO
- Format includes timestamp, module name, level, message

#### Functions

**`get_project_root() → Path`**
- Returns: Absolute path to project root directory
- Uses: `Path(__file__).parent`

**`get_medical_knowledge_dir() → Path`**
- Returns: Path to medical_knowledge/ directory
- Used by: ingest_medical_knowledge.py

**`get_vector_store_path() → Path`**
- Returns: Path to vector_store/ directory
- Used by: rag_pipeline.py, ingest_medical_knowledge.py

**`ensure_dir_exists(dir_path: Path) → None`**
- Creates directory if it doesn't exist
- Uses: `Path.mkdir(parents=True, exist_ok=True)`
- Used by: ingest_medical_knowledge.py

**`load_env() → str`**
- Loads .env file using python-dotenv
- Retrieves GEMINI_API_KEY environment variable
- Returns: API key string or None if not set
- Used by: app.py, rag_pipeline.py

---

### 7. **requirements.txt** - Python Dependencies
**Purpose:** Lists all Python package dependencies with versions

```
fastapi==0.110.0              # REST API framework
uvicorn==0.29.0               # ASGI server

langchain==0.1.20             # RAG framework
langchain-community==0.0.38   # Community integrations

faiss-cpu==1.7.4              # Vector similarity search (CPU version)

sentence-transformers==2.6.1  # HuggingFace embeddings
torch==2.2.2                  # PyTorch (dependency of transformers)

google-generativeai==0.5.4    # Google Gemini SDK

pdfplumber==0.10.3            # PDF text/table extraction

python-dotenv==1.0.1          # Load .env files
pydantic==1.10.13             # Data validation
```

**Installation:**
```bash
pip install -r requirements.txt
```

---

### 8. **Medical Knowledge Files** (medical_knowledge/)
**Purpose:** Curated medical information for RAG context retrieval

Files:
- `hemoglobin.txt` - Information about hemoglobin tests
- `cholesterol.txt` - Information about cholesterol
- `glucose.txt` - Information about blood glucose
- `creatinine.txt` - Information about kidney function
- `white_blood_cell_count.txt` - Information about WBC
- `platelet_count.txt` - Information about platelet function
- `tsh.txt` - Information about thyroid hormones

**Content:** Medical knowledge about:
- What each test measures
- What HIGH values mean
- What LOW values mean
- Possible causes
- When to see a doctor

**Usage:** Documents are:
1. Loaded during ingestion
2. Split into ~500 character chunks
3. Embedded into vectors
4. Stored in FAISS
5. Retrieved during explanation generation using similarity search

---

### 9. **FAISS Vector Store** (vector_store/)
**Purpose:** Fast similarity search index for medical knowledge

**Structure:**
- `index.faiss` - Binary FAISS index file
- Metadata for chunk-to-document mapping

**Creation:**
- Created by: ingest_medical_knowledge.py
- Input: Medical knowledge documents split into chunks
- Embedding model: sentence-transformers/all-MiniLM-L6-v2 (384-dim vectors)

**Usage:**
- Loaded by: rag_pipeline.py
- Performs similarity searches: `vector_store.similarity_search(query, k=N)`
- Returns: Top N most relevant document chunks

---

## File-by-File Breakdown

### app.py (297 lines)
```
90-95    - Imports (FastAPI, Pydantic, custom modules)
17-23    - FastAPI initialization with metadata
25-49    - Pydantic models (AnalyzeRequest, TestExplanation, TestResult, etc.)
58-66    - Global RAG pipeline instance
68-90    - Startup event handler
92-102   - Root endpoint (GET /)
104-110  - Health check endpoint (GET /health)
112-180  - Analyze endpoint (POST /analyze) - main analysis pipeline
182-220  - Chat endpoint (POST /chat)
222-240  - Overall summary generator function
242-297  - Main execution (uvicorn.run)
```

### parser.py (185 lines)
```
7-22     - LabReportParser class definition + test_patterns regex list
24-56    - parse_pdf() - main parsing method
58-102   - _parse_table() - table extraction logic
104-147  - _parse_text() - unstructured text parsing
149-159  - _find_column_index() - helper for table parsing
161-166  - _clean_text() - text normalization
168-176  - _extract_numeric() - numeric value extraction
178-185  - _normalize_test_name() - standardize test names
```

### comparator.py (242 lines)
```
8-50     - DEFAULT_RANGES dictionary with 9 tests
51-59    - __init__() - constructor
61-102   - compare_all() - batch comparison
104-143  - compare_single() - single test comparison
145-167  - _parse_range() - parse range strings
169-186  - _get_default_range() - lookup default ranges
188-196  - _determine_status() - LOW/NORMAL/HIGH logic
198-210  - get_abnormal_tests() - filter abnormal results
```

### rag_pipeline.py (261 lines)
```
13-44    - EXPLANATION_PROMPT constant
46-83    - __init__() - initialization with Gemini config
85-100   - _load_vector_store() - load FAISS from disk
102-158  - explain_abnormal_result() - single test explanation
160-178  - explain_multiple() - batch explanations
180-188  - _get_fallback_explanation() - fallback logic
190-240  - chat() - free-form Q&A method
```

### ingest_medical_knowledge.py (200 lines)
```
9-22     - MedicalKnowledgeIngestor __init__()
24-50    - load_documents() - load .txt files
52-67    - split_documents() - chunk splitting
69-81    - create_vector_store() - create FAISS index
83-93    - save_vector_store() - persist to disk
95-111   - ingest() - orchestration method
113-120  - main() - script entry point
```

### utils.py (100 lines)
```
5-11     - Logging configuration
12       - Global logger instance
15-18    - get_project_root()
20-23    - get_medical_knowledge_dir()
25-28    - get_vector_store_path()
30-34    - ensure_dir_exists()
36-43    - load_env()
```

---

## Data Flow

### Analyze Endpoint Flow

```
HTTP POST /analyze
├── Request: {"pdf_path": "...", "gender": "male"}
│
├── 1. VALIDATION
│   ├── Check: PDF file exists
│   └── Check: File extension is .pdf
│
├── 2. PDF PARSING (parser.py)
│   ├── Open PDF with pdfplumber
│   ├── Extract text from all pages
│   ├── Extract tables from all pages
│   ├── Parse tables to find test columns
│   ├── Parse text using regex patterns
│   └── Output: {TestName: {value, unit, range}}
│
├── 3. BENCHMARK COMPARISON (comparator.py)
│   ├── Initialize BenchmarkComparator with gender
│   ├── For each test:
│   │   ├── Parse range string or get default
│   │   ├── Compare value against min/max
│   │   └── Determine: LOW / NORMAL / HIGH
│   └── Output: {TestName: {value, unit, status, reference_range}}
│
├── 4. IDENTIFY ABNORMAL RESULTS (comparator.py)
│   └── Filter tests with status: LOW or HIGH
│
├── 5. GENERATE EXPLANATIONS (rag_pipeline.py)
│   ├── For each abnormal test:
│   │   ├── Create search query: "{test_name} {status} abnormal meaning"
│   │   ├── Similarity search FAISS (k=3):
│   │   │   └── Retrieve top 3 related medical knowledge chunks
│   │   ├── Format prompt with:
│   │   │   ├── retrieved context
│   │   │   ├── test name, value, unit, status, reference_range
│   │   │   └── system instructions (no diagnosis/prescription)
│   │   ├── Call Gemini: model.generate_content(prompt)
│   │   ├── Parse JSON response
│   │   └── Output: {summary, possible_meaning, when_to_consult_doctor}
│   └── Collect: {TestName: explanation_dict}
│
├── 6. BUILD RESPONSE (app.py)
│   ├── Generate overall_summary (human-friendly)
│   ├── Create AnalyzeResponse with:
│   │   ├── overall_summary
│   │   ├── total_tests: count
│   │   ├── abnormal_tests: count
│   │   └── tests: List[TestResult]
│   │       └── Each includes: name, value, unit, status, range, explanation
│
└── HTTP 200 OK
    └── Response: AnalyzeResponse (JSON)
```

### Chat Endpoint Flow

```
HTTP POST /chat
├── Request: {"question": "Why is my X high?", "lab_results": {...}}
│
├── 1. SIMILARITY SEARCH (rag_pipeline.py)
│   ├── Query: User's question text
│   ├── Search FAISS vector store (k=5)
│   └── Retrieve: Top 5 relevant medical knowledge chunks
│
├── 2. BUILD CONTEXT
│   ├── Medical context: Retrieved chunks
│   └── Lab context: Formatted lab_results (if provided)
│
├── 3. CREATE PROMPT
│   ├── System role: Medical information assistant
│   ├── Rules:
│   │   ├── ✗ No diagnosis
│   │   ├── ✗ No prescriptions
│   │   └── ✓ Provide information only
│   ├── Retrieved context
│   ├── Lab results context
│   └── User question
│
├── 4. CALL LLM (Gemini)
│   └── model.generate_content(full_prompt)
│
├── 5. RETURN RESPONSE
│   └── ChatResponse: {question, answer}
│
└── HTTP 200 OK
    └── Response: ChatResponse (JSON)
```

---

## Key Algorithms

### 1. PDF Text Extraction & Regex Parsing
**Location:** parser.py, `_parse_text()`
**Algorithm:**
```
Input: Raw text from PDF
Process:
  1. Split text into lines
  2. For each line:
     For each regex pattern:
       Match pattern groups:
         - Group[0]: Test name
         - Group[1]: Numeric value
         - Group[2]: Unit
         - Group[3]: Reference range
       If match found:
         - Normalize test name
         - Extract numeric value
         - Store in results dict
Output: Extracted tests
Complexity: O(n * m * p) where:
  - n = number of lines
  - m = number of patterns
  - p = average line length
```

### 2. Table Parsing with Column Detection
**Location:** parser.py, `_parse_table()`
**Algorithm:**
```
Input: 2D table (list of lists)
Process:
  1. Get header row (first row)
  2. For each target column type (test, value, unit, range):
     Search header for keywords
     Store column index if found
  3. For each data row:
     Extract: test_name, value, unit, range
     from corresponding columns
     Validate: value is numeric
     Store in results dict
Output: Extracted tests
```

### 3. Reference Range Comparison
**Location:** comparator.py, `compare_single()`
**Algorithm:**
```
Input: test_name, value, range_string
Process:
  1. Parse range_string with regex to extract min/max
  2. If parsing fails:
     Look up test in DEFAULT_RANGES
     Select gender-specific range if available
     Else use default range
  3. If no range found:
     Return UNKNOWN status
  4. Compare value:
     If value < min:    return "LOW"
     If value > max:    return "HIGH"
     Else:              return "NORMAL"
Output: Status and reference range string
```

### 4. RAG Explanation Generation
**Location:** rag_pipeline.py, `explain_abnormal_result()`
**Algorithm:**
```
Input: test_name, value, unit, status, reference_range
Process:
  1. Create search query: 
     "{test_name} {status} abnormal meaning causes"
  2. Vector similarity search:
     Embed query → 384-dim vector
     Find k=3 nearest neighbors in FAISS
     Retrieve top 3 document chunks
  3. Build prompt:
     system rules +
     retrieved_context +
     {test_name, value, unit, status, reference_range}
  4. Call Gemini API:
     model.generate_content(prompt)
     Returns: Generated text with JSON
  5. Parse response:
     Extract JSON
     Validate required fields
     Return if valid, else fallback
Output: {summary, possible_meaning, when_to_consult_doctor}
Complexity: O(1) vector search due to FAISS indexing
```

### 5. Vector Similarity Search (FAISS)
**Location:** rag_pipeline.py, `chat()` and `explain_abnormal_result()`
**Algorithm:** FAISS Similarity Search
```
Index Structure: FAISS (Facebook AI Similarity Search)
- Vector dimension: 384 (from all-MiniLM-L6-v2)
- Index type: Flat (exact nearest neighbor search)
- Size: Number of document chunks

Query Process:
  1. Embed query text → 384-dim vector
  2. Compute similarity to all indexed vectors
  3. Return k nearest neighbors
  4. Map back to original document chunks

Time Complexity: O(n) exact search (linear with vectors)
Space Complexity: O(n * 384) for stored vectors
```

---

## Configuration & Customization

### Adding New Lab Tests

**Step 1:** Create medical knowledge file
```bash
medical_knowledge/new_test.txt
# Add comprehensive information about the test
```

**Step 2:** Add to parser regex patterns
```python
# parser.py - add to test_patterns list
r'(?i)(new_test|abbr)\s*:?\s*(\d+\.?\d*)\s*([a-zA-Z/]+)?\s*(?:ref|range)?:?\s*(\d+\.?\d*\s*-\s*\d+\.?\d*)?',
```

**Step 3:** Add default reference range
```python
# comparator.py - add to DEFAULT_RANGES
"New Test": {
    "default": {"min": 10, "max": 50, "unit": "unit_here"}
}
```

**Step 4:** Re-ingest medical knowledge
```bash
python ingest_medical_knowledge.py
```

### Adjusting RAG Parameters

**Temperature (Determinism):**
```python
# rag_pipeline.py - __init__()
"temperature": 0.3  # 0.0=deterministic, 1.0=creative
```
- Lower: More consistent, factual responses
- Higher: More creative, varied responses

**Vector Retrieval Count:**
```python
# rag_pipeline.py - explain_abnormal_result() and chat()
docs = self.vector_store.similarity_search(query, k=3)  # k=number of chunks
```
- Lower: Faster, less context
- Higher: More context, slower

**Chunk Size:**
```python
# ingest_medical_knowledge.py - __init__()
self.text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,     # Characters per chunk
    chunk_overlap=50,   # Overlap between chunks
)
```

---

## API Response Examples

### Analyze Response
```json
{
  "overall_summary": "Out of 5 tests, 2 results are outside normal ranges.",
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
        "summary": "Hemoglobin measures oxygen-carrying protein in red blood cells.",
        "possible_meaning": "Low hemoglobin (anemia) means insufficient oxygen-carrying capacity.",
        "when_to_consult_doctor": "Consult your doctor for evaluation and diagnosis."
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

### Chat Response
```json
{
  "question": "Why might my glucose be high?",
  "answer": "High glucose levels can result from various factors including diabetes, stress, certain medications, infection, or recent meals. It's important to discuss this with your healthcare provider for proper evaluation..."
}
```

---

## Development & Deployment

### Prerequisites
- Python 3.11+
- Google Gemini API key (from makersuite.google.com/app/apikey)

### Setup
```bash
# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows

# Install dependencies
pip install -r requirements.txt

# Create .env file
# GEMINI_API_KEY=your_key_here

# Ingest medical knowledge
python ingest_medical_knowledge.py

# Start server
python app.py
# API available at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### Production Considerations
- Add authentication (JWT/OAuth)
- Implement rate limiting
- Use HTTPS
- Add request validation/sanitization
- Secure API key storage
- Add logging & monitoring
- Use production ASGI server (Uvicorn with multiple workers)
- Add database for caching responses
- Implement request/response logging

---

**Document Generated:** February 28, 2026
**Project Status:** Production-Ready
**Last Updated:** Current version in workspace

