"""
AG-UI Widget Support Module

This module provides widget intent detection and data generation
for the AG-UI protocol, enabling interactive widget rendering
in AG-UI compatible clients.

Modules:
    - widget_types: Widget type constants and configuration
    - intent_detector: Detects widget intents from user queries
    - data_generators: Generates mock data for each widget type
    - response_analyzer: Analyzes LLM responses for widget injection
"""

from .widget_types import WidgetType, WIDGET_RESPONSE_TEMPLATES
from .intent_detector import WidgetIntentDetector
from .data_generators import WidgetDataGenerator
from .response_analyzer import ResponseAnalyzer, get_widget_response_text

__all__ = [
    'WidgetType',
    'WIDGET_RESPONSE_TEMPLATES',
    'WidgetIntentDetector',
    'WidgetDataGenerator',
    'ResponseAnalyzer',
    'get_widget_response_text',
]
