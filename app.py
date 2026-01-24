import streamlit as st
import os
from src.pdf_processor import PDFProcessor
from src.chat_engine import ChatEngine
from src.history_manager import HistoryManager

# Optional voice interface - graceful fallback if not installed
try:
    from src.voice_interface import VoiceInterface
    VOICE_AVAILABLE = True
except ImportError:
    VOICE_AVAILABLE = False

# Check if semantic search is available
from src.chat_engine import SEMANTIC_SEARCH_AVAILABLE

st.set_page_config(page_title="PDF Q&A Chat", layout="wide")

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pdf_loaded" not in st.session_state:
    st.session_state.pdf_loaded = False
if "pdf_text" not in st.session_state:
    st.session_state.pdf_text = ""
if "current_pdf" not in st.session_state:
    st.session_state.current_pdf = None
if "selected_model" not in st.session_state:
    st.session_state.selected_model = "gpt-4o-mini"
if "search_method" not in st.session_state:
    st.session_state.search_method = "Keyword" if not SEMANTIC_SEARCH_AVAILABLE else "Semantic"

st.title("📄 PDF Q&A Chat")

# Show warnings for missing optional features
if not VOICE_AVAILABLE:
    st.warning("💡 Voice disabled - missing dependencies (install: `pip install SpeechRecognition pyttsx3 pyaudio`)")

if not SEMANTIC_SEARCH_AVAILABLE:
    st.info("🔍 **Search Mode: Keyword-Based**\n\nSemantic search unavailable (PyTorch DLL issue). Using intelligent keyword matching instead, which still works well for most queries.\n\n**To enable semantic search:**\n1. Install Visual C++ Redistributables: https://support.microsoft.com/en-us/help/2977003\n2. Reinstall: `pip install -r requirements.txt`")

# Sidebar for configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    api_key = st.text_input("OpenAI API Key", type="password", help="Enter your OpenAI API key")
    
    model = st.selectbox(
        "Select Model",
        ["gpt-4o-mini", "gpt-4-turbo-preview", "gpt-3.5-turbo"],
        help="gpt-4o-mini: Fast & affordable (recommended)\ngpt-4-turbo: More capable\ngpt-3.5-turbo: Cheapest"
    )
    st.session_state.selected_model = model
    
    search_options = ["Keyword", "Semantic"] if SEMANTIC_SEARCH_AVAILABLE else ["Keyword"]
    search_method = st.radio(
        "Search Method",
        search_options,
        help="Keyword: Fast, always works\nSemantic: More accurate but slower (CPU intensive)",
        horizontal=True
    )
    st.session_state.search_method = search_method
    
    st.divider()
    st.subheader("🎤 Voice Settings")
    enable_voice = st.checkbox("Enable Voice Interface", value=False, help="Use microphone to ask questions and hear responses")
    voice_speed = st.slider("Speech Speed", 50, 300, 150, help="Lower = slower, Higher = faster") if enable_voice else 150
    voice_volume = st.slider("Voice Volume", 0.0, 1.0, 0.9, help="Volume level for speech output") if enable_voice else 0.9
    
    if enable_voice and not VOICE_AVAILABLE:
        st.warning("⚠️ Voice not available. Install: `pip install SpeechRecognition pyttsx3 pyaudio`")
        enable_voice = False
    
    st.divider()
    st.subheader("📂 Load PDF")
    
    uploaded_file = st.file_uploader("Choose a PDF file", type=["pdf"])
    use_ocr = st.checkbox("Use OCR for scanned PDFs", value=False, help="Enable OCR if PDF contains scanned images")
    
    if uploaded_file is not None:
        if st.button("Load PDF", type="primary"):
            with st.spinner("Processing PDF..."):
                processor = PDFProcessor(use_ocr=use_ocr)
                try:
                    text, metadata = processor.extract_text(uploaded_file)
                    st.session_state.pdf_text = text
                    st.session_state.pdf_loaded = True
                    st.session_state.current_pdf = uploaded_file.name
                    st.session_state.messages = []
                    
                    # Show detailed status
                    status_msg = f"✅ PDF loaded! ({len(text)} characters, {metadata['total_pages']} pages)"
                    if use_ocr:
                        status_msg += f"\n📖 Extraction: {metadata.get('extraction_method', 'text').upper()}"
                    st.success(status_msg)
                    st.info("📚 Building semantic index for faster searches...")
                except Exception as e:
                    st.error(f"Error processing PDF: {str(e)}")
                    if use_ocr:
                        st.info("💡 OCR troubleshooting:\n- Tesseract installed? Run: `choco install tesseract`\n- pdf2image installed? Run: `pip install pdf2image`")
    
    st.divider()
    st.subheader("💾 Conversation History")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Save History"):
            if st.session_state.messages:
                history_manager = HistoryManager()
                filename = history_manager.save_conversation(
                    st.session_state.messages,
                    st.session_state.current_pdf
                )
                st.success(f"Saved to {filename}")
            else:
                st.warning("No messages to save")
    
    with col2:
        if st.button("Load History"):
            history_manager = HistoryManager()
            files = history_manager.list_conversations()
            if files:
                selected_file = st.selectbox("Select history file", files)
                messages = history_manager.load_conversation(selected_file)
                st.session_state.messages = messages
                st.success("History loaded")

