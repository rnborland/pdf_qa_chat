import faiss
import numpy as np
from typing import List, Tuple
from openai import OpenAI

try:
    import tiktoken
    SEMANTIC_SEARCH_AVAILABLE = True
except ImportError:
    SEMANTIC_SEARCH_AVAILABLE = False


class SemanticSearch:
    """Uses FAISS and OpenAI embeddings to find semantically similar chunks from PDFs."""
    
    def __init__(self, api_key: str, chunk_size=2000, chunk_overlap=200):
        """
        Initialize semantic search with OpenAI embeddings.
        
        Args:
            api_key: OpenAI API key
            chunk_size: Token size for chunking (default 2000)
            chunk_overlap: Token overlap between chunks (default 200)
        """
        if not SEMANTIC_SEARCH_AVAILABLE:
            raise ImportError("Semantic search requires: pip install tiktoken")
        
        self.client = OpenAI(api_key=api_key)
        self.embedding_model = "text-embedding-3-small"  # Fast, cheap, 1536 dimensions
        self.index = None
        self.chunks = {}  # {chunk_id: chunk_text}
        self.embeddings = None
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
    
    def _count_tokens(self, text: str) -> int:
        """Count tokens in text using tiktoken."""
        return len(self.tokenizer.encode(text))
    
    def _chunk_text_by_tokens(self, text: str) -> List[str]:
        """
        Split text into chunks with specified token size and overlap.
        
        Args:
            text: Text to chunk
            
        Returns:
            list: List of text chunks
        """
        chunks = []
        tokens = self.tokenizer.encode(text)
        
        start_idx = 0
        while start_idx < len(tokens):
            # Get chunk of specified token size
            end_idx = min(start_idx + self.chunk_size, len(tokens))
            chunk_tokens = tokens[start_idx:end_idx]
            chunk_text = self.tokenizer.decode(chunk_tokens)
            chunks.append(chunk_text)
            
            # Move start with overlap
            start_idx = end_idx - self.chunk_overlap
            
            # Prevent infinite loop for small overlap
            if start_idx <= end_idx - self.chunk_size:
                break
        
        return chunks
    
    def build_index(self, full_text: str) -> None:
        """
        Build FAISS index from PDF text with token-based chunking.
        
        Args:
            full_text: Full PDF text with [PAGE N] markers
        """
        # Split into token-based chunks with overlap
        chunk_list = self._chunk_text_by_tokens(full_text)
        
        if not chunk_list:
            raise ValueError("No chunks created from PDF text")
        
        # Store chunks
        self.chunks = {i: chunk for i, chunk in enumerate(chunk_list)}
        
        print(f"Embedding {len(chunk_list)} chunks with OpenAI...")
        
        # Get embeddings from OpenAI API
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=chunk_list
        )
        
        # Extract embeddings and convert to numpy
        embeddings_list = [item.embedding for item in response.data]
        self.embeddings = np.array(embeddings_list, dtype='float32')
        
        # Build FAISS index
        dimension = self.embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(self.embeddings)
        
        print(f"Built index with {len(chunk_list)} chunks (dimension: {dimension})")
    
    def search(self, query: str, k: int = 4) -> Tuple[List[int], List[str], List[float]]:
        """
        Search for most relevant chunks.
        
        Args:
            query: User question/search query
            k: Number of chunks to retrieve (default 4)
            
        Returns:
            tuple: (chunk_ids, chunk_texts, distances)
        """
        if self.index is None:
            raise ValueError("Index not built. Call build_index() first.")
        
        # Get embedding for query from OpenAI
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=[query]
        )
        query_embedding = np.array([response.data[0].embedding], dtype='float32')
        
        # Search - retrieve k chunks
        distances, indices = self.index.search(query_embedding, min(k, len(self.chunks)))
        
        # Map indices to chunk texts
        chunk_ids = indices[0].tolist()
        chunk_texts = [self.chunks[i] for i in chunk_ids]
        distances = distances[0].tolist()
        
        return chunk_ids, chunk_texts, distances
    
    def get_relevant_context(self, query: str, k: int = 4) -> str:
        """
        Get relevant chunks combined as context for LLM.
        
        Args:
            query: User question
            k: Number of chunks to retrieve (default 4)
            
        Returns:
            str: Combined chunk texts
        """
        chunk_ids, chunk_texts, _ = self.search(query, k=k)
        return "\n\n".join(chunk_texts)
