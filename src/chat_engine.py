from openai import OpenAI
import re

try:
    from src.semantic_search import SemanticSearch
    SEMANTIC_SEARCH_AVAILABLE = True
except ImportError:
    SEMANTIC_SEARCH_AVAILABLE = False

class ChatEngine:
    """Handles chat interactions with OpenAI using PDF context."""
    
    def __init__(self, api_key, model="gpt-4o-mini"):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.semantic_search = None
    
    def query(self, user_question, pdf_text, conversation_history=None):
        """
        Query the OpenAI API with context from the PDF.
        
        Args:
            user_question: The user's question
            pdf_text: The full extracted PDF text with page markers
            conversation_history: Previous messages for context
            
        Returns:
            tuple: (response_text, page_references)
        """
        if conversation_history is None:
            conversation_history = []
        
        # Build FAISS index if not already built
        if self.semantic_search is None and SEMANTIC_SEARCH_AVAILABLE:
            try:
                # Create with 2000 token chunks and 200 token overlap
                self.semantic_search = SemanticSearch(
                    chunk_size=2000,
                    chunk_overlap=200
                )
                self.semantic_search.build_index(pdf_text)
            except Exception as e:
                print(f"Semantic search failed, falling back to simple truncation: {e}")
        
        # Get relevant context using semantic search with k=4
        if self.semantic_search is not None:
            try:
                relevant_context = self.semantic_search.get_relevant_context(user_question, k=4)
            except Exception as e:
                print(f"Semantic search query failed: {e}, using full text")
                relevant_context = pdf_text[:50000]  # Limit to first 50k chars
        else:
            # Fallback: use simple chunking
            relevant_context = pdf_text[:50000]
        
        # Build system prompt
        system_prompt = """You are a helpful assistant that answers questions about a provided PDF document.
When answering, try to cite specific information from the PDF.
If you reference content from the PDF, mention which page it came from.
Be concise and accurate in your responses."""
        
        # Build context message
        context_message = f"""Here is the relevant PDF content to reference:

{relevant_context}

Please answer questions based on this content and provide page references when relevant."""
        
        # Build messages for API call
        messages = [
            {"role": "user", "content": context_message}
        ]
        
        # Add conversation history
        for msg in conversation_history:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        # Add current question
        messages.append({
            "role": "user",
            "content": user_question
        })
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=2000
            )
            
            answer = response.choices[0].message.content
            page_refs = self._extract_page_references(answer)
            
            return answer, page_refs
        
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")
    
    def _extract_page_references(self, text):
        """Extract page numbers mentioned in the response."""
        pattern = r"[Pp]age\s+(\d+)"
        matches = re.findall(pattern, text)
        return list(set(int(m) for m in matches))
