import os
from typing import Dict, Optional
from .base import ImageProvider
from .gemini import GeminiProvider

class ProviderRegistry:
    def __init__(self):
        self._providers: Dict[str, ImageProvider] = {}

    def register(self, name: str, provider: ImageProvider):
        self._providers[name] = provider

    def get(self, name: str) -> Optional[ImageProvider]:
        return self._providers.get(name)

def get_default_registry() -> ProviderRegistry:
    registry = ProviderRegistry()
    
    # Initialize Gemini provider if API key is available
    gemini_api_key = os.getenv('GEMINI_API_KEY')
    if gemini_api_key:
        registry.register('gemini', GeminiProvider(api_key=gemini_api_key))
        
    return registry
