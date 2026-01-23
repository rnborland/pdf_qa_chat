# PDF Q&A Chat Application

A Streamlit-powered application that lets you chat with PDFs to understand their contents without reading them end-to-end.

## Features

- 📄 **PDF Upload & Processing** - Upload PDFs with text extraction
- 🤖 **AI-Powered Chat** - Ask questions about PDF content using OpenAI
- 🔍 **OCR Support** - Extract text from scanned PDFs using Tesseract
- 📖 **Page References** - Responses include references to specific pages
- 💾 **History Management** - Save and load conversation histories
- 🎤 **Optional Voice Interface** - Ask questions by voice and hear responses read aloud
- � **Semantic Search** - FAISS-powered semantic search to find relevant pages efficiently
- �📝 **One PDF at a Time** - Load a new PDF or continue with the same one

## Setup

### Prerequisites
- Python 3.8+
- OpenAI API key
- Tesseract OCR (for scanned PDF support) - [Install Guide](https://github.com/UB-Mannheim/tesseract/wiki)

### Installation

1. Clone the repository:
```bash
git clone <repo-url>
cd pdf_q_and_a
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

### Running the Application

```bash
streamlit run app.py
```

The application will open in your browser at `http://localhost:8501`

## Usage

1. **Load OpenAI API Key**: Enter your OpenAI API key in the sidebar (type "password" field)
2. **Select Model**: Choose from available models:
   - **gpt-4o-mini** (recommended) - Fast, affordable, and capable
   - **gpt-4-turbo-preview** - More powerful but slower and pricier
   - **gpt-3.5-turbo** - Cheapest option
3. **Enable Voice** (optional): Toggle "Enable Voice Interface" to use microphone and speaker
   - Adjust speech speed and volume sliders
4. **Upload PDF**: Choose a PDF file and click "Load PDF"
5. **Enable OCR** (optional): Check the OCR checkbox if your PDF contains scanned images
6. **Ask Questions**: 
   - Type questions in the chat input, OR
   - Click "🎤 Speak Question" button to ask by voice (if voice enabled)
7. **Listen to Responses**: Responses are automatically read aloud if voice is enabled
8. **Save History**: Save conversation history using the "Save History" button
9. **Load History**: Load previous conversations using the "Load History" dropdown

## Use Cases & Examples

### Financial Analysis
Extract and analyze financial data from lengthy documents:
```
Question: "Give me an estimate of next year's earnings by extrapolating the last 3 years of earnings"

Data Extracted (Tesla 10-K):
- 2022 Earnings: $78,049M
- 2023 Earnings: $76,201M  
- 2024 Earnings: $72,327M

Analysis Performed:
- Calculated CAGR: -3.74%
- 2025 Projection: ~$69.7 billion
- Included step-by-step mathematical breakdown
```

### Strategic Analysis
Synthesize complex business decisions from PDF content:
```
Question: "What are the pros and cons of Tesla spinning off its services business from automotive?"

Response Includes:
- 6 Pros (focused management, increased valuation, better resource allocation, etc.)
- 6 Cons (loss of synergies, brand dilution, initial costs, etc.)
- Strategic context and timing considerations
- Balanced conclusion
```

### Demonstrates
- ✅ Quantitative analysis on extracted data
- ✅ Qualitative reasoning and strategic thinking
- ✅ Multi-factor analysis with trade-off evaluation
- ✅ Professional-grade research assistance

Perfect for:
- **Investment professionals** - Analyze company strategies & financial projections
- **Business students** - Study case studies & strategic scenarios
- **Analysts** - Extract insights from lengthy reports
- **Researchers** - Synthesize information across documents



```
pdf_q_and_a/
├── app.py                 # Main Streamlit application
├── requirements.txt       # Python dependencies
├── src/
│   ├── pdf_processor.py   # PDF text extraction and OCR
│   ├── chat_engine.py     # OpenAI integration and querying
│   ├── history_manager.py # Conversation history management
│   └── voice_interface.py # Speech-to-text and text-to-speech
└── conversation_history/  # Saved conversation files (auto-created)
```

## Configuration

### Semantic Search Settings
The semantic search uses the following configuration for optimal detail and efficiency:
- **Chunk Size**: 2000 tokens per chunk - provides sufficient context for detailed answers
- **Chunk Overlap**: 200 tokens - ensures continuity between chunks
- **K (chunks retrieved)**: 4 - retrieves 4 most relevant chunks from FAISS index
- **Total context**: ~8000 tokens (4 chunks × 2000 - overlaps) sent to OpenAI

This configuration ensures:
- Sufficient detail for quality answers
- Overlap maintains context across chunk boundaries
- Token efficiency (vs. sending entire PDF)
- Fast retrieval with semantic matching

### Voice Settings
The app includes optional voice capabilities:
- **Enable Voice Interface**: Toggle to activate microphone/speaker support
- **Speech Speed**: 50 (slow) to 300 (fast), default 150
- **Voice Volume**: 0-1, default 0.9

When enabled:
- Click **"🎤 Speak Question"** button to ask questions by voice
- Responses are automatically read aloud
- Works with any OpenAI model

### Semantic Search (Optional)
**Semantic search is an optional feature** that improves answer quality by finding contextually relevant content:

**What it does:**
- Uses AI embeddings to find semantically similar content (meaning-based, not just keyword matching)
- Reduces hallucinations by sending only relevant PDF sections to OpenAI
- More intelligent context retrieval compared to simple text truncation

**Current behavior:**
- If enabled: Uses FAISS semantic search to find top 4 most relevant chunks
- If not available: Falls back to keyword-based search (works well, no installation needed)
- The app works fine with either approach

**To enable semantic search:**
1. Install Visual C++ Redistributable (Windows): [Download here](https://support.microsoft.com/en-us/help/2977003/the-latest-supported-visual-c-downloads)
   - Choose the version matching your Python installation (x86 or x64)
   - See `WINDOWS_INSTALL.md` for detailed instructions
2. Restart your Streamlit app
3. The semantic search warning will disappear and FAISS will be active

**Do I need it?**
- No, the app works great with keyword fallback
- Install it if you want optimal answer quality and have the 5 minutes to spare
- The keyword approach is already quite effective for most PDFs

### Model Selection
Choose based on your needs:
- **gpt-4o-mini**: Best balance of speed, cost, and capability (recommended for most users)
- **gpt-4-turbo-preview**: Most capable but higher latency and cost
- **gpt-3.5-turbo**: Lowest cost but less capable

### Environment Variables (Optional)
Create a `.env` file to store your API key:
```
OPENAI_API_KEY=your_api_key_here
```

## Troubleshooting

**Voice feature not working:**
- Ensure microphone is connected and working
- Check that you have internet (Google Speech API requires it)
- Windows: Install PyAudio via `pip install pipwin` then `pipwin install pyaudio`
- Mac: `brew install portaudio` then `pip install pyaudio`
- Linux: `sudo apt-get install portaudio19-dev` then `pip install pyaudio`

**Microphone permission errors:**
- Grant microphone permissions to your browser/terminal
- Try running with admin/sudo privileges if permission denied

**OCR not working:**
- Install Tesseract: `choco install tesseract` (Windows) or `brew install tesseract` (Mac)
- Install pdf2image: `pip install pdf2image`

**OpenAI API errors:**
- Verify your API key is correct and has available credits
- Check your usage limits at https://platform.openai.com/account/billing/overview

**PDF extraction issues:**
- For scanned PDFs, enable OCR
- For modern PDFs with selectable text, leave OCR disabled for faster processing

## Notes

- The application processes one PDF at a time
- Conversation history is stored in JSON format
- Page references are extracted from both the AI response and PDF metadata
- Large PDFs may take longer to process
