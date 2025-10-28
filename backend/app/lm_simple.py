"""
Next-word prediction module with real GPT-2 implementation and fallback.
"""
import time
from typing import List

# Try to import real dependencies, fallback to mock if not available
try:
    import torch
    from transformers import GPT2LMHeadModel, GPT2Tokenizer
    REAL_MODEL_AVAILABLE = True
    print("Real GPT-2 dependencies available")
except ImportError as e:
    REAL_MODEL_AVAILABLE = False
    print(f"Real model dependencies not available: {e}")

class NextWordPredictor:
    """Next-word predictor with real GPT-2 and fallback."""
    
    def __init__(self):
        self.model_loaded = False
        self.session = None
        self.fallback_model = None
        self.device = None
        self.tokenizer = None
        self.model = None
        
        if REAL_MODEL_AVAILABLE:
            self._load_real_model()
        else:
            print("Using fallback predictor")
    
    def _load_real_model(self):
        """Load the real GPT-2 model and tokenizer."""
        try:
            print("Loading GPT-2 model...")
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            print(f"Using device: {self.device}")
            
            # Load model and tokenizer (from your notebook)
            model_name = "gpt2"
            self.model = GPT2LMHeadModel.from_pretrained(model_name).to(self.device)
            self.tokenizer = GPT2Tokenizer.from_pretrained(model_name)
            
            # Set pad token
            self.model.config.pad_token_id = self.model.config.eos_token_id
            self.model.eval()
            
            self.model_loaded = True
            print("GPT-2 model loaded successfully!")
            
        except Exception as e:
            print(f"Error loading GPT-2 model: {e}")
            self.model_loaded = False
    
    def suggest(self, text: str, top_k: int = 5) -> List[str]:
        """
        Get next word suggestions using real GPT-2 or fallback.
        
        Args:
            text: Input text context
            top_k: Number of suggestions to return
            
        Returns:
            List of suggested words
        """
        if not text.strip():
            return []
        
        start_time = time.time()
        
        if self.model_loaded and REAL_MODEL_AVAILABLE:
            # Use real GPT-2 model (from your notebook)
            try:
                # Tokenize input
                input_ids = self.tokenizer.encode(text, return_tensors="pt").to(self.device)
                
                # Get model output (exact code from your notebook)
                with torch.no_grad():
                    logits = self.model(input_ids).logits[:, -1, :]
                    probs = torch.softmax(logits, dim=-1)
                    top_k_probs, top_k_ids = torch.topk(probs, k=top_k)
                    predictions = [self.tokenizer.decode(i) for i in top_k_ids[0]]
                
                # Clean up predictions
                clean_predictions = []
                for pred in predictions:
                    clean_pred = pred.strip()
                    if clean_pred and clean_pred not in clean_predictions:
                        clean_predictions.append(clean_pred)
                
                inference_time = (time.time() - start_time) * 1000
                print(f"GPT-2 next-word prediction took {inference_time:.1f}ms")
                
                return clean_predictions[:top_k]
                
            except Exception as e:
                print(f"Real model prediction error: {e}")
                return self._fallback_suggest(text, top_k)
        else:
            # Use fallback
            return self._fallback_suggest(text, top_k)
    
    def _fallback_suggest(self, text: str, top_k: int) -> List[str]:
        """Fallback suggestions when real model is not available."""
        # Context-aware fallback suggestions
        text_lower = text.lower().strip()
        
        # Common word patterns
        if text_lower.endswith("the"):
            suggestions = ["cat", "dog", "house", "car", "book"]
        elif text_lower.endswith("i"):
            suggestions = ["am", "will", "can", "have", "think"]
        elif text_lower.endswith("you"):
            suggestions = ["are", "can", "will", "should", "have"]
        elif text_lower.endswith("hello"):
            suggestions = ["world", "there", "everyone", "friend", "how"]
        elif text_lower.endswith("how"):
            suggestions = ["are", "is", "do", "can", "will"]
        else:
            suggestions = ["the", "and", "to", "of", "a", "in", "is", "it", "you", "that"]
        
        inference_time = (time.time() - time.time()) * 1000  # ~0ms
        print(f"Fallback next-word prediction took {inference_time:.1f}ms")
        
        return suggestions[:top_k]

# Global predictor instance
next_word_predictor = NextWordPredictor()
