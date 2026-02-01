"""
Environment Variable Validator
Validates that all required environment variables are set
"""

import os
import sys
from pathlib import Path
from typing import List, Tuple
import logging

logger = logging.getLogger(__name__)


class EnvValidator:
    """Validates environment configuration"""

    # Required environment variables
    REQUIRED_VARS = [
        'EXCHANGE',  # bybit, binance, phemex
        'TESTNET_MODE',  # true or false
    ]

    # Optional but recommended
    RECOMMENDED_VARS = [
        'BYBIT_API_KEY',
        'BYBIT_API_SECRET',
        'DATABASE_URL',
        'REDIS_URL',
        'LOG_LEVEL',
    ]

    # Security checks
    SECURITY_CHECKS = [
        ('SECRET_KEY', 'change_this_secret_key'),  # Default value that should be changed
        ('API_KEY', ''),  # Should not be empty in production
    ]

    @classmethod
    def validate_env(cls, strict: bool = False) -> Tuple[bool, List[str]]:
        """
        Validate environment variables

        Args:
            strict: If True, fail on missing recommended vars

        Returns:
            (is_valid, list_of_warnings)
        """
        warnings = []
        is_valid = True

        # Check for .env file
        env_file = Path('.env')
        if not env_file.exists():
            warnings.append("[WARN] .env file not found. Using default configuration.")
            logger.warning("No .env file found")

        # Check required variables
        for var in cls.REQUIRED_VARS:
            value = os.getenv(var)
            if not value:
                if strict:
                    is_valid = False
                    warnings.append(f"[ERROR] REQUIRED: {var} is not set!")
                    logger.error(f"Required environment variable {var} is not set")
                else:
                    warnings.append(f"[WARN] {var} not set, using default")

        # Check recommended variables
        for var in cls.RECOMMENDED_VARS:
            value = os.getenv(var)
            if not value:
                warnings.append(f"[WARN] RECOMMENDED: {var} is not set")
                logger.warning(f"Recommended environment variable {var} is not set")

        # Security checks
        for var_pattern, unsafe_value in cls.SECURITY_CHECKS:
            for env_var in os.environ:
                if var_pattern in env_var.upper():
                    value = os.getenv(env_var)
                    if value == unsafe_value or not value:
                        warnings.append(
                            f"[SECURITY] {env_var} should be changed from default!"
                        )
                        logger.warning(f"Security issue: {env_var} has default/empty value")

        # Check API credentials consistency
        exchange = os.getenv('EXCHANGE', 'bybit').lower()
        api_key_var = f'{exchange.upper()}_API_KEY'
        api_secret_var = f'{exchange.upper()}_API_SECRET'

        api_key = os.getenv(api_key_var)
        api_secret = os.getenv(api_secret_var)

        if api_key and not api_secret:
            warnings.append(f"[WARN] {api_key_var} is set but {api_secret_var} is missing")
            is_valid = False
        elif api_secret and not api_key:
            warnings.append(f"[WARN] {api_secret_var} is set but {api_key_var} is missing")
            is_valid = False

        return is_valid, warnings

    @classmethod
    def validate_or_exit(cls):
        """Validate environment and exit if critical issues found"""
        is_valid, warnings = cls.validate_env(strict=True)

        if warnings:
            print("\n" + "="*60)
            print("ENVIRONMENT VALIDATION")
            print("="*60)
            for warning in warnings:
                print(f"  {warning}")
            print("="*60 + "\n")

        if not is_valid:
            print("[ERROR] Critical environment configuration issues found!")
            print("   Please fix the errors above before running SuperBot.\n")
            sys.exit(1)

        return True

    @classmethod
    def create_sample_env(cls, filepath: str = '.env.example'):
        """Create a sample .env file"""
        sample_content = """# SuperBot Environment Configuration
# Copy this file to .env and fill in your values

# ===== Exchange Settings =====
EXCHANGE=bybit
TESTNET_MODE=true

# Bybit API Credentials
BYBIT_API_KEY=your_api_key_here
BYBIT_API_SECRET=your_api_secret_here

# Binance API Credentials (if using Binance)
BINANCE_API_KEY=
BINANCE_API_SECRET=

# Phemex API Credentials (if using Phemex)
PHEMEX_API_KEY=
PHEMEX_API_SECRET=

# ===== Database Settings =====
DATABASE_URL=postgresql://superbot:superbot123@localhost:5432/superbot
REDIS_URL=redis://localhost:6379/0

# ===== AI/ML Settings =====
OPENAI_API_KEY=
AI_VISION_ENABLED=true
AI_VISION_MAX_COST_PER_DAY=2.0

ML_ENABLED=true
ML_MIN_CONFIDENCE=0.60

# ===== Risk Management =====
MAX_POSITIONS=3
MAX_POSITION_SIZE_PCT=3.0
DAILY_LOSS_LIMIT_PCT=3.0
WEEKLY_LOSS_LIMIT_PCT=10.0

# ===== Strategy Settings =====
CVD_ENABLED=true
CVD_MIN_CONFIDENCE=0.80

FIB_CHANNEL_ENABLED=true
FIB_CHANNEL_MIN_CONFIDENCE=0.65

# ===== Market Scanner =====
SCANNER_ENABLED=true
SCANNER_INTERVAL_SECONDS=60
SCANNER_NUM_SYMBOLS=200

# ===== Notifications =====
TELEGRAM_ENABLED=false
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

DISCORD_ENABLED=false
DISCORD_WEBHOOK_URL=

# ===== Logging =====
LOG_LEVEL=INFO

# ===== Security =====
SECRET_KEY=change_this_to_a_random_secret_key
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:5173
"""

        with open(filepath, 'w') as f:
            f.write(sample_content)

        print(f"[OK] Sample environment file created: {filepath}")
        print("   Copy this to .env and configure your settings.")


if __name__ == "__main__":
    # When run directly, create sample .env and validate
    EnvValidator.create_sample_env()
    EnvValidator.validate_or_exit()
