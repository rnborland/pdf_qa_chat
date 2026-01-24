"""Chat engine using LangChain with RetrievalQA."""

from openai import OpenAI
import re
import string
from langchain.chat_models import ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from src.vectorstore_manager import VectorStoreManager

# Check if LangChain is available
try:
    from langchain.chat_models import ChatOpenAI
    SEMANTIC_SEARCH_AVAILABLE = True
except ImportError:
    SEMANTIC_SEARCH_AVAILABLE = False
    print("Warning: LangChain not available. Install with: pip install langchain")


class ChatEngine:
    """Handles chat interactions with OpenAI using LangChain RetrievalQA."""
    
    def __init__(self, api_key, model="gpt-4o-mini", use_semantic_search=True):
        """
        Initialize chat engine.
        
        Args:
            api_key: OpenAI API key
            model: Model name to use
            use_semantic_search: Whether to use semantic search (FAISS)
        """
        self.api_key = api_key
        self.model = model
        self.use_semantic_search = use_semantic_search
        self.client = OpenAI(api_key=api_key)
        self.vectorstore_manager = VectorStoreManager(api_key=api_key) if SEMANTIC_SEARCH_AVAILABLE else None
        self.qa_chain = None
    
    def _extract_page_references(self, text):
        """
        Extract page numbers from text using regex.
        
        Args:
            text: Text to extract from
            
        Returns:
            list: Page numbers found
        """
        # Look for [PAGE N] markers or "page X" references
        pages = set()
        
        # Match [PAGE N] markers
        page_markers = re.findall(r'\[PAGE (\d+)\]', text)
        pages.update(int(p) for p in page_markers)
        
        # Match "page X" or "Page X" references
        page_refs = re.findall(r'[Pp]age\s+(\d+)', text)
        pages.update(int(p) for p in page_refs)
        
        return sorted(list(pages))
    
    def query(self, user_question, pdf_text, conversation_history=None, pdf_name="document"):
        """
        Query the LLM with RAG using FAISS retrieval.
        
        Args:
            user_question: The user's question
            pdf_text: Full PDF text with [PAGE N] markers
            conversation_history: Previous messages for context
            pdf_name: Name of PDF for caching
            
        Returns:
            tuple: (response_text, page_references)
        """
        if conversation_history is None:
            conversation_history = []
        
        # Use semantic search with LangChain if available
        if self.use_semantic_search and SEMANTIC_SEARCH_AVAILABLE:
            try:
                vectorstore = self.vectorstore_manager.load_or_create(pdf_text, pdf_name)
                retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
                
                # Build system prompt
                system_prompt = """You are a helpful assistant that answers questions about a provided PDF document.
When answering, cite specific information from the PDF context.
If you reference content from the PDF, mention which page it came from if available.
Be concise and accurate in your responses."""
                
                # Create prompt template
                prompt = PromptTemplate(
                    input_variables=["context", "question"],
                    template=f"""{system_prompt}

Context:
{{context}}

Question: {{question}}

Answer:"""
                )
                
                # Build LangChain QA chain
                llm = ChatOpenAI(
                    openai_api_key=self.api_key,
                    model=self.model,
                    temperature=0.7
                )
                
                self.qa_chain = RetrievalQA.from_chain_type(
                    llm=llm,
                    chain_type="stuff",
                    retriever=retriever,
                    chain_type_kwargs={"prompt": prompt},
                    return_source_documents=True
                )
                
                # Run query
                result = self.qa_chain({"query": user_question})
                response = result["result"]
                
                # Extract page references from source documents
                page_refs = set()
                if "source_documents" in result:
                    for doc in result["source_documents"]:
                        pages = self._extract_page_references(doc.page_content)
                        page_refs.update(pages)
                
                # Also extract from response text
                response_pages = self._extract_page_references(response)
                page_refs.update(response_pages)
                
                return response, sorted(list(page_refs))
                
            except Exception as e:
                print(f"Semantic search error: {type(e).__name__}: {str(e)}")
                return self._query_fallback(user_question, pdf_text), []
        else:
            # Keyword fallback
            return self._query_fallback(user_question, pdf_text), []
    
    def _query_fallback(self, user_question: str, pdf_text: str) -> str:
        """
        Fallback query using keyword extraction (no FAISS).
        
        Args:
            user_question: User's question
            pdf_text: Full PDF text
            
        Returns:
            str: Response from OpenAI
        """
        # Extract keywords from question
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'should', 'could', 'may', 'might', 'must', 'can', 'to', 'of', 'in', 'on', 'at', 'by', 'for', 'with', 'from', 'as', 'if', 'what', 'which', 'who', 'when', 'where', 'why', 'how'}
        
        keywords = [
            w.lower().strip(string.punctuation)
            for w in user_question.split()
            if w.lower().strip(string.punctuation) not in stop_words and len(w) > 2
        ]
        
        # Score sections by keyword frequency
        sections = pdf_text.split("[PAGE")
        section_scores = []
        
        for section in sections:
            score = sum(section.lower().count(kw) for kw in keywords)
            section_scores.append((score, section))
        
        # Get top 10 sections
        top_sections = sorted(section_scores, key=lambda x: x[0], reverse=True)[:10]
        relevant_text = "\n\n".join([s[1] for s in top_sections if s[0] > 0])
        
        if not relevant_text:
            relevant_text = pdf_text[:15000]  # Fallback to first 15k chars
        
        # Query OpenAI
        system_prompt = """You are a helpful assistant that answers questions about a provided PDF document.
Be concise and accurate in your responses."""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Here is relevant PDF content:\n\n{relevant_text}\n\nQuestion: {user_question}"}
            ],
            temperature=0.7
        )
        
        return response.choices[0].message.content

        
        return relevant_text
