# Copilot Instructions for PDF Q&A Chat Application

This is a Streamlit-based PDF chat application that uses OpenAI's API to answer questions about uploaded PDFs with page references.

## Architecture Overview

### Core Components

1. **app.py** - Main Streamlit interface managing:
   - PDF upload and loading workflow
   - Chat interface with session state management
   - Configuration sidebar (API key, OCR toggle, history controls)
   - Message display with page reference citations

2. **src/pdf_processor.py** - PDF text extraction:
   - Extracts selectable text from PDFs using `pypdf`
   - Falls back to OCR using `pytesseract` for scanned PDFs
   - Adds `[PAGE N]` markers to track page context
   - Provides `extract_page_references()` to find relevant pages

3. **src/chat_engine.py** - OpenAI integration:
   - Builds context-aware prompts with full PDF text
   - Maintains conversation history for multi-turn chats
   - Extracts page number references from responses (regex pattern: "page \d+")
   - Uses gpt-4-turbo-preview by default (edit for gpt-3.5-turbo cost savings)

4. **src/history_manager.py** - Conversation persistence:
   - Saves conversations as JSON with timestamp and PDF name
   - Stores in `conversation_history/` directory
   - Provides list/load interface for Streamlit sidebar

5. **src/voice_interface.py** - Optional voice capabilities:
   - Speech-to-text using `speech_recognition` (Google API)
   - Text-to-speech using `pyttsx3` (offline)
   - Runs TTS in background thread to avoid UI blocking
   - Configurable speech rate and volume

6. **src/semantic_search.py** - Semantic search with FAISS:
   - Builds FAISS index from PDF pages using sentence embeddings
   - Finds semantically similar pages to user questions
   - Reduces token usage by sending only relevant context (~4 chunks with overlap instead of full PDF)
   - Uses all-MiniLM-L6-v2 model for fast embeddings
   - Token-based chunking: 2000 token chunks with 200 token overlap for better context preservation

## Data Flow

```
PDF Upload → pdf_processor extracts text with [PAGE N] markers
                ↓
PDF text + user question + history → ChatEngine formats for OpenAI
                ↓
OpenAI returns response with page refs → ExtractPageReferences()
                ↓
Streamlit displays response + citations → HistoryManager saves if requested
```

## Development Patterns

### Session State Management
- `st.session_state.messages` - List of {"role", "content", "page_refs"} dicts
- `st.session_state.pdf_text` - Full PDF text with page markers (persistent during session)
- `st.session_state.pdf_loaded` - Boolean flag controlling UI layout
- `st.session_state.selected_model` - Currently selected OpenAI model (defaults to gpt-4o-mini)

### Prompt Engineering
- System prompt emphasizes PDF citations and page references
- Context message includes full PDF text (keep PDFs < 100k tokens for cost efficiency)
- Conversation history passed to maintain context in multi-turn chats

### Error Handling
- OCR failures gracefully fallback to empty text
- API errors re-raise with descriptive messages
- Missing API key shows user-friendly error in chat

## Critical Workflows

### Loading a PDF
1. User uploads file → `PDFProcessor.extract_text()` called
2. Selectable text extracted; if low content and OCR enabled, fallback to `_ocr_page()`
3. Text combined with page markers via `_combine_text_with_markers()`
4. On success: update session state, clear old messages, show success message

### Asking a Question
1. Check API key present
2. Append user message to session state
3. Call `ChatEngine.query(question, pdf_text, history)` with full conversation
4. Extract page refs from response using regex
5. Append assistant response (with page_refs field) to session state

### Saving Conversation
1. User clicks "Save History"
2. `HistoryManager.save_conversation()` creates JSON with timestamp
3. Filename format: `chat_{pdf_name}_{YYYYMMDD_HHMMSS}.json`
4. Sorted by most recent (reverse=True)

## Key Files Reference

- [app.py](../../app.py) - Streamlit UI entry point; session state + sidebar configuration
- [src/pdf_processor.py](../../src/pdf_processor.py) - `extract_text()` with OCR fallback; page marker insertion
- [src/chat_engine.py](../../src/chat_engine.py) - OpenAI API calls; semantic search integration
- [src/semantic_search.py](../../src/semantic_search.py) - FAISS index building; semantic page retrieval
- [src/history_manager.py](../../src/history_manager.py) - JSON persistence for conversations
- [src/voice_interface.py](../../src/voice_interface.py) - Speech-to-text and text-to-speech
- [requirements.txt](../../requirements.txt) - Dependencies (includes faiss-cpu, sentence-transformers)

## Common Tasks

### Add Support for Different PDF Metadata
Modify `PDFProcessor.extract_text()` to return additional metadata:
- Page dimensions, rotation, or extraction confidence (from `pypdf`)
- OCR confidence scores (pytesseract)

### Improve Page Reference Accuracy
Current approach uses regex on response text. Better approach:
1. Store PDF text as list of page chunks (instead of single string)
2. Pass relevant chunks to OpenAI instead of full text
3. Return indices directly from semantic search

### Switch Model
In the Streamlit sidebar, select "gpt-4o-mini" (recommended default) or "gpt-3.5-turbo" for lower costs.
Model can also be changed programmatically when initializing ChatEngine:
```python
chat_engine = ChatEngine(api_key=api_key, model="gpt-3.5-turbo")
```

### Add New Model Options
To add a new model to the sidebar selector in `app.py`:
1. Add model name to the `st.selectbox()` list
2. ChatEngine automatically uses the selected model passed via `model` parameter
3. No changes needed to ChatEngine unless model has different parameters

### Enhance Voice Features
To improve voice capabilities:
- Add language selection for speech recognition
- Integrate with higher-quality TTS (ElevenLabs, Google Cloud Text-to-Speech)
- Add voice output to UI with audio player control
- Implement custom wake words for hands-free activation

### Add Multi-PDF Comparison
- Modify session state to track multiple PDFs
- Concatenate text from all PDFs with source markers: `[SOURCE: file.pdf, PAGE N]`
- Update ChatEngine prompt to reference specific sources

## Testing

No test suite currently. For validation:
1. Test with sample PDF (text-based): `streamlit run app.py`
2. Test with scanned PDF: Enable OCR toggle (requires Tesseract installed)
3. Test history: Save/load multiple conversations
4. Test voice: Enable voice interface, test microphone and speaker
5. Test edge cases: Empty PDFs, large PDFs (>100k tokens), API rate limits

## External Dependencies

- **OpenAI API**: Requires valid key and available credits
- **Tesseract**: Only needed if OCR enabled (install: `choco install tesseract` on Windows)
- **pdf2image**: Optional dependency for OCR (auto-imported only if needed)
- **PyAudio**: Required for microphone access (platform-specific installation)
