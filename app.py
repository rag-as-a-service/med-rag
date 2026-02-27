"""
FastAPI Application
Main API server for Lab Report Intelligence Agent.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
import os
from pathlib import Path

from parser import LabReportParser
from comparator import BenchmarkComparator
from rag_pipeline import MedicalRAGPipeline
from utils import logger, load_env


# Initialize FastAPI app
app = FastAPI(
    title="Lab Report Intelligence Agent",
    description="Analyze lab reports and provide medical insights",
    version="1.0.0"
)


# Request/Response Models
class AnalyzeRequest(BaseModel):
    """Request model for analyze endpoint."""
    pdf_path: str = Field(..., description="Path to the lab report PDF file")
    gender: Optional[str] = Field("default", description="Patient gender: 'male', 'female', or 'default'")


class TestExplanation(BaseModel):
    """Model for test explanation."""
    summary: str
    possible_meaning: str
    when_to_consult_doctor: str


class TestResult(BaseModel):
    """Model for individual test result."""
    test_name: str
    value: float
    unit: str
    status: str
    reference_range: str
    explanation: Optional[TestExplanation] = None


class AnalyzeResponse(BaseModel):
    """Response model for analyze endpoint."""
    overall_summary: str
    total_tests: int
    abnormal_tests: int
    tests: List[TestResult]


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    question: str = Field(..., description="Question about the lab results or medical tests")
    lab_results: Optional[Dict] = Field(None, description="Optional lab test results for context")


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    question: str
    answer: str


# Global instances (initialized on startup)
rag_pipeline: Optional[MedicalRAGPipeline] = None


@app.on_event("startup")
async def startup_event():
    """Initialize components on startup."""
    global rag_pipeline
    
    logger.info("Starting Lab Report Intelligence Agent...")
    
    # Load environment variables
    api_key = load_env()
    if not api_key:
        logger.error("GEMINI_API_KEY not found in environment")
        raise ValueError("GEMINI_API_KEY must be set in .env file")
    
    # Initialize RAG pipeline
    try:
        logger.info("Initializing RAG pipeline...")
        rag_pipeline = MedicalRAGPipeline()
        logger.info("✅ RAG pipeline initialized successfully")
    except Exception as e:
        logger.error(f"❌ Failed to initialize RAG pipeline: {str(e)}")
        raise
    
    logger.info("✅ Application startup complete")


@app.get("/")
async def root():
    """Root endpoint - health check."""
    return {
        "status": "healthy",
        "service": "Lab Report Intelligence Agent",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "rag_pipeline_ready": rag_pipeline is not None
    }


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze_lab_report(request: AnalyzeRequest):
    """
    Analyze a lab report PDF and generate insights.
    
    Args:
        request: AnalyzeRequest with pdf_path and optional gender
    
    Returns:
        AnalyzeResponse with test results and explanations
    """
    logger.info(f"Received analyze request for: {request.pdf_path}")
    
    # Validate PDF path
    pdf_path = Path(request.pdf_path)
    if not pdf_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"PDF file not found: {request.pdf_path}"
        )
    
    if not pdf_path.suffix.lower() == '.pdf':
        raise HTTPException(
            status_code=400,
            detail="File must be a PDF"
        )
    
    try:
        # Step 1: Parse PDF
        logger.info("Step 1: Parsing PDF...")
        parser = LabReportParser()
        parsed_tests = parser.parse_pdf(str(pdf_path))
        
        if not parsed_tests:
            raise HTTPException(
                status_code=400,
                detail="No lab test results found in PDF"
            )
        
        # Step 2: Compare against benchmarks
        logger.info("Step 2: Comparing against benchmarks...")
        comparator = BenchmarkComparator(gender=request.gender)
        comparison_results = comparator.compare_all(parsed_tests)
        
        # Step 3: Get abnormal results
        logger.info("Step 3: Identifying abnormal results...")
        abnormal_results = comparator.get_abnormal_tests(comparison_results)
        
        # Step 4: Generate explanations for abnormal results
        logger.info("Step 4: Generating explanations...")
        explanations = {}
        if abnormal_results and rag_pipeline:
            explanations = rag_pipeline.explain_multiple(abnormal_results)
        
        # Step 5: Build response
        logger.info("Step 5: Building response...")
        test_results = []
        
        for test_name, result in comparison_results.items():
            test_result = TestResult(
                test_name=test_name,
                value=result["value"],
                unit=result["unit"],
                status=result["status"],
                reference_range=result["reference_range"],
                explanation=None
            )
            
            # Add explanation if abnormal
            if test_name in explanations:
                test_result.explanation = TestExplanation(**explanations[test_name])
            
            test_results.append(test_result)
        
        # Generate overall summary
        overall_summary = generate_overall_summary(
            total_tests=len(test_results),
            abnormal_count=len(abnormal_results)
        )
        
        response = AnalyzeResponse(
            overall_summary=overall_summary,
            total_tests=len(test_results),
            abnormal_tests=len(abnormal_results),
            tests=test_results
        )
        
        logger.info("✅ Analysis complete")
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Analysis failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}"
        )


@app.post("/chat", response_model=ChatResponse)
async def chat_about_results(request: ChatRequest):
    """
    Chat with the LLM about lab results and medical tests.
    
    Args:
        request: ChatRequest with question and optional lab_results
    
    Returns:
        ChatResponse with the answer
    """
    logger.info(f"Received chat query: {request.question}")
    
    if not rag_pipeline:
        raise HTTPException(
            status_code=503,
            detail="RAG pipeline not initialized"
        )
    
    try:
        # Get answer from RAG pipeline
        answer = rag_pipeline.chat(
            question=request.question,
            lab_results=request.lab_results
        )
        
        response = ChatResponse(
            question=request.question,
            answer=answer
        )
        
        logger.info("✅ Chat response generated")
        return response
    
    except Exception as e:
        logger.error(f"❌ Chat failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Chat failed: {str(e)}"
        )


def generate_overall_summary(total_tests: int, abnormal_count: int) -> str:
    """
    Generate an overall summary of the lab report.
    
    Args:
        total_tests: Total number of tests
        abnormal_count: Number of abnormal tests
    
    Returns:
        Summary string
    """
    if abnormal_count == 0:
        return (
            f"All {total_tests} lab test results are within normal reference ranges. "
            "This is a positive indication of your health status."
        )
    elif abnormal_count == 1:
        return (
            f"Out of {total_tests} tests, 1 result is outside the normal range. "
            "Please review the detailed explanation and consult with your healthcare provider."
        )
    else:
        return (
            f"Out of {total_tests} tests, {abnormal_count} results are outside normal ranges. "
            "Please review the detailed explanations and consult with your healthcare provider "
            "for proper evaluation and guidance."
        )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
