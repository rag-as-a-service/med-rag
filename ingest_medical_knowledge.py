"""
Medical Knowledge Ingestion Script
Ingests medical knowledge documents into FAISS vector store.
Run this once before starting the API server.
"""
import sys
from pathlib import Path
from typing import List

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.docstore.document import Document

from utils import (
    logger,
    get_medical_knowledge_dir,
    get_vector_store_path,
    ensure_dir_exists
)


class MedicalKnowledgeIngestor:
    """Ingests medical knowledge documents into vector store."""
    
    def __init__(self):
        """Initialize the ingestor."""
        self.knowledge_dir = get_medical_knowledge_dir()
        self.vector_store_path = get_vector_store_path()
        
        # Initialize embeddings
        logger.info("Loading embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            length_function=len,
        )
    
    def load_documents(self) -> List[Document]:
        """
        Load all text documents from medical knowledge directory.
        
        Returns:
            List of Document objects
        """
        if not self.knowledge_dir.exists():
            raise FileNotFoundError(
                f"Medical knowledge directory not found: {self.knowledge_dir}"
            )
        
        documents = []
        txt_files = list(self.knowledge_dir.glob("*.txt"))
        
        if not txt_files:
            raise FileNotFoundError(
                f"No .txt files found in {self.knowledge_dir}"
            )
        
        logger.info(f"Found {len(txt_files)} text files")
        
        for file_path in txt_files:
            logger.info(f"Loading {file_path.name}")
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Create document with metadata
                doc = Document(
                    page_content=content,
                    metadata={
                        "source": file_path.name,
                        "test_name": file_path.stem
                    }
                )
                documents.append(doc)
                
            except Exception as e:
                logger.error(f"Error loading {file_path.name}: {str(e)}")
                continue
        
        logger.info(f"Loaded {len(documents)} documents")
        return documents
    
    def split_documents(self, documents: List[Document]) -> List[Document]:
        """
        Split documents into chunks.
        
        Args:
            documents: List of documents to split
        
        Returns:
            List of document chunks
        """
        logger.info("Splitting documents into chunks...")
        chunks = self.text_splitter.split_documents(documents)
        logger.info(f"Created {len(chunks)} chunks")
        return chunks
    
    def create_vector_store(self, chunks: List[Document]) -> FAISS:
        """
        Create FAISS vector store from document chunks.
        
        Args:
            chunks: List of document chunks
        
        Returns:
            FAISS vector store
        """
        logger.info("Creating vector store...")
        vector_store = FAISS.from_documents(chunks, self.embeddings)
        logger.info("Vector store created successfully")
        return vector_store
    
    def save_vector_store(self, vector_store: FAISS) -> None:
        """
        Save vector store to disk.
        
        Args:
            vector_store: FAISS vector store to save
        """
        ensure_dir_exists(self.vector_store_path)
        logger.info(f"Saving vector store to {self.vector_store_path}")
        
        vector_store.save_local(str(self.vector_store_path))
        logger.info("Vector store saved successfully")
    
    def ingest(self) -> None:
        """Run the complete ingestion pipeline."""
        try:
            # Load documents
            documents = self.load_documents()
            
            # Split into chunks
            chunks = self.split_documents(documents)
            
            # Create vector store
            vector_store = self.create_vector_store(chunks)
            
            # Save to disk
            self.save_vector_store(vector_store)
            
            logger.info("✅ Medical knowledge ingestion completed successfully!")
            
        except Exception as e:
            logger.error(f"❌ Ingestion failed: {str(e)}")
            sys.exit(1)


def main():
    """Main entry point."""
    logger.info("Starting medical knowledge ingestion...")
    
    ingestor = MedicalKnowledgeIngestor()
    ingestor.ingest()


if __name__ == "__main__":
    main()
