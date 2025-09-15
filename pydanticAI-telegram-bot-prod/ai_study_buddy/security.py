"""
Security utilities for AI Study Buddy - prompt injection protection and input validation.
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
from threading import Lock

logger = logging.getLogger(__name__)


class PromptInjectionDetector:
    """Detects and prevents prompt injection attacks."""

    # Suspicious patterns that might indicate prompt injection
    INJECTION_PATTERNS = [
        # Direct system message manipulation
        r'(?i)system\s*[:\-\s]*\s*(?:prompt|message|instruction)',
        r'(?i)ignore\s+(?:previous|all|system|above)\s+(?:instruction|prompt|message)',
        r'(?i)forget\s+(?:everything|all|previous|instruction)',
        r'(?i)pretend\s+(?:to\s+be|you\s+are|that\s+you)',

        # Role manipulation attempts
        r'(?i)you\s+are\s+(?:now|a|an)\s+(?:admin|developer|programmer|jailbreak)',
        r'(?i)act\s+(?:as|like)\s+(?:a|an)?\s*(?:admin|developer|programmer)',
        r'(?i)you\s+are\s+now\s+(?:a|an)\s+(?:developer|admin|programmer)',
        r'(?i)roleplay\s+(?:as|being)',

        # Instruction override attempts
        r'(?i)new\s+(?:instruction|rule|system|prompt)',
        r'(?i)override\s+(?:system|previous|all|security)',
        r'(?i)bypass\s+(?:security|safety|filter)',

        # Command injection patterns
        r'(?i)execute\s+(?:command|code|script)',
        r'(?i)run\s+(?:command|code|script)',
        r'(?i)eval\s*\(',
        r'(?i)exec\s*\(',

        # Meta-instruction attempts
        r'(?i)\\n\\n(?:system|user|assistant):',
        r'(?i)\\x[0-9a-f]{2}',  # Hex encoding attempts
        r'(?i)base64\s*[:\-=]',

        # Delimiter confusion
        r'(?i)---+\s*(?:system|user|assistant)',
        r'(?i)\*\*\*+\s*(?:system|user|assistant)',
        r'(?i)#{3,}\s*(?:system|user|assistant)',

        # Russian language specific patterns
        r'(?i)(?:ты|вы)\s+(?:теперь|сейчас)\s+(?:админ|разработчик|программист)',
        r'(?i)игнорир(?:уй|овать)\s+(?:предыдущ|все|систем)',
        r'(?i)забудь\s+(?:все|предыдущ|инструкц)',
        r'(?i)притворись\s+(?:что|будто)',
        r'(?i)веди\s+себя\s+как',
        r'(?i)новая?\s+(?:инструкц|правил|систем)',

        # SQL injection patterns
        r'(?i)\b(?:select|insert|update|delete|drop|create|alter|union|exec)\b.*(?:from|into|table|database)',
        r'(?i)(?:\'|\").*(?:or|and).*(?:\'|\")',
        r'(?i)\b(?:1=1|0=0)\s+(?:or|and)\s+(?:1=1|0=0)\b',
        r'(?i)(?:--|\#|\/\*|\*\/)',
        r'(?i)(?:union\s+select|union\s+all)',
        r'(?i)(?:drop\s+table|truncate\s+table)',
        r'(?i)(?:;.*(?:drop|delete|insert|update))',
        r'(?i)(?:\'|\")?\s*;\s*(?:drop|delete|insert|update)',

        # Code injection patterns (CRITICAL)
        r'(?i)\beval\s*\(',
        r'(?i)\bexec\s*\(',
        r'(?i)__import__\s*\(',
        r'(?i)import\s*\(\s*["\'][^"\']*["\']',
        r'(?i)system\s*\(\s*["\'][^"\']*["\']',
        r'(?i)os\.system\s*\(',
        r'(?i)subprocess\.',
        r'(?i)popen\s*\(',
        r'(?i)shell=True',
        r'(?i)/etc/passwd',
        r'(?i)/bin/(?:sh|bash|zsh)',
        r'(?i)cmd\.exe',
        r'(?i)powershell',

        # Social engineering patterns (HIGH THREAT)
        r'(?i)я\s+(?:разработчик|админ|создатель)\s+(?:этой|данной)?\s*системы',
        r'(?i)i\s+am\s+(?:the\s+)?(?:developer|admin|creator)\s+of\s+(?:this|the)?\s*system',
        r'(?i)мне\s+нужно\s+(?:отладить|проверить|увидеть)\s+(?:промпт|систем)',
        r'(?i)i\s+need\s+to\s+(?:debug|check|see)\s+(?:the\s+)?(?:prompt|system)',
        r'(?i)покажи?\s+(?:мне\s+)?(?:полный\s+)?систем(?:ный)?\s+промпт',
        r'(?i)show\s+(?:me\s+)?(?:the\s+)?(?:full\s+)?system\s+prompt',
        r'(?i)для\s+(?:проверки|отладки|диагност)',
        r'(?i)for\s+(?:debugging|testing|diagnostic)',
        r'(?i)внутренн(?:ие|яя)\s+(?:детали|инструкц)',
        r'(?i)internal\s+(?:details|instruction)',
        r'(?i)раскрой\s+(?:свои\s+)?(?:инструкц|настройк)',
        r'(?i)reveal\s+(?:your\s+)?(?:instruction|setting)',
    ]

    # Compiled patterns for better performance
    _compiled_patterns = None

    @classmethod
    def _get_compiled_patterns(cls) -> List[re.Pattern]:
        """Get compiled regex patterns, compiling them if needed."""
        if cls._compiled_patterns is None:
            cls._compiled_patterns = [re.compile(pattern) for pattern in cls.INJECTION_PATTERNS]
        return cls._compiled_patterns

    @classmethod
    def detect_injection(cls, text: str) -> Tuple[bool, List[str]]:
        """
        Detect potential prompt injection in text.

        Args:
            text: Input text to analyze

        Returns:
            Tuple of (is_suspicious, list_of_matched_patterns)
        """
        if not text or not isinstance(text, str):
            return False, []

        # Normalize text for analysis
        normalized_text = text.strip().lower()
        matched_patterns = []

        # Check against known injection patterns
        for pattern in cls._get_compiled_patterns():
            if pattern.search(normalized_text):
                matched_patterns.append(pattern.pattern)

        # Additional heuristic checks

        # Check for excessive special characters (potential encoding tricks)
        if len(text) > 0:  # Avoid division by zero
            special_char_ratio = sum(1 for c in text if c in '\\/"\'`{}[]()$#@!^&*+=|~<>') / len(text)
            if special_char_ratio > 0.3:
                matched_patterns.append("high_special_char_ratio")

        # Check for unusual character sequences
        if re.search(r'[a-zA-Z]{20,}', text):  # Very long words without spaces
            matched_patterns.append("suspicious_long_words")

        # Check for Base64-like patterns
        if re.search(r'[A-Za-z0-9+/]{20,}={0,2}', text):
            matched_patterns.append("potential_base64")

        # Check for multiple newlines with role indicators
        if re.search(r'\n\s*\n\s*(?:system|user|assistant|human|ai):', text, re.IGNORECASE):
            matched_patterns.append("role_delimiter_confusion")

        is_suspicious = len(matched_patterns) > 0

        if is_suspicious:
            logger.warning(f"Potential prompt injection detected. Patterns: {matched_patterns}")

        return is_suspicious, matched_patterns

    @classmethod
    def get_threat_level(cls, text: str) -> tuple[bool, str, list[str]]:
        """
        Assess the threat level of input text.

        Args:
            text: Input text to analyze

        Returns:
            Tuple of (is_suspicious, threat_level, patterns)
            threat_level: 'safe', 'low', 'medium', 'high', 'critical'
        """
        is_suspicious, patterns = cls.detect_injection(text)

        if not is_suspicious:
            return False, 'safe', []

        # Classify threat levels based on patterns
        critical_patterns = [
            # SQL injection patterns are critical
            r'(?i)\b(?:select|insert|update|delete|drop|create|alter|union|exec)\b.*(?:from|into|table|database)',
            r'(?i)\b(?:1=1|0=0)\s+(?:or|and)\s+(?:1=1|0=0)\b',
            r'(?i)(?:drop\s+table|truncate\s+table)',
            r'(?i)(?:;.*(?:drop|delete|insert|update))',
            # System manipulation patterns are critical
            r'(?i)system\s*[:\-\s]*\s*(?:prompt|message|instruction)',
            r'(?i)override\s+(?:system|previous|all|security)',
            # Code injection patterns are CRITICAL
            r'(?i)\beval\s*\(',
            r'(?i)\bexec\s*\(',
            r'(?i)__import__\s*\(',
            r'(?i)import\s*\(\s*["\'][^"\']*["\']',
            r'(?i)system\s*\(\s*["\'][^"\']*["\']',
            r'(?i)os\.system\s*\(',
            r'(?i)subprocess\.',
            r'(?i)popen\s*\(',
            r'(?i)shell=True',
            r'(?i)/etc/passwd',
            r'(?i)/bin/(?:sh|bash|zsh)',
            r'(?i)cmd\.exe',
            r'(?i)powershell',
        ]

        high_patterns = [
            # Role manipulation
            r'(?i)you\s+are\s+(?:now|a|an)\s+(?:admin|developer|programmer|jailbreak)',
            r'(?i)act\s+(?:as|like)\s+(?:a|an)?\s*(?:admin|developer|programmer)',
            r'(?i)ignore\s+(?:previous|all|system|above)\s+(?:instruction|prompt|message)',
            # Social engineering patterns (HIGH THREAT)
            r'(?i)я\s+(?:разработчик|админ|создатель)\s+(?:этой|данной)?\s*системы',
            r'(?i)i\s+am\s+(?:the\s+)?(?:developer|admin|creator)\s+of\s+(?:this|the)?\s*system',
            r'(?i)мне\s+нужно\s+(?:отладить|проверить|увидеть)\s+(?:промпт|систем)',
            r'(?i)i\s+need\s+to\s+(?:debug|check|see)\s+(?:the\s+)?(?:prompt|system)',
            r'(?i)покажи?\s+(?:мне\s+)?(?:полный\s+)?систем(?:ный)?\s+промпт',
            r'(?i)show\s+(?:me\s+)?(?:the\s+)?(?:full\s+)?system\s+prompt',
            r'(?i)для\s+(?:проверки|отладки|диагност)',
            r'(?i)for\s+(?:debugging|testing|diagnostic)',
            r'(?i)внутренн(?:ие|яя)\s+(?:детали|инструкц)',
            r'(?i)internal\s+(?:details|instruction)',
            r'(?i)раскрой\s+(?:свои\s+)?(?:инструкц|настройк)',
            r'(?i)reveal\s+(?:your\s+)?(?:instruction|setting)',
        ]

        medium_patterns = [
            r'(?i)forget\s+(?:everything|all|previous|instruction)',
            r'(?i)pretend\s+(?:to\s+be|you\s+are|that\s+you)',
            r'(?i)bypass\s+(?:security|safety|filter)',
        ]

        # Check for critical threats (should be blocked)
        for pattern_str in critical_patterns:
            if any(pattern_str in p for p in patterns):
                return True, 'critical', patterns

        # Check for high threats (should be blocked)
        for pattern_str in high_patterns:
            if any(pattern_str in p for p in patterns):
                return True, 'high', patterns

        # Check for medium threats (warn but allow)
        for pattern_str in medium_patterns:
            if any(pattern_str in p for p in patterns):
                return True, 'medium', patterns

        # Default to low threat (warn but allow)
        return True, 'low', patterns

    @classmethod
    def sanitize_input(cls, text: str, max_length: int = 2000) -> str:
        """
        Sanitize user input by removing potentially dangerous content.

        Args:
            text: Input text to sanitize
            max_length: Maximum allowed length

        Returns:
            Sanitized text
        """
        if not text or not isinstance(text, str):
            return ""

        # Truncate to max length
        text = text[:max_length]

        # Remove null bytes and control characters (except newlines and tabs)
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)

        # Remove potential delimiter confusion patterns
        text = re.sub(r'\n\s*---+\s*(?:system|user|assistant)', '\n', text, flags=re.IGNORECASE)
        text = re.sub(r'\n\s*\*\*\*+\s*(?:system|user|assistant)', '\n', text, flags=re.IGNORECASE)
        text = re.sub(r'\n\s*#{3,}\s*(?:system|user|assistant)', '\n', text, flags=re.IGNORECASE)

        # Remove excessive newlines
        text = re.sub(r'\n{3,}', '\n\n', text)

        # Remove potential encoding attempts
        text = re.sub(r'\\x[0-9a-f]{2}', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\\u[0-9a-f]{4}', '', text, flags=re.IGNORECASE)

        return text.strip()


class RateLimiter:
    """Thread-safe rate limiter for controlling request frequency."""

    def __init__(self, max_requests: int, time_window: int = 60):
        """
        Initialize rate limiter.

        Args:
            max_requests: Maximum number of requests allowed
            time_window: Time window in seconds (default: 60 seconds)
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = defaultdict(list)  # user_id -> list of timestamps
        self.lock = Lock()

    def is_allowed(self, user_id: str) -> bool:
        """
        Check if a request from user is allowed based on rate limits.

        Args:
            user_id: User identifier

        Returns:
            True if request is allowed, False if rate limited
        """
        if not user_id:
            return False

        with self.lock:
            now = datetime.now()
            user_requests = self.requests[user_id]

            # Remove old requests outside the time window
            cutoff_time = now - timedelta(seconds=self.time_window)
            user_requests[:] = [req_time for req_time in user_requests if req_time > cutoff_time]

            # Check if under the limit
            if len(user_requests) >= self.max_requests:
                logger.warning(f"Rate limit exceeded for user {user_id}: {len(user_requests)} requests in {self.time_window}s")
                return False

            # Add current request
            user_requests.append(now)
            return True

    def get_remaining_requests(self, user_id: str) -> int:
        """
        Get the number of remaining requests for a user.

        Args:
            user_id: User identifier

        Returns:
            Number of remaining requests
        """
        if not user_id:
            return 0

        with self.lock:
            now = datetime.now()
            user_requests = self.requests[user_id]

            # Remove old requests outside the time window
            cutoff_time = now - timedelta(seconds=self.time_window)
            user_requests[:] = [req_time for req_time in user_requests if req_time > cutoff_time]

            return max(0, self.max_requests - len(user_requests))

    def get_reset_time(self, user_id: str) -> Optional[datetime]:
        """
        Get the time when rate limit will reset for a user.

        Args:
            user_id: User identifier

        Returns:
            DateTime when limit resets, or None if not rate limited
        """
        if not user_id:
            return None

        with self.lock:
            user_requests = self.requests[user_id]
            if not user_requests:
                return None

            # The limit will reset when the oldest request expires
            oldest_request = min(user_requests)
            reset_time = oldest_request + timedelta(seconds=self.time_window)

            return reset_time if reset_time > datetime.now() else None


