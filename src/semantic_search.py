import faiss
import numpy as np
import re
from typing import Dict, List, Tuple

try:
    from sentence_transformers import SentenceTransformer
    import tiktoken
    SEMANTIC_SEARCH_AVAILABLE = True
except ImportError:
    SEMANTIC_SEARCH_AVAILABLE = False


class SemanticSearch:
    """Uses FAISS and embeddings to find semantically similar pages from PDFs."""
    
    def __init__(self, model_name="all-MiniLM-L6-v2", chunk_size=2000, chunk_overlap=200):
        """
        Initialize semantic search with embeddings model.
        
        Args:
            model_name: Sentence transformer model to use
            chunk_size: Token size for chunking (default 2000)
            chunk_overlap: Token overlap between chunks (default 200)
        """
        if not SEMANTIC_SEARCH_AVAILABLE:
            raise ImportError("Semantic search requires: pip install faiss-cpu sentence-transformers tiktoken")
        
        self.model = SentenceTransformer(model_name)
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
        
        # Create embeddings for each chunk
        self.embeddings = self.model.encode(chunk_list, convert_to_numpy=True)
        
        # Build FAISS index
        dimension = self.embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(self.embeddings.astype('float32'))
    
    def build_index(self, full_text: str) -> None:
        """
        Build FAISS index from PDF text.
        
        Args:
            full_text: Full PDF text with [PAGE N] markers
        """
        # Extract pages
        self.pages = self._split_into_pages(full_text)
        
        if not self.pages:
            raise ValueError("No pages found in PDF text")
        
        # Create embeddings for each page
        page_texts = [self.pages[p] for p in sorted(self.pages.keys())]
        self.embeddings = self.model.encode(page_texts, convert_to_numpy=True)
        
        # Build FAISS index
        dimension = self.embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(self.embeddings.astype('float32'))
    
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
        
        # Embed query
        query_embedding = self.model.encode([query], convert_to_numpy=True)
        
        # Search - retrieve k chunks
        distances, indices = self.index.search(query_embedding.astype('float32'), min(k, len(self.chunks)))
        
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
    
    @staticmethod
    def _split_into_pages(full_text: str) -> Dict[int, str]:
        """
        Split text into pages by [PAGE N] markers.
        
        Returns:
            dict: {page_num: page_text}
        """
        pages = {}
        current_page = None
        current_content = []
        
        for line in full_text.split("\n"):
            match = re.search(r"\[PAGE (\d+)\]", line)
            if match:
                # Save previous page
                if current_page is not None:
                    pages[current_page] = "\n".join(current_content)
                
                current_page = int(match.group(1))
                current_content = [line]
            else:
                current_content.append(line)
        
        # Save last page
        if current_page is not None:
            pages[current_page] = "\n".join(current_content)
        
        return pages
