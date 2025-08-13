import os
from typing import Optional
from dataclasses import dataclass

@dataclass
class Settings:
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = False
    
    # AI Configuration
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    enable_ai_simulation: bool = True
    
    # Search Engine Configuration
    google_search_api_key: Optional[str] = None
    google_search_cx: Optional[str] = None
    bing_search_api_key: Optional[str] = None
    
    # Data Collection Configuration
    max_concurrent_scraping: int = 5
    default_quality_threshold: float = 0.7
    enable_browser_automation: bool = True
    
    # Timeout Settings
    search_timeout: int = 30
    scraping_timeout: int = 30
    evaluation_timeout: int = 60
    
    # Reasoning Engine Configuration
    enable_multi_perspective_reasoning: bool = True
    reasoning_confidence_threshold: float = 0.7
    max_reasoning_iterations: int = 3
    
    # Quality Checker Configuration
    quality_gate_threshold: float = 0.85
    enable_iterative_improvement: bool = True
    max_quality_iterations: int = 3
    
    # Checkpoint Configuration
    strict_checkpoint_mode: bool = True
    checkpoint_failure_tolerance: float = 0.2
    
    def __post_init__(self):
        # Load from environment variables
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.anthropic_api_key = os.getenv('ANTHROPIC_API_KEY')
        self.google_search_api_key = os.getenv('GOOGLE_SEARCH_API_KEY')
        self.google_search_cx = os.getenv('GOOGLE_SEARCH_CX')
        self.bing_search_api_key = os.getenv('BING_SEARCH_API_KEY')
        
        # Override with environment variables if present
        self.debug = os.getenv('DEBUG', 'false').lower() == 'true'
        self.enable_ai_simulation = os.getenv('ENABLE_AI_SIMULATION', 'true').lower() == 'true'
        self.max_concurrent_scraping = int(os.getenv('MAX_CONCURRENT_SCRAPING', '5'))
        self.default_quality_threshold = float(os.getenv('DEFAULT_QUALITY_THRESHOLD', '0.7'))
        self.enable_browser_automation = os.getenv('ENABLE_BROWSER_AUTOMATION', 'true').lower() == 'true'

# Global settings instance
settings = Settings()