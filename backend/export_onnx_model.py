"""
Script to export GPT-2 to ONNX format for faster inference.
Run this to create the ONNX model file.
"""
import os
import torch
from transformers import GPT2LMHeadModel, GPT2Tokenizer
import onnx
from onnxruntime.quantization import quantize_dynamic, QuantType

def export_gpt2_to_onnx():
    """Export GPT-2 model to ONNX format."""
    
    print("Loading GPT-2 model...")
    model_name = "gpt2"
    model = GPT2LMHeadModel.from_pretrained(model_name)
    tokenizer = GPT2Tokenizer.from_pretrained(model_name)
    
    # Set pad token
    model.config.pad_token_id = model.config.eos_token_id
    model.eval()
    
    # Create dummy input
    dummy_input = torch.randint(0, tokenizer.vocab_size, (1, 10))
    
    # Export to ONNX
    onnx_path = "backend/models/gpt2.onnx"
    os.makedirs(os.path.dirname(onnx_path), exist_ok=True)
    
    print(f"Exporting to {onnx_path}...")
    torch.onnx.export(
        model,
        dummy_input,
        onnx_path,
        export_params=True,
        opset_version=11,
        do_constant_folding=True,
        input_names=['input_ids'],
        output_names=['logits'],
        dynamic_axes={
            'input_ids': {0: 'batch_size', 1: 'sequence'},
            'logits': {0: 'batch_size', 1: 'sequence'}
        }
    )
    
    print("ONNX export completed!")
    
    # Quantize to int8
    quantized_path = "backend/models/gpt2-int8.onnx"
    print(f"Quantizing to {quantized_path}...")
    
    quantize_dynamic(
        onnx_path,
        quantized_path,
        weight_type=QuantType.QUInt8
    )
    
    print("Quantization completed!")
    print(f"Original model: {onnx_path}")
    print(f"Quantized model: {quantized_path}")
    
    # Test the quantized model
    print("Testing quantized model...")
    import onnxruntime as ort
    
    session = ort.InferenceSession(quantized_path)
    test_input = {"input_ids": dummy_input.numpy()}
    outputs = session.run(["logits"], test_input)
    
    print("Model test successful!")
    return quantized_path

if __name__ == "__main__":
    export_gpt2_to_onnx()
