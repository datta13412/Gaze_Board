"""
Next-word prediction module converted from NextWordPrediction.ipynb.
Uses ONNX Runtime for fast inference.
"""
import os
import time
from typing import List, Optional
import numpy as np
from transformers import GPT2Tokenizer
import onnxruntime as ort

class NextWordPredictor:
    """Fast next-word prediction using ONNX Runtime."""
    
    def __init__(self, model_path: str = "backend/models/gpt2-int8.onnx"):
        self.model_path = model_path
        self.tokenizer = None
        self.session = None
        self._load_model()
    
    def _load_model(self):
        """Load the ONNX model and tokenizer."""
        try:
            # Load tokenizer
            self.tokenizer = GPT2Tokenizer.from_pretrained("gpt2")
            self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # Load ONNX model
            if os.path.exists(self.model_path):
                self.session = ort.InferenceSession(
                    self.model_path,
                    providers=['CPUExecutionProvider']
                )
                print(f"Loaded ONNX model from {self.model_path}")
            else:
                print(f"ONNX model not found at {self.model_path}, using fallback")
                self._create_fallback_model()
                
        except Exception as e:
            print(f"Error loading model: {e}")
            self._create_fallback_model()
    
    def _create_fallback_model(self):
        """Create a fallback model using transformers directly."""
        try:
            from transformers import GPT2LMHeadModel
            import torch
            
            print("Loading fallback PyTorch model...")
            self.fallback_model = GPT2LMHeadModel.from_pretrained("gpt2")
            self.fallback_model.eval()
            self.fallback_device = "cuda" if torch.cuda.is_available() else "cpu"
            self.fallback_model.to(self.fallback_device)
            print(f"Fallback model loaded on {self.fallback_device}")
            
        except Exception as e:
            print(f"Failed to load fallback model: {e}")
            self.fallback_model = None
    
    def suggest(self, text: str, top_k: int = 5) -> List[str]:
        """
        Get top-k next word suggestions for the given text.
        
        Args:
            text: Input text context
            top_k: Number of suggestions to return
            
        Returns:
            List of suggested words
        """
        if not text.strip():
            return []
        
        start_time = time.time()
        
        try:
            if self.session is not None:
                # Use ONNX model
                predictions = self._predict_onnx(text, top_k)
            elif self.fallback_model is not None:
                # Use PyTorch fallback
                predictions = self._predict_pytorch(text, top_k)
            else:
                # Return empty if no model available
                predictions = []
            
            inference_time = (time.time() - start_time) * 1000  # Convert to ms
            print(f"Next-word prediction took {inference_time:.1f}ms")
            
            return predictions
            
        except Exception as e:
            print(f"Prediction error: {e}")
            return []
    
    def _predict_onnx(self, text: str, top_k: int) -> List[str]:
        """Predict using ONNX model."""
        # Tokenize input
        input_ids = self.tokenizer.encode(text, return_tensors="np")
        
        # Run inference
        outputs = self.session.run(
            ["logits"],
            {"input_ids": input_ids}
        )
        logits = outputs[0]
        
        # Get last token logits
        next_token_logits = logits[0, -1, :]
        
        # Get top-k predictions
        top_k_indices = np.argsort(next_token_logits)[-top_k:][::-1]
        predictions = []
        
        for idx in top_k_indices:
            token = self.tokenizer.decode([idx])
            # Clean up token (remove special characters)
            clean_token = token.strip()
            if clean_token and clean_token not in predictions:
                predictions.append(clean_token)
        
        return predictions[:top_k]
    
    def _predict_pytorch(self, text: str, top_k: int) -> List[str]:
        """Predict using PyTorch fallback model."""
        import torch
        
        # Tokenize input
        input_ids = self.tokenizer.encode(text, return_tensors="pt").to(self.fallback_device)
        
        # Get model output
        with torch.no_grad():
            outputs = self.fallback_model(input_ids)
            logits = outputs.logits
        
        # Take the logits of the last token
        next_token_logits = logits[:, -1, :]
        
        # Get top-k predictions
        probs = torch.softmax(next_token_logits, dim=-1)
        top_k_probs, top_k_ids = torch.topk(probs, k=top_k)
        
        predictions = []
        for token_id in top_k_ids[0]:
            token = self.tokenizer.decode(token_id)
            clean_token = token.strip()
            if clean_token and clean_token not in predictions:
                predictions.append(clean_token)
        
        return predictions[:top_k]

# Global predictor instance
next_word_predictor = NextWordPredictor()
