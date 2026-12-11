import os
from typing import List, Dict, Any, Optional
from datetime import datetime
import time
import base64
from google import genai
from google.genai import types
from .base import ImageProvider, GenerationRequest, GenerationResult, ReferenceImage

class GeminiProvider(ImageProvider):
    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)

    def generate(self, request: GenerationRequest) -> GenerationResult:
        started_at = datetime.now()
        start_time = time.time()
        
        # Prepare contents
        contents = []
        
        # Add reference images
        for ref in request.references:
            if ref.data:
                contents.append(types.Part.from_bytes(data=ref.data, mime_type=ref.mime_type))
                # Add label if provided as a text part following the image
                if ref.label:
                    contents.append(types.Part.from_text(text=f"Reference: {ref.label}"))
        
        # Add the prompt
        contents.append(types.Part.from_text(text=request.prompt))

        # Prepare config
        image_config = types.ImageConfig(
            aspect_ratio=request.parameters.get('aspect_ratio', '1:1'),
            image_size=request.parameters.get('image_size', '1K')
        )
        
        generation_config = types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=image_config
        )

        result = GenerationResult(
            provider="gemini",
            requested_model=request.model,
            started_at=started_at
        )

        try:
            # We use generate_content as it supports multiple parts (multimodal)
            response = self.client.models.generate_content(
                model=request.model,
                contents=contents,
                config=generation_config
            )
            
            result.completed_at = datetime.now()
            result.duration_ms = int((time.time() - start_time) * 1000)
            
            # Extract images
            if response.candidates:
                candidate = response.candidates[0]
                if candidate.content and candidate.content.parts:
                    for part in candidate.content.parts:
                        if part.inline_data:
                            result.images.append({
                                'data': part.inline_data.data,
                                'mime_type': part.inline_data.mime_type,
                            })
            
            # Metadata and usage
            result.metadata = {
                'response_id': getattr(response, 'response_id', None),
            }
            
            if response.usage_metadata:
                result.usage = {
                    'prompt_token_count': response.usage_metadata.prompt_token_count,
                    'candidates_token_count': response.usage_metadata.candidates_token_count,
                    'total_token_count': response.usage_metadata.total_token_count,
                }
            
            if not result.images:
                result.status = "error"
                result.error_message = "No image generated in the response."
            
        except Exception as e:
            result.completed_at = datetime.now()
            result.duration_ms = int((time.time() - start_time) * 1000)
            result.status = "error"
            result.error_message = str(e)
            # Handle specific error codes if available in SDK
            
        return result

    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        errors = []
        
        # Valid aspect ratios for Gemini 3
        valid_aspect_ratios = ["1:1", "9:16", "16:9", "3:4", "4:3"]
        if 'aspect_ratio' in parameters:
            if parameters['aspect_ratio'] not in valid_aspect_ratios:
                errors.append(f"Invalid aspect_ratio: {parameters['aspect_ratio']}. Supported: {valid_aspect_ratios}")
        
        # Valid image sizes
        valid_sizes = ["512", "1K", "2K", "4K"] # 512 is 0.5K but SDK might expect 512 or 0.5K
        if 'image_size' in parameters:
            if parameters['image_size'] not in valid_sizes:
                errors.append(f"Invalid image_size: {parameters['image_size']}. Supported: {valid_sizes}")
                
        return errors

    def estimate_cost(self, request: GenerationRequest, pricing: Dict[str, Any]) -> Dict[str, Any]:
        # Basic cost estimation based on tokens
        # gemini-3.1-flash-image: 1120 tokens per input image, 1120 tokens per 1K output image
        # Input price: $0.50 / 1M tokens
        # Output price (images): $60 / 1M tokens
        
        model_pricing = pricing.get(request.model, {})
        if not model_pricing:
            return {"error": f"No pricing found for model {request.model}"}
            
        input_token_rate = model_pricing.get('input_token_rate', 0.50) / 1_000_000
        output_image_token_rate = model_pricing.get('output_image_token_rate', 60.00) / 1_000_000
        
        # Estimate input tokens
        # Prompt tokens (rough estimate: 4 chars per token)
        prompt_tokens = len(request.prompt) // 4
        # Reference images: 1120 tokens each (documented for Gemini 3)
        image_input_tokens = len(request.references) * 1120
        total_input_tokens = prompt_tokens + image_input_tokens
        
        input_cost = total_input_tokens * input_token_rate
        
        # Estimate output tokens
        # Default 1K image = 1120 tokens
        output_size = request.parameters.get('image_size', '1K')
        output_tokens_per_image = 1120
        if output_size == '512': output_tokens_per_image = 747
        elif output_size == '2K': output_tokens_per_image = 1680
        elif output_size == '4K': output_tokens_per_image = 2520
        
        total_output_tokens = output_tokens_per_image # Assuming 1 image for now
        output_cost = total_output_tokens * output_image_token_rate
        
        total_cost = input_cost + output_cost
        
        return {
            "estimated_cost_usd": float(total_cost),
            "input_tokens": total_input_tokens,
            "output_tokens": total_output_tokens,
            "currency": "USD",
            "is_estimate": True
        }