# Main chat interface
if st.session_state.pdf_loaded:
    st.write(f"**Current PDF:** {st.session_state.current_pdf}")
    
    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "page_refs" in message and message["page_refs"]:
                st.caption(f"📖 References: {', '.join([f'Page {p}' for p in message['page_refs']])}")
    
    # Chat input
    if prompt := st.chat_input("Ask a question about the PDF..."):
        if not api_key:
            st.error("Please enter your OpenAI API key in the sidebar")
        else:
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    chat_engine = ChatEngine(api_key=api_key, model=st.session_state.selected_model, use_semantic_search=(st.session_state.search_method == "Semantic"))
                    response, page_refs = chat_engine.query(
                        prompt,
                        st.session_state.pdf_text,
                        st.session_state.messages[:-1],
                        pdf_name=st.session_state.current_pdf
                    )
                    
                    st.markdown(response)
                    if page_refs:
                        st.caption(f"📖 References: {', '.join([f'Page {p}' for p in page_refs])}")
                    
                    # Text-to-speech if enabled
                    if enable_voice:
                        try:
                            voice = VoiceInterface()
                            voice.set_voice_speed(voice_speed)
                            voice.set_voice_volume(voice_volume)
                            voice.speak_text(response)
                            st.info("🔊 Playing audio response...")
                        except Exception as e:
                            st.warning(f"Voice playback error: {str(e)}")
                    
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response,
                        "page_refs": page_refs
                    })
    
    # Voice input button
    if enable_voice and st.button("🎤 Speak Question", use_container_width=True):
        try:
            with st.spinner("Listening..."):
                voice = VoiceInterface()
                voice.set_voice_speed(voice_speed)
                voice.set_voice_volume(voice_volume)
                prompt = voice.listen_to_speech(timeout=10)
            
            if prompt:
                st.success(f"Heard: *{prompt}*")
                # Process the voice input as a regular question
                if not api_key:
                    st.error("Please enter your OpenAI API key in the sidebar")
                else:
                    st.session_state.messages.append({"role": "user", "content": prompt})
                    with st.chat_message("user"):
                        st.markdown(prompt)
                    
                    with st.chat_message("assistant"):
                        with st.spinner("Thinking..."):
                            chat_engine = ChatEngine(api_key=api_key, model=st.session_state.selected_model, use_semantic_search=(st.session_state.search_method == "Semantic"))
                            response, page_refs = chat_engine.query(
                                prompt,
                                st.session_state.pdf_text,
                                st.session_state.messages[:-1],
                                pdf_name=st.session_state.current_pdf
                            )
                            
                            st.markdown(response)
                            if page_refs:
                                st.caption(f"📖 References: {', '.join([f'Page {p}' for p in page_refs])}")
                            
                            # Play response
                            try:
                                voice = VoiceInterface()
                                voice.set_voice_speed(voice_speed)
                                voice.set_voice_volume(voice_volume)
                                voice.speak_text(response)
                                st.info("🔊 Playing audio response...")
                            except Exception as e:
                                st.warning(f"Voice playback error: {str(e)}")
                            
                            st.session_state.messages.append({
                                "role": "assistant",
                                "content": response,
                                "page_refs": page_refs
                            })
            else:
                st.warning("No speech detected. Please try again.")
        except Exception as e:
            st.error(f"Voice input error: {str(e)}")
else:
    st.info("👈 Upload a PDF file in the sidebar to get started!")
