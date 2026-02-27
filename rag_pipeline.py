"""
RAG Pipeline Module
Retrieval-Augmented Generation for explaining abnormal lab values.
Uses FAISS for vector retrieval and Google Gemini (SDK) for generation.
"""

import json
from typing import Dict

from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.prompts import PromptTemplate
import google.generativeai as genai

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

Respond only with valid JSON, no additional text.
"""

    def __init__(self):
        """Initialize the RAG pipeline."""

        # Load API key
        self.api_key = load_env()
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found. Please set it in .env file")

        # Configure Gemini SDK
        genai.configure(api_key=self.api_key)

        logger.info("Initializing Gemini model...")
        self.model = genai.GenerativeModel(
            model_name="gemini-1.5-flash",
            generation_config={
                "temperature": 0.3
            }
        )

        # Initialize embeddings
        logger.info("Loading embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )

        # Load vector store
        self.vector_store = self._load_vector_store()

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

        vector_store = FAISS.load_local(
            str(vector_store_path),
            self.embeddings,
            allow_dangerous_deserialization=True
        )

        logger.info("Vector store loaded successfully")
        return vector_store

    def explain_abnormal_result(
        self,
        test_name: str,
        value: float,
        unit: str,
        status: str,
        reference_range: str
    ) -> Dict:

        logger.info(f"Generating explanation for {test_name}: {value} ({status})")

        try:
            # Retrieve context
            query = f"{test_name} {status} abnormal meaning causes"
            docs = self.vector_store.similarity_search(query, k=3)

            retrieved_context = "\n\n".join(
                [doc.page_content for doc in docs]
            )

            # Build prompt
            prompt = self.prompt_template.format(
                retrieved_context=retrieved_context,
                test_name=test_name,
                value=value,
                unit=unit,
                status=status,
                reference_range=reference_range
            )

            # Call Gemini SDK
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()

            # Clean markdown if model wraps JSON
            if response_text.startswith("```"):
                response_text = response_text.replace("```json", "")
                response_text = response_text.replace("```", "")
                response_text = response_text.strip()

            explanation = json.loads(response_text)

            # Validate required fields
            required_fields = [
                "summary",
                "possible_meaning",
                "when_to_consult_doctor"
            ]

            for field in required_fields:
                if field not in explanation:
                    explanation[field] = "Information not available"

            return explanation

        except Exception as e:
            logger.error(f"Error generating explanation: {str(e)}")
            return self._get_fallback_explanation(test_name, status)

    def explain_multiple(self, abnormal_results: Dict[str, Dict]) -> Dict[str, Dict]:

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

        return {
            "summary": f"{test_name} is a lab test that measures specific aspects of your health.",
            "possible_meaning": f"Your {test_name} level is {status}, which means it falls outside the normal reference range.",
            "when_to_consult_doctor": "Please discuss these results with your healthcare provider for proper interpretation and guidance."
        }

    def chat(self, question: str, lab_results: Dict[str, Dict] = None) -> str:
        """
        Answer questions about medical tests and lab results using RAG.

        Args:
            question: User's question about their lab results or medical tests
            lab_results: Optional dictionary of lab test results

        Returns:
            String response from the LLM
        """
        logger.info(f"Processing chat query: {question}")

        try:
            # Retrieve relevant context from vector store
            docs = self.vector_store.similarity_search(question, k=5)
            retrieved_context = "\n\n".join(
                [doc.page_content for doc in docs]
            )

            # Build context with lab results if provided
            lab_context = ""
            if lab_results:
                lab_context = "\n\nLab Test Results:\n"
                for test_name, result in lab_results.items():
                    lab_context += f"- {test_name}: {result.get('value')} {result.get('unit')} ({result.get('status')})\n"

            # Create prompt for chat
            chat_prompt = f"""You are a helpful medical information assistant. 
Answer the user's question about lab tests and medical results in simple, easy-to-understand language.

Rules:
- Do NOT diagnose the patient.
- Do NOT prescribe medications or treatments.
- Providing medical information only.
- Be empathetic and supportive.
- Keep answers concise but informative.
- Suggest consulting a healthcare provider for medical advice.

Medical Knowledge Context:
{retrieved_context}
{lab_context}

User Question:
{question}

Provide a helpful, informative response:"""

            # Call Gemini
            response = self.model.generate_content(chat_prompt)
            answer = response.text.strip()

            logger.info("Chat response generated successfully")
            return answer

        except Exception as e:
            logger.error(f"Error generating chat response: {str(e)}")
            return f"I encountered an error processing your question. Please try again. Error: {str(e)}"