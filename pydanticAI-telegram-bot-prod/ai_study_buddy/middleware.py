"""
Security middleware for enhanced input validation and monitoring.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from .security import PromptInjectionDetector, InputValidator

logger = logging.getLogger(__name__)


class SecurityMiddleware:
    """Middleware for comprehensive security checks and logging."""

    def __init__(self, enable_detailed_logging: bool = True):
        """
        Initialize security middleware.

        Args:
            enable_detailed_logging: Enable detailed security event logging
        """
        self.enable_detailed_logging = enable_detailed_logging
        self.security_events = []  # In-memory log for security events

    def process_user_input(
        self,
        user_id: str,
        input_text: str,
        input_type: str = "message"
    ) -> Dict[str, Any]:
        """
        Process and validate user input with comprehensive security checks.

        Args:
            user_id: User identifier
            input_text: Input text to process
            input_type: Type of input (message, topic, command)

        Returns:
            Dictionary with processing results and security status
        """
        start_time = datetime.now()

        result = {
            "success": True,
            "original_input": input_text,
            "sanitized_input": input_text,
            "security_warnings": [],
            "validation_errors": [],
            "processing_time_ms": 0,
            "user_id": user_id,
            "input_type": input_type,
            "timestamp": start_time.isoformat()
        }

        try:
            # Step 1: Basic validation
            if not input_text or not isinstance(input_text, str):
                result["success"] = False
                result["validation_errors"].append("Empty or invalid input")
                self._log_security_event(user_id, "invalid_input", "Empty input received")
                return result

            # Step 2: Prompt injection detection
            is_injection, injection_patterns = PromptInjectionDetector.detect_injection(input_text)
            if is_injection:
                result["security_warnings"].extend([
                    f"Prompt injection detected: {pattern}" for pattern in injection_patterns
                ])
                self._log_security_event(
                    user_id,
                    "prompt_injection_attempt",
                    f"Patterns: {injection_patterns}",
                    {"input_preview": input_text[:100]}
                )

            # Step 3: Input validation based on type
            if input_type == "topic":
                validation = InputValidator.validate_topic(input_text)
            else:
                validation = InputValidator.validate_user_message(input_text)

            if not validation["is_valid"]:
                result["success"] = False
                result["validation_errors"].extend(validation["errors"])
                self._log_security_event(
                    user_id,
                    "validation_failure",
                    f"Errors: {validation['errors']}"
                )
                return result

            # Step 4: Apply sanitization
            result["sanitized_input"] = validation["sanitized_message" if input_type != "topic" else "sanitized_topic"]

            # Step 5: Additional security warnings
            if validation["warnings"]:
                result["security_warnings"].extend(validation["warnings"])

            if validation["security_flags"]:
                result["security_warnings"].extend([
                    f"Security flag: {flag}" for flag in validation["security_flags"]
                ])

            # Log successful processing with security notes
            if result["security_warnings"]:
                self._log_security_event(
                    user_id,
                    "security_warnings",
                    f"Warnings: {result['security_warnings']}"
                )

        except Exception as e:
            logger.error(f"Security middleware error: {e}")
            result["success"] = False
            result["validation_errors"].append(f"Processing error: {str(e)}")
            self._log_security_event(user_id, "middleware_error", str(e))

        finally:
            # Calculate processing time
            end_time = datetime.now()
            result["processing_time_ms"] = int((end_time - start_time).total_seconds() * 1000)

        return result

    def _log_security_event(
        self,
        user_id: str,
        event_type: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log security events for monitoring and analysis.

        Args:
            user_id: User identifier
            event_type: Type of security event
            description: Event description
            metadata: Additional event metadata
        """
        event = {
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "event_type": event_type,
            "description": description,
            "metadata": metadata or {}
        }

        # Add to in-memory log
        self.security_events.append(event)

        # Keep only last 1000 events to prevent memory issues
        if len(self.security_events) > 1000:
            self.security_events = self.security_events[-1000:]

        # Log to application logger
        if self.enable_detailed_logging:
            logger.warning(f"Security event [{event_type}] for user {user_id}: {description}")
        else:
            logger.info(f"Security event: {event_type}")

    def get_security_summary(self, hours: int = 24) -> Dict[str, Any]:
        """
        Get summary of security events for the specified time period.

        Args:
            hours: Number of hours to look back

        Returns:
            Dictionary with security summary statistics
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_events = [
            event for event in self.security_events
            if datetime.fromisoformat(event["timestamp"]) > cutoff_time
        ]

        # Count events by type
        event_counts = {}
        user_counts = {}

        for event in recent_events:
            event_type = event["event_type"]
            user_id = event["user_id"]

            event_counts[event_type] = event_counts.get(event_type, 0) + 1
            user_counts[user_id] = user_counts.get(user_id, 0) + 1

        return {
            "time_period_hours": hours,
            "total_events": len(recent_events),
            "unique_users": len(user_counts),
            "event_types": event_counts,
            "top_users": sorted(user_counts.items(), key=lambda x: x[1], reverse=True)[:10],
            "recent_events": recent_events[-10:]  # Last 10 events
        }

    def is_user_suspicious(self, user_id: str, hours: int = 1) -> bool:
        """
        Check if a user has suspicious activity in recent hours.

        Args:
            user_id: User identifier
            hours: Time window to check

        Returns:
            True if user activity is suspicious
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        user_events = [
            event for event in self.security_events
            if (event["user_id"] == user_id and
                datetime.fromisoformat(event["timestamp"]) > cutoff_time)
        ]

        # Define suspicious thresholds
        injection_attempts = sum(1 for e in user_events if e["event_type"] == "prompt_injection_attempt")
        validation_failures = sum(1 for e in user_events if e["event_type"] == "validation_failure")
        total_security_events = len(user_events)

        # Consider suspicious if:
        # - Multiple injection attempts
        # - Many validation failures
        # - High frequency of security events
        return (injection_attempts >= 2 or
                validation_failures >= 5 or
                total_security_events >= 10)


# Global middleware instance
security_middleware = SecurityMiddleware()