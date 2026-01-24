"""Vector store management with LangChain and FAISS."""

import os
import pickle
from typing import Optional
from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter


class VectorStoreManager:
    """Manages FAISS vector stores with disk caching."""
    
    def __init__(self, api_key: str, vectorstore_dir: str = "vectorstore"):
        """
        Initialize vector store manager.
        
        Args:
            api_key: OpenAI API key
            vectorstore_dir: Directory to cache vector stores
        """
        self.api_key = api_key
        self.vectorstore_dir = vectorstore_dir
        os.makedirs(vectorstore_dir, exist_ok=True)
        self.embeddings = OpenAIEmbeddings(openai_api_key=api_key)
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100,
            separators=["\n\n", "\n", " ", ""]
        )
    
    def _get_vectorstore_path(self, pdf_name: str) -> str:
        """Get the cache path for a PDF's vectorstore."""
        safe_name = pdf_name.lower().replace(" ", "_").replace(".", "_")
        return os.path.join(self.vectorstore_dir, f"{safe_name}.pkl")
    
    def load_or_create(self, pdf_text: str, pdf_name: str) -> FAISS:
        """
        Load cached vectorstore or create new one.
        
        Args:
            pdf_text: Full PDF text
            pdf_name: Name of PDF for caching
            
        Returns:
            FAISS vectorstore
        """
        cache_path = self._get_vectorstore_path(pdf_name)
        
        # Try to load from cache
        if os.path.exists(cache_path):
            try:
                with open(cache_path, "rb") as f:
                    vectorstore = pickle.load(f)
                print(f"✅ Loaded cached vectorstore for {pdf_name}")
                return vectorstore
            except Exception as e:
                print(f"⚠️ Failed to load cache: {e}. Rebuilding...")
        
        # Create new vectorstore
        print(f"Building vectorstore for {pdf_name}...")
        
        # Split text into chunks
        docs = self.text_splitter.create_documents([pdf_text])
        print(f"Created {len(docs)} chunks")
        
        # Create FAISS index
        vectorstore = FAISS.from_documents(docs, self.embeddings)
        
        # Cache to disk
        try:
            with open(cache_path, "wb") as f:
                pickle.dump(vectorstore, f)
            print(f"✅ Cached vectorstore to {cache_path}")
        except Exception as e:
            print(f"⚠️ Failed to cache: {e}")
        
        return vectorstore
    
    def clear_cache(self, pdf_name: str) -> None:
        """Clear cache for a specific PDF."""
        cache_path = self._get_vectorstore_path(pdf_name)
        if os.path.exists(cache_path):
            os.remove(cache_path)
            print(f"Cleared cache for {pdf_name}")
