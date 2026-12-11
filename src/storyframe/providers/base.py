from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class ReferenceImage:
    path: str
    label: str
    checksum: str
    mime_type: str
    width: int
    height: int
    size_bytes: int
    data: Optional[bytes] = None

@dataclass
class GenerationRequest:
    provider: str
    model: str
    prompt: str
    references: List[ReferenceImage] = field(default_factory=list)
    parameters: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None
    timeout: int = 60

@dataclass
class GenerationResult:
    provider: str
    requested_model: str
    actual_model: Optional[str] = None
    provider_interaction_id: Optional[str] = None
    images: List[Dict[str, Any]] = field(default_factory=list) # List of dicts with 'data', 'mime_type', 'width', 'height', 'checksum'
    metadata: Dict[str, Any] = field(default_factory=dict)
    usage: Dict[str, Any] = field(default_factory=dict)
    status: str = "success" # success, error, uncertain
    error_message: Optional[str] = None
    error_code: Optional[str] = None
    duration_ms: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

class ImageProvider(ABC):
    @abstractmethod
    def generate(self, request: GenerationRequest) -> GenerationResult:
        pass

    @abstractmethod
    def validate_parameters(self, parameters: Dict[str, Any]) -> List[str]:
        """Returns a list of error messages for invalid parameters."""
        pass

    @abstractmethod
    def estimate_cost(self, request: GenerationRequest, pricing: Dict[str, Any]) -> Dict[str, Any]:
        """Returns estimated cost information."""
        pass
