# Windows Installation & Troubleshooting Guide

## Quick Start (No Semantic Search)

If you're getting PyTorch/DLL errors, use the minimal installation:

```bash
pip install -r requirements-minimal.txt
streamlit run app.py
```

This gives you a **fully functional app** with:
- ✅ PDF loading & text extraction
- ✅ OpenAI chat with page references
- ✅ Conversation history save/load
- ✅ Optional voice interface
- ⚠️ Simple text truncation (no semantic search)

## Fix PyTorch DLL Error (For Semantic Search)

If you want semantic search with FAISS, you need to resolve the PyTorch DLL loading issue:

### Option 1: Install Visual C++ Redistributables (Recommended)

1. Download Visual C++ Redistributable for Visual Studio 2022:
   - https://support.microsoft.com/en-us/help/2977003
   - Choose "Visual Studio 2022" version
   - Download the x64 version (match your Python architecture)

2. Install the .exe file

3. Reinstall PyTorch dependencies:
   ```bash
   pip uninstall torch sentence-transformers faiss-cpu -y
   pip install -r requirements.txt
   ```

### Option 2: Use CPU-Only PyTorch (Slower but Works)

```bash
pip uninstall torch -y
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install sentence-transformers faiss-cpu
```

### Option 3: Use Older Python Version

PyTorch sometimes has better support on Python 3.11 vs 3.13:

```bash
# Create new environment with Python 3.11
python -m venv venv311
venv311\Scripts\activate
pip install -r requirements.txt
```

## Check Your Python Version

```bash
python --version
```

## Verify Installation

```bash
# Test semantic search availability
python -c "from src.chat_engine import SEMANTIC_SEARCH_AVAILABLE; print('Semantic Search:', 'Available' if SEMANTIC_SEARCH_AVAILABLE else 'Unavailable')"
```

## Windows-Specific Issues

### "VCRUNTIME140.dll not found"
→ Install Visual C++ Redistributables (see Option 1 above)

### "torch not installed properly"
→ Try the CPU-only PyTorch version (Option 2)

### "Out of memory errors"
→ Reduce chunk size in `src/chat_engine.py`:
```python
self.semantic_search = SemanticSearch(
    chunk_size=1000,  # Lower from 2000
    chunk_overlap=100  # Lower from 200
)
```

## Features Comparison

| Feature | Minimal Install | Full Install |
|---------|-----------------|--------------|
| PDF Loading | ✅ | ✅ |
| Text Extraction | ✅ | ✅ |
| OCR (Tesseract) | ✅ | ✅ |
| OpenAI Chat | ✅ | ✅ |
| Page References | ✅ | ✅ |
| Voice Interface | ✅ | ✅ |
| Semantic Search | ⚠️ Simple | ✅ FAISS |
| Conversation History | ✅ | ✅ |

## Recommended Setup for Windows

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate

# 2. Upgrade pip
python -m pip install --upgrade pip

# 3. Install minimal (safest)
pip install -r requirements-minimal.txt

# 4. Run app
streamlit run app.py

# 5. (Optional) Later try semantic search if Visual C++ installed
pip install -r requirements.txt
```

## Need More Help?

If you're still having issues:
1. Check the error message in detail
2. Try the minimal installation first
3. Gradually add optional dependencies
4. Check Python version compatibility (3.11 is safest)

The app is fully functional without semantic search - it just uses simple text truncation instead of smart chunk retrieval!
