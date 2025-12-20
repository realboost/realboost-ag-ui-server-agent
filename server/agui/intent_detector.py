"""
Widget Intent Detector

Detects widget intents from user queries to determine
which interactive widget should be displayed.
"""

import re
import logging
from typing import Optional, Dict, Any

from .widget_types import (
    WidgetType,
    ChartVariant,
    WIDGET_INTENT_PATTERNS,
    CITY_MAPPINGS,
)

logger = logging.getLogger(__name__)


class WidgetIntentDetector:
    """
    Detects user intent from queries and determines if a widget should be displayed.

    This class analyzes user input to identify requests for specific widget types
    (weather, charts, polls, etc.) and extracts relevant parameters.
    """

    @classmethod
    def detect(cls, query: str) -> Optional[Dict[str, Any]]:
        """
        Detect widget intent from user query.

        Args:
            query: The user's input query

        Returns:
            Dict with 'type', 'variant', and extra params, or None if no widget intent

        Example:
            >>> WidgetIntentDetector.detect("What's the weather in Seattle?")
            {'type': 'weather', 'variant': None, 'location': 'Seattle, WA'}
        """
        if not query:
            return None

        q = query.lower().strip()

        # Check weather intent first (special handling for location)
        if cls._matches_patterns(q, WIDGET_INTENT_PATTERNS[WidgetType.WEATHER]['patterns']):
            location = cls._extract_location(q)
            return {
                'type': WidgetType.WEATHER,
                'variant': None,
                'location': location
            }

        # Check STATS before charts (stats patterns like 'dashboard', 'kpi' should take priority
        # over chart patterns like 'metrics', 'analytics' which overlap)
        stats_config = WIDGET_INTENT_PATTERNS.get(WidgetType.STATS)
        if stats_config and cls._matches_patterns(q, stats_config['patterns']):
            return {
                'type': WidgetType.STATS,
                'variant': None
            }

        # Check chart intents (has variants)
        chart_config = WIDGET_INTENT_PATTERNS[WidgetType.CHART]
        for variant, patterns in chart_config['variants'].items():
            if cls._matches_patterns(q, patterns):
                return {
                    'type': WidgetType.CHART,
                    'variant': variant.value if isinstance(variant, ChartVariant) else variant
                }

        # Check other widget types (STATS already handled above)
        for widget_type in [WidgetType.POLL, WidgetType.CALENDAR, WidgetType.TABLE]:
            config = WIDGET_INTENT_PATTERNS.get(widget_type)
            if config and cls._matches_patterns(q, config['patterns']):
                return {
                    'type': widget_type,
                    'variant': config.get('variant')
                }

        return None

    @classmethod
    def _matches_patterns(cls, text: str, patterns: list) -> bool:
        """Check if text matches any of the given regex patterns"""
        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False

    @classmethod
    def _extract_location(cls, query: str) -> str:
        """
        Extract location from query using city mappings.

        Args:
            query: The lowercase query string

        Returns:
            Formatted city name or default 'Austin, TX'
        """
        q = query.lower()
        for key, value in CITY_MAPPINGS.items():
            if key in q:
                return value
        return 'Austin, TX'

    @classmethod
    def get_intent_type(cls, query: str) -> Optional[str]:
        """
        Quick check to get just the widget type without full details.

        Args:
            query: The user's input query

        Returns:
            Widget type string or None
        """
        intent = cls.detect(query)
        if intent:
            widget_type = intent.get('type')
            return widget_type.value if isinstance(widget_type, WidgetType) else widget_type
        return None

    @classmethod
    def is_widget_query(cls, query: str) -> bool:
        """
        Quick check if the query is likely requesting a widget.

        Args:
            query: The user's input query

        Returns:
            True if a widget intent is detected
        """
        return cls.detect(query) is not None
