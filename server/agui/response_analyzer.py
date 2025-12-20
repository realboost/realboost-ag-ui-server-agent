"""
LLM Response Analyzer

Analyzes LLM responses to detect opportunities for widget injection.
This allows the orchestrator to enhance LLM responses with interactive
widgets when the response content is suitable for visualization.
"""

import re
import logging
from typing import Optional, Dict, Any, Tuple

from .widget_types import (
    WidgetType,
    LLM_RESPONSE_WIDGET_TRIGGERS,
    WIDGET_RESPONSE_TEMPLATES,
    CITY_MAPPINGS,
)
from .data_generators import WidgetDataGenerator

logger = logging.getLogger(__name__)


class ResponseAnalyzer:
    """
    Analyzes LLM responses to detect widget injection opportunities.

    When an LLM response contains patterns indicating data visualization
    opportunities, this class can trigger widget generation to enhance
    the response with interactive elements.
    """

    @classmethod
    def analyze(cls, response_text: str, original_query: str = None) -> Optional[Dict[str, Any]]:
        """
        Analyze LLM response for widget injection opportunities.

        Args:
            response_text: The accumulated LLM response text
            original_query: The original user query (for context)

        Returns:
            Dict with widget data if injection is appropriate, None otherwise
        """
        if not response_text:
            return None

        text_lower = response_text.lower()

        # Check each widget type's trigger patterns
        for widget_type, patterns in LLM_RESPONSE_WIDGET_TRIGGERS.items():
            for pattern in patterns:
                if re.search(pattern, text_lower, re.IGNORECASE):
                    logger.info(f"🔍 LLM response matches {widget_type} pattern: {pattern[:30]}...")

                    # Build intent for widget generation
                    intent = cls._build_intent_from_response(widget_type, response_text, original_query)

                    if intent:
                        widget_data = WidgetDataGenerator.generate(intent)
                        if widget_data:
                            logger.info(f"📊 Generated {widget_type} widget from LLM response")
                            return widget_data

        return None

    @classmethod
    def _build_intent_from_response(
        cls,
        widget_type: WidgetType,
        response_text: str,
        original_query: str = None
    ) -> Optional[Dict[str, Any]]:
        """
        Build widget intent from LLM response context.

        Args:
            widget_type: The detected widget type
            response_text: The LLM response text
            original_query: The original user query

        Returns:
            Intent dict suitable for widget generation
        """
        intent = {'type': widget_type, 'variant': None}

        # Extract additional context based on widget type
        if widget_type == WidgetType.WEATHER:
            # Try to extract location from query or response
            location = cls._extract_location(original_query or response_text)
            intent['location'] = location

        elif widget_type == WidgetType.CHART:
            # Try to determine chart variant from context
            variant = cls._determine_chart_variant(response_text)
            intent['variant'] = variant

        return intent

    @classmethod
    def _extract_location(cls, text: str) -> str:
        """Extract location from text using city mappings"""
        text_lower = text.lower()
        for key, value in CITY_MAPPINGS.items():
            if key in text_lower:
                return value
        return 'Austin, TX'

    @classmethod
    def _determine_chart_variant(cls, text: str) -> str:
        """Determine chart variant from response context"""
        text_lower = text.lower()

        if any(word in text_lower for word in ['pie', 'breakdown', 'distribution', 'percentage']):
            return 'pie'
        elif any(word in text_lower for word in ['bar', 'comparison', 'compare']):
            return 'bar'
        elif any(word in text_lower for word in ['area', 'cumulative', 'stacked']):
            return 'area'
        else:
            return 'line'

    @classmethod
    def should_inject_widget(cls, response_text: str, min_length: int = 50) -> bool:
        """
        Quick check if response text might trigger widget injection.

        Args:
            response_text: The LLM response text
            min_length: Minimum response length to consider

        Returns:
            True if response might benefit from widget injection
        """
        if len(response_text) < min_length:
            return False

        text_lower = response_text.lower()

        # Check all trigger patterns
        for patterns in LLM_RESPONSE_WIDGET_TRIGGERS.values():
            for pattern in patterns:
                if re.search(pattern, text_lower, re.IGNORECASE):
                    return True

        return False

    @classmethod
    def extract_structured_data(cls, response_text: str) -> Optional[Dict[str, Any]]:
        """
        Attempt to extract structured data from LLM response.

        This is useful when the LLM has generated data in a semi-structured
        format that can be parsed for widget visualization.

        Args:
            response_text: The LLM response text

        Returns:
            Extracted data dict or None
        """
        # Look for JSON-like structures in the response
        json_pattern = r'\{[^{}]+\}'
        matches = re.findall(json_pattern, response_text)

        if matches:
            import json
            for match in matches:
                try:
                    data = json.loads(match)
                    return data
                except json.JSONDecodeError:
                    continue

        # Look for list-like structures
        list_pattern = r'\[([^\[\]]+)\]'
        matches = re.findall(list_pattern, response_text)

        if matches:
            # Try to parse as comma-separated values
            for match in matches:
                items = [item.strip() for item in match.split(',')]
                if len(items) > 1:
                    return {'items': items}

        return None


def get_widget_response_text(intent: Dict[str, Any]) -> str:
    """
    Generate appropriate response text based on widget intent.

    Args:
        intent: Widget intent dict

    Returns:
        Human-readable response text for the widget
    """
    widget_type = intent.get('type')

    # Convert enum to string if needed
    type_str = widget_type.value if isinstance(widget_type, WidgetType) else str(widget_type)

    template = WIDGET_RESPONSE_TEMPLATES.get(type_str, "Here's the information you requested.")

    # Fill in template variables
    if type_str == WidgetType.WEATHER or type_str == 'weather':
        location = intent.get('location', 'your location')
        return template.format(location=location)

    return template


class StreamingResponseAnalyzer:
    """
    Stateful analyzer for streaming LLM responses.

    Accumulates response chunks and analyzes them periodically
    to detect widget injection opportunities during streaming.
    """

    def __init__(self, original_query: str = None, analysis_interval: int = 100):
        """
        Initialize streaming analyzer.

        Args:
            original_query: The original user query
            analysis_interval: Analyze every N characters
        """
        self.original_query = original_query
        self.analysis_interval = analysis_interval
        self.buffer = ""
        self.last_analysis_length = 0
        self.detected_widget = None
        self.widget_emitted = False

    def add_chunk(self, chunk: str) -> Optional[Dict[str, Any]]:
        """
        Add response chunk and check for widget opportunities.

        Args:
            chunk: New text chunk from LLM

        Returns:
            Widget data if detected and not yet emitted, None otherwise
        """
        self.buffer += chunk

        # Only analyze periodically to avoid overhead
        if len(self.buffer) - self.last_analysis_length >= self.analysis_interval:
            self.last_analysis_length = len(self.buffer)

            if not self.widget_emitted:
                widget = ResponseAnalyzer.analyze(self.buffer, self.original_query)
                if widget:
                    self.detected_widget = widget
                    self.widget_emitted = True
                    return widget

        return None

    def finalize(self) -> Optional[Dict[str, Any]]:
        """
        Final analysis after streaming completes.

        Returns:
            Widget data if detected and not yet emitted, None otherwise
        """
        if not self.widget_emitted and len(self.buffer) > 50:
            widget = ResponseAnalyzer.analyze(self.buffer, self.original_query)
            if widget:
                self.detected_widget = widget
                self.widget_emitted = True
                return widget

        return None

    def get_buffer(self) -> str:
        """Get accumulated response buffer"""
        return self.buffer

    def has_emitted_widget(self) -> bool:
        """Check if widget has already been emitted"""
        return self.widget_emitted
