import pypdf
from PIL import Image
from io import BytesIO
import re

try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False

try:
    from pdf2image import convert_from_bytes
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False

class PDFProcessor:
    """Handles PDF text extraction with optional OCR support."""
    
    def __init__(self, use_ocr=False):
        self.use_ocr = use_ocr
    
    def extract_text(self, pdf_file):
        """
        Extract text from PDF file.
        
        Args:
            pdf_file: Streamlit uploaded file object
            
        Returns:
            tuple: (text, metadata) where metadata contains page count and extraction info
        """
        # Reset file pointer to beginning
        pdf_file.seek(0)
        pdf_bytes = pdf_file.read()
        pdf_file.seek(0)
        
        pdf_reader = pypdf.PdfReader(BytesIO(pdf_bytes))
        text_content = {}
        metadata = {
            "total_pages": len(pdf_reader.pages),
            "extraction_method": "text",
            "ocr_attempted": False
        }
        
        for page_num, page in enumerate(pdf_reader.pages):
            # Try to extract selectable text
            extracted_text = page.extract_text()
            
            # If text extraction yields little content and OCR is enabled, use OCR
            if (not extracted_text or len(extracted_text.strip()) < 50) and self.use_ocr:
                try:
                    extracted_text = self._ocr_page(pdf_bytes, page_num)
                    metadata["extraction_method"] = "ocr"
                    metadata["ocr_attempted"] = True
                except Exception as e:
                    print(f"OCR failed for page {page_num}: {e}")
                    extracted_text = extracted_text or ""
            
            text_content[page_num] = extracted_text
        
        # Combine text with page markers for reference tracking
        full_text = self._combine_text_with_markers(text_content)
        return full_text, metadata
    
    def _ocr_page(self, pdf_bytes, page_num):
        """Apply OCR to a PDF page using Tesseract."""
        if not PDF2IMAGE_AVAILABLE:
            raise ImportError("pdf2image not installed. Install: pip install pdf2image")
        if not PYTESSERACT_AVAILABLE:
            raise ImportError("pytesseract not installed. Install: pip install pytesseract")
        
        try:
            # Convert PDF page to images
            images = convert_from_bytes(pdf_bytes, first_page=page_num+1, last_page=page_num+1)
            
            if not images:
                print(f"No images extracted from page {page_num}")
                return ""
            
            # Run OCR on first image from this page
            image = images[0]
            text = pytesseract.image_to_string(image)
            
            if not text or len(text.strip()) < 10:
                print(f"OCR returned minimal text for page {page_num}")
            
            return text
        except Exception as e:
            print(f"OCR conversion failed for page {page_num}: {e}")
            raise
    
    def _combine_text_with_markers(self, text_content):
        """Combine text from all pages with page markers for reference tracking."""
        combined = []
        for page_num, text in text_content.items():
            combined.append(f"\n[PAGE {page_num + 1}]\n{text}\n")
        return "".join(combined)
    
    def extract_page_references(self, text_snippet, full_text):
        """
        Identify which pages a text snippet appears in.
        
        Args:
            text_snippet: The snippet to search for
            full_text: The full text with page markers
            
        Returns:
            list: Page numbers where snippet appears
        """
        pages = set()
        lines = full_text.split("\n")
        current_page = None
        
        for line in lines:
            if line.startswith("[PAGE"):
                # Extract page number
                match = re.search(r"\[PAGE (\d+)\]", line)
                if match:
                    current_page = int(match.group(1))
            
            # Search for snippet (case-insensitive)
            if text_snippet.lower() in line.lower() and current_page:
                pages.add(current_page)
        
        return sorted(list(pages))
    
    def split_into_pages(self, full_text):
        """
        Split full text into individual pages with markers.
        
        Args:
            full_text: Full text with [PAGE N] markers
            
        Returns:
            dict: {page_num: page_text} mapping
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
    
    def find_relevant_pages(self, question, full_text, max_pages=5):
        """
        Find pages most relevant to the question using keyword matching.
        
        Args:
            question: User's question
            full_text: Full PDF text with page markers
            max_pages: Maximum number of pages to return
            
        Returns:
            str: Relevant page text combined
        """
        pages = self.split_into_pages(full_text)
        
        # Extract keywords from question (simple approach)
        keywords = [word.lower() for word in question.split() if len(word) > 3]
        
        # Score pages by keyword matches
        page_scores = {}
        for page_num, content in pages.items():
            score = sum(content.lower().count(keyword) for keyword in keywords)
            page_scores[page_num] = score
        
        # Get top pages
        top_pages = sorted(page_scores.items(), key=lambda x: x[1], reverse=True)[:max_pages]
        top_page_nums = [p[0] for p in top_pages if p[1] > 0]
        
        # If no keyword matches, return first few pages as fallback
        if not top_page_nums:
            top_page_nums = sorted(pages.keys())[:max_pages]
        
        # Combine relevant pages
        relevant_text = "\n\n".join([pages[p] for p in sorted(top_page_nums)])
        return relevant_text
