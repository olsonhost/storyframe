import yaml
import os
from decimal import Decimal
from typing import Dict, Any, Optional

def load_pricing(provider: str) -> Dict[str, Any]:
    pricing_path = os.path.join('config', 'pricing', f'{provider}.yaml')
    if not os.path.exists(pricing_path):
        return {}
    
    with open(pricing_path, 'r') as f:
        return yaml.safe_load(f)

def calculate_estimated_cost(provider: str, model: str, prompt: str, reference_count: int, parameters: Dict[str, Any]) -> Dict[str, Any]:
    pricing = load_pricing(provider)
    model_pricing = pricing.get(model)
    
    if not model_pricing:
        return {"error": f"Pricing for {provider}/{model} not found."}
    
    input_rate = Decimal(str(model_pricing.get('input_token_rate', 0))) / Decimal('1000000')
    output_image_rate = Decimal(str(model_pricing.get('output_image_token_rate', 0))) / Decimal('1000000')
    
    # Rough estimate for prompt tokens
    prompt_tokens = Decimal(len(prompt)) / Decimal('4')
    # Documented 1120 tokens per input image for Gemini 3
    image_input_tokens = Decimal(reference_count) * Decimal('1120')
    total_input_tokens = prompt_tokens + image_input_tokens
    
    input_cost = total_input_tokens * input_rate
    
    # Output tokens based on resolution
    image_size = parameters.get('image_size', '1K')
    output_tokens_per_image = Decimal('1120')
    if image_size == '512': output_tokens_per_image = Decimal('747')
    elif image_size == '2K': output_tokens_per_image = Decimal('1680')
    elif image_size == '4K': output_tokens_per_image = Decimal('2520')
    
    # Assume 1 image for now
    total_output_tokens = output_tokens_per_image
    output_cost = total_output_tokens * output_image_rate
    
    total_cost = input_cost + output_cost
    
    return {
        "estimated_cost": total_cost,
        "input_tokens": int(total_input_tokens),
        "output_tokens": int(total_output_tokens),
        "currency": model_pricing.get('currency', 'USD')
    }
