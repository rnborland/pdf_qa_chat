import json
import os
from datetime import datetime

class HistoryManager:
    """Manages saving and loading conversation history."""
    
    def __init__(self, history_dir="conversation_history"):
        self.history_dir = history_dir
        os.makedirs(history_dir, exist_ok=True)
    
    def save_conversation(self, messages, pdf_name=None):
        """
        Save conversation history to a JSON file.
        
        Args:
            messages: List of message dictionaries
            pdf_name: Name of the PDF being discussed
            
        Returns:
            str: Filename where conversation was saved
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        pdf_identifier = pdf_name.replace(".pdf", "").replace(" ", "_")[:20] if pdf_name else "unknown"
        filename = f"chat_{pdf_identifier}_{timestamp}.json"
        filepath = os.path.join(self.history_dir, filename)
        
        data = {
            "timestamp": datetime.now().isoformat(),
            "pdf_name": pdf_name,
            "messages": messages
        }
        
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)
        
        return filename
    
    def load_conversation(self, filename):
        """
        Load conversation history from a JSON file.
        
        Args:
            filename: Name of the file to load
            
        Returns:
            list: Messages from the conversation
        """
        filepath = os.path.join(self.history_dir, filename)
        
        with open(filepath, "r") as f:
            data = json.load(f)
        
        return data.get("messages", [])
    
    def list_conversations(self):
        """
        List all saved conversations.
        
        Returns:
            list: Filenames of conversation history files
        """
        files = [f for f in os.listdir(self.history_dir) if f.endswith(".json")]
        return sorted(files, reverse=True)  # Most recent first
