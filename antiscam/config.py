from dataclasses import dataclass, field
from .patterns import KEYWORD_WEIGHTS, SAFE_SIGNALS, INTENT_SIGNALS


@dataclass
class Settings:
    trusted_domains: set[str] = field(default_factory=lambda: {
        "google.com",
        "facebook.com",
        "messenger.com",
        "microsoft.com",
        "apple.com",
        "amazon.com",
        "paypal.com",
        "chatgpt.com"
    })

    blik_pattern: str = r"\b\d{6}\b"

    url_pattern: str = r"https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+[^\s]*"

    keyword_weights: dict = field(default_factory=lambda: dict(KEYWORD_WEIGHTS))

    safe_signals: list[str] = field(default_factory=lambda: list(SAFE_SIGNALS))

    intent_signals: list[str] = field(default_factory=lambda: list(INTENT_SIGNALS))


settings = Settings()