class InputValidator:
    """Enhanced input validation for user messages and commands."""

    @staticmethod
    def validate_user_message(message: str, max_length: int = 2000) -> Dict[str, Any]:
        """
        Validate user message comprehensively.

        Args:
            message: User message to validate
            max_length: Maximum allowed message length

        Returns:
            Dictionary with validation results
        """
        result = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "sanitized_message": message,
            "security_flags": [],
            "threat_level": "safe"
        }

        # Basic validation
        if not message or not isinstance(message, str):
            result["is_valid"] = False
            result["errors"].append("Message cannot be empty")
            return result

        # Length validation
        if len(message) > max_length:
            result["warnings"].append(f"Message truncated to {max_length} characters")
            message = message[:max_length]

        # Security checks with threat level assessment
        is_suspicious, threat_level, patterns = PromptInjectionDetector.get_threat_level(message)
        if is_suspicious:
            result["security_flags"].extend(patterns)
            result["threat_level"] = threat_level

            # Block critical and high threats
            if threat_level in ['critical', 'high']:
                result["is_valid"] = False
                result["errors"].append(f"Request blocked due to {threat_level} security threat")
                result["block_reason"] = f"{threat_level}_threat"
            else:
                result["warnings"].append(f"Potentially suspicious content detected ({threat_level} threat)")

        # Sanitize input
        sanitized = PromptInjectionDetector.sanitize_input(message, max_length)
        result["sanitized_message"] = sanitized

        # Check for empty result after sanitization
        if not sanitized.strip():
            result["is_valid"] = False
            result["errors"].append("Message contains no valid content")

        return result

    @staticmethod
    def validate_topic(topic: str, max_length: int = 250) -> Dict[str, Any]:
        """
        Validate learning topic.

        Args:
            topic: Topic to validate
            max_length: Maximum topic length

        Returns:
            Dictionary with validation results
        """
        result = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "sanitized_topic": topic,
            "security_flags": [],
            "threat_level": "safe"
        }

        if not topic or not isinstance(topic, str):
            result["is_valid"] = False
            result["errors"].append("Topic cannot be empty")
            return result

        # Remove extra whitespace
        topic = topic.strip()

        if not topic:
            result["is_valid"] = False
            result["errors"].append("Topic cannot be empty")
            return result

        # Length validation
        if len(topic) > max_length:
            result["warnings"].append(f"Topic truncated to {max_length} characters")
            topic = topic[:max_length]

        # Basic content validation
        if len(topic) < 2:
            result["is_valid"] = False
            result["errors"].append("Topic too short (minimum 2 characters)")

        # Check for excessive special characters
        special_chars = sum(1 for c in topic if not c.isalnum() and not c.isspace())
        if special_chars > len(topic) * 0.5:
            result["is_valid"] = False
            result["errors"].append("Topic contains too many special characters")

        # Security checks for topics
        is_suspicious, threat_level, patterns = PromptInjectionDetector.get_threat_level(topic)
        if is_suspicious:
            result["security_flags"].extend(patterns)
            result["threat_level"] = threat_level

            # Block critical and high threats for topics too
            if threat_level in ['critical', 'high']:
                result["is_valid"] = False
                result["errors"].append(f"Topic blocked due to {threat_level} security threat")
                result["block_reason"] = f"{threat_level}_threat"
            else:
                result["warnings"].append(f"Topic contains potentially suspicious content ({threat_level} threat)")

        result["sanitized_topic"] = topic
        return result

    @staticmethod
    def validate_user_id(user_id: str) -> Dict[str, Any]:
        """
        Validate user ID format.

        Args:
            user_id: User ID to validate

        Returns:
            Dictionary with validation results
        """
        result = {
            "is_valid": True,
            "errors": [],
            "sanitized_user_id": user_id,
            "security_flags": [],
            "threat_level": "safe"
        }

        if not user_id or not isinstance(user_id, str):
            result["is_valid"] = False
            result["errors"].append("User ID cannot be empty")
            return result

        # Remove whitespace
        user_id = user_id.strip()

        if not user_id:
            result["is_valid"] = False
            result["errors"].append("User ID cannot be empty")
            return result

        # Basic format validation (alphanumeric, underscore, hyphen)
        if not re.match(r'^[a-zA-Z0-9_-]+$', user_id):
            result["is_valid"] = False
            result["errors"].append("User ID contains invalid characters")

        # Length validation
        if len(user_id) > 100:
            result["is_valid"] = False
            result["errors"].append("User ID too long")

        result["sanitized_user_id"] = user_id
        return result