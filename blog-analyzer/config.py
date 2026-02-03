import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'

    # Database
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'blog_analyzer.db')

    # API Keys (비어있으면 데모 모드로 동작)
    ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
    REPLICATE_API_KEY = os.getenv('REPLICATE_API_KEY', '')

    # Demo Mode (API 키가 없으면 자동으로 데모 모드)
    @property
    def DEMO_MODE(self):
        return not self.ANTHROPIC_API_KEY or not self.REPLICATE_API_KEY

    # SEO Settings
    DEFAULT_ANALYZE_COUNT = 5  # 상위 몇 개 블로그 분석할지
    MAX_ANALYZE_COUNT = 10

    # Image Generation
    DEFAULT_IMAGE_COUNT = 5
    DEFAULT_IMAGE_QUALITY = 'Pro'
    DEFAULT_ASPECT_RATIO = '4:3'

    # Claude Model
    CLAUDE_MODEL = 'claude-sonnet-4-20250514'
