from openai import OpenAI
import re

try:
    from src.semantic_search import SemanticSearch
    SEMANTIC_SEARCH_AVAILABLE = True
except (ImportError, OSError) as e:
    # Semantic search failed to load (missing dependencies or DLL errors)
    SEMANTIC_SEARCH_AVAILABLE = False
    print(f"Warning: Semantic search unavailable - {type(e).__name__}. Using simple text truncation instead.")

class ChatEngine:
    """Handles chat interactions with OpenAI using PDF context."""
    
    def __init__(self, api_key, model="gpt-4o-mini", use_semantic_search=True):
        self.client = OpenAI(api_key=api_key)
        self.api_key = api_key
        self.model = model
        self.semantic_search = None
        self.use_semantic_search = use_semantic_search
    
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
        if self.use_semantic_search and self.semantic_search is None and SEMANTIC_SEARCH_AVAILABLE:
            try:
                # Create with 2000 token chunks and 200 token overlap
                self.semantic_search = SemanticSearch(
                    api_key=self.api_key,
                    chunk_size=2000,
                    chunk_overlap=200
                )
                self.semantic_search.build_index(pdf_text)
            except Exception as e:
                print(f"Semantic search failed, falling back to keyword search: {e}")
        
        # Get relevant context using semantic search with k=4
        if self.semantic_search is not None:
            try:
                relevant_context = self.semantic_search.get_relevant_context(user_question, k=4)
            except Exception as e:
                print(f"Semantic search query failed: {type(e).__name__}: {str(e)}")
                import traceback
                traceback.print_exc()
                print("Using keyword fallback instead")
                relevant_context = self._extract_relevant_text_fallback(user_question, pdf_text)
        else:
            # Fallback: use keyword-based text extraction
            relevant_context = self._extract_relevant_text_fallback(user_question, pdf_text)
        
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
    
    def _extract_relevant_text_fallback(self, question, pdf_text, max_chars=15000):
        """
        Fallback method when semantic search unavailable.
        Uses keyword matching to find relevant sections intelligently.
        
        Args:
            question: User question
            pdf_text: Full PDF text
            max_chars: Maximum characters to return
            
        Returns:
            str: Relevant text sections
        """
        # Extract keywords from question (length > 3, excluding common words)
        stopwords = {'that', 'this', 'with', 'from', 'what', 'when', 'which', 'where', 'your'}
        keywords = [
            word.lower() for word in question.split() 
            if len(word) > 3 and word.lower() not in stopwords
        ]
        
        if not keywords:
            # If no good keywords, return first section with page markers
            return pdf_text[:max_chars]
        
        # Split by page markers to get sections
        sections = pdf_text.split("[PAGE")
        scored_sections = []
        
        for section in sections:
            # Count keyword matches in this section (case-insensitive)
            score = sum(section.lower().count(kw) for kw in keywords)
            if score > 0:
                # Reconstruct page marker if not the first section
                if section != sections[0]:
                    section = "[PAGE" + section
                scored_sections.append((score, section))
        
        # Sort by relevance score
        scored_sections.sort(reverse=True)
        
        # Combine top sections until we hit char limit
        relevant_text = ""
        for score, section in scored_sections[:10]:  # Top 10 sections max
            if len(relevant_text) + len(section) < max_chars:
                relevant_text += "\n\n" + section
            else:
                # Add partial section if it fits
                remaining = max_chars - len(relevant_text)
                if remaining > 500:
                    relevant_text += section[:remaining]
                break
        
        # If we found nothing relevant, return beginning of PDF
        if not relevant_text or len(relevant_text) < 500:
            relevant_text = pdf_text[:max_chars]
        
        return relevant_text
