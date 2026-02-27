"""
RAG Pipeline Module
Retrieval-Augmented Generation for explaining abnormal lab values.
Uses FAISS for vector retrieval and Google Gemini for generation.
"""
import os
import json
from typing import Dict, List
from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain.embeddings import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate

from utils import logger, get_vector_store_path, load_env


class MedicalRAGPipeline:
    """RAG pipeline for generating medical explanations for abnormal lab values."""
    
    EXPLANATION_PROMPT = """You are a medical information assistant.

Explain the lab test result in simple language.

Rules:
- Do NOT diagnose.
- Do NOT prescribe treatment.
- Do NOT provide medical advice.
- Only explain what HIGH or LOW means.
- Keep explanation short and calming.
- Use plain language.

Context:
{retrieved_context}

Test:
{test_name}

Value:
{value} {unit}

Status:
{status}

Reference Range:
{reference_range}

Respond in JSON format with exactly these fields:
{{
"summary": "A brief 1-2 sentence summary of what this test measures",
"possible_meaning": "What a {status} value might indicate in simple terms",
"when_to_consult_doctor": "When someone should talk to their doctor"
}}

Respond only with valid JSON, no additional text."""
    
    def __init__(self):
        """Initialize the RAG pipeline."""
        # Load API key
        self.api_key = load_env()
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found. Please set it in .env file")
        
        # Initialize embeddings
        logger.info("Loading embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        
        # Load vector store
        self.vector_store = self._load_vector_store()
        
        # Initialize LLM
        logger.info("Initializing Gemini LLM...")
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-pro",
            google_api_key=self.api_key,
            temperature=0.3
        )
        
        # Create prompt template
        self.prompt_template = PromptTemplate(
            input_variables=[
                "retrieved_context",
                "test_name",
                "value",
                "unit",
                "status",
                "reference_range"
            ],
            template=self.EXPLANATION_PROMPT
        )
    
    def _load_vector_store(self) -> FAISS:
        """Load the FAISS vector store."""
        vector_store_path = get_vector_store_path()
        
        if not vector_store_path.exists():
            raise FileNotFoundError(
                f"Vector store not found at {vector_store_path}. "
                "Please run ingest_medical_knowledge.py first."
            )
        
        logger.info(f"Loading vector store from {vector_store_path}")
        try:
            vector_store = FAISS.load_local(
                str(vector_store_path),
                self.embeddings,
                allow_dangerous_deserialization=True
            )
            logger.info("Vector store loaded successfully")
            return vector_store
        except Exception as e:
            logger.error(f"Error loading vector store: {str(e)}")
            raise
    
    def explain_abnormal_result(
        self,
        test_name: str,
        value: float,
        unit: str,
        status: str,
        reference_range: str
    ) -> Dict:
        """
        Generate explanation for an abnormal lab test result.
        
        Args:
            test_name: Name of the test
            value: Test value
            unit: Unit of measurement
            status: "LOW" or "HIGH"
            reference_range: Reference range string
        
        Returns:
            Dictionary with explanation fields
        """
        logger.info(f"Generating explanation for {test_name}: {value} ({status})")
        
        try:
            # Retrieve relevant context
            query = f"{test_name} {status} abnormal meaning causes"
            docs = self.vector_store.similarity_search(query, k=3)
            
            # Combine retrieved documents
            retrieved_context = "\n\n".join([doc.page_content for doc in docs])
            
            # Build prompt
            prompt = self.prompt_template.format(
                retrieved_context=retrieved_context,
                test_name=test_name,
                value=value,
                unit=unit,
                status=status,
                reference_range=reference_range
            )
            
            # Generate response
            response = self.llm.invoke(prompt)
            
            # Parse JSON response
            try:
                # Extract JSON from response
                response_text = response.content.strip()
                
                # Remove markdown code blocks if present
                if response_text.startswith("```json"):
                    response_text = response_text.replace("```json", "").replace("```", "").strip()
                elif response_text.startswith("```"):
                    response_text = response_text.replace("```", "").strip()
                
                explanation = json.loads(response_text)
                
                # Validate required fields
                required_fields = ["summary", "possible_meaning", "when_to_consult_doctor"]
                for field in required_fields:
                    if field not in explanation:
                        explanation[field] = "Information not available"
                
                return explanation
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {str(e)}")
                logger.error(f"Response: {response.content}")
                # Return fallback explanation
                return self._get_fallback_explanation(test_name, status)
        
        except Exception as e:
            logger.error(f"Error generating explanation: {str(e)}")
            return self._get_fallback_explanation(test_name, status)
    
    def explain_multiple(self, abnormal_results: Dict[str, Dict]) -> Dict[str, Dict]:
        """
        Generate explanations for multiple abnormal results.
        
        Args:
            abnormal_results: Dictionary of abnormal test results
        
        Returns:
            Dictionary mapping test names to explanations
        """
        explanations = {}
        
        for test_name, result in abnormal_results.items():
            explanation = self.explain_abnormal_result(
                test_name=test_name,
                value=result["value"],
                unit=result.get("unit", ""),
                status=result["status"],
                reference_range=result.get("reference_range", "")
            )
            explanations[test_name] = explanation
        
        return explanations
    
    def _get_fallback_explanation(self, test_name: str, status: str) -> Dict:
        """
        Provide a fallback explanation when generation fails.
        
        Args:
            test_name: Name of the test
            status: "LOW" or "HIGH"
        
        Returns:
            Dictionary with basic explanation
        """
        return {
            "summary": f"{test_name} is a lab test that measures specific aspects of your health.",
            "possible_meaning": f"Your {test_name} level is {status}, which means it falls outside the normal reference range.",
            "when_to_consult_doctor": "Please discuss these results with your healthcare provider for proper interpretation and guidance."
        }
