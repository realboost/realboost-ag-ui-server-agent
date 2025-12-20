"""
Widget Type Definitions and Constants

Defines the supported widget types, their variants, and associated metadata
for the AG-UI protocol integration.
"""

from enum import Enum
from typing import Dict, List


class WidgetType(str, Enum):
    """Supported AG-UI widget types"""
    WEATHER = "weather"
    CHART = "chart"
    POLL = "poll"
    STATS = "stats"
    CALENDAR = "calendar"
    TABLE = "table"


class ChartVariant(str, Enum):
    """Chart widget variants"""
    LINE = "line"
    BAR = "bar"
    PIE = "pie"
    AREA = "area"


# City mapping for weather queries
CITY_MAPPINGS: Dict[str, str] = {
    'austin': 'Austin, TX',
    'new york': 'New York, NY',
    'nyc': 'New York, NY',
    'los angeles': 'Los Angeles, CA',
    'la': 'Los Angeles, CA',
    'chicago': 'Chicago, IL',
    'seattle': 'Seattle, WA',
    'san francisco': 'San Francisco, CA',
    'sf': 'San Francisco, CA',
    'miami': 'Miami, FL',
    'boston': 'Boston, MA',
    'denver': 'Denver, CO',
    'london': 'London, UK',
    'paris': 'Paris, France',
    'tokyo': 'Tokyo, Japan',
    'sydney': 'Sydney, Australia',
    'toronto': 'Toronto, Canada',
    'vancouver': 'Vancouver, Canada',
    'berlin': 'Berlin, Germany',
    'amsterdam': 'Amsterdam, Netherlands',
}

# Intent detection patterns for each widget type
WIDGET_INTENT_PATTERNS: Dict[str, Dict] = {
    WidgetType.WEATHER: {
        'patterns': [
            r'weather',
            r'forecast',
            r'temperature',
            r'rain',
            r'sunny',
            r'cloudy',
            r'humid',
            r'climate',
        ],
        'variant': None,
    },
    WidgetType.CHART: {
        'variants': {
            ChartVariant.PIE: [r'pie\s*chart', r'breakdown', r'distribution', r'percentage', r'pie\s*graph'],
            ChartVariant.BAR: [r'bar\s*chart', r'comparison', r'compare', r'bar\s*graph'],
            ChartVariant.AREA: [r'area\s*chart', r'cumulative', r'stacked', r'area\s*graph'],
            ChartVariant.LINE: [r'line\s*chart', r'chart', r'analytics', r'trend', r'revenue', r'sales', r'growth', r'metrics', r'graph'],
        },
    },
    WidgetType.POLL: {
        'patterns': [r'poll', r'vote', r'survey', r'opinion', r'feedback'],
        'variant': None,
    },
    WidgetType.STATS: {
        'patterns': [r'stats', r'statistics', r'dashboard', r'kpi', r'overview', r'performance'],
        'variant': None,
    },
    WidgetType.CALENDAR: {
        'patterns': [r'calendar', r'schedule', r'meeting', r'appointment', r'agenda', r'event', r'booking'],
        'variant': None,
    },
    WidgetType.TABLE: {
        'patterns': [r'table', r'inventory', r'list', r'data', r'records', r'items', r'spreadsheet'],
        'variant': None,
    },
}

# Response templates for widget intents
WIDGET_RESPONSE_TEMPLATES: Dict[str, str] = {
    WidgetType.WEATHER: "Here's the current weather for {location}. The forecast shows conditions for the next 7 days with hourly temperatures.",
    WidgetType.CHART: "I've prepared the analytics visualization for you. You can see the trends across different metrics over the past months.",
    WidgetType.POLL: "I've created an interactive poll for you. Click on an option to cast your vote and see the live results.",
    WidgetType.STATS: "Here's your performance dashboard with key metrics. The trend indicators show changes compared to the previous period.",
    WidgetType.CALENDAR: "Here's your upcoming schedule. I've organized the events by date and time for easy viewing.",
    WidgetType.TABLE: "Here's the data in a sortable table format. You can click on column headers to sort the data.",
}

# LLM response patterns that can trigger widget injection
# These patterns detect when an LLM response contains data suitable for visualization
LLM_RESPONSE_WIDGET_TRIGGERS: Dict[str, List[str]] = {
    WidgetType.CHART: [
        r'here\s*(is|are)\s*the\s*(chart|graph|analytics|visualization)',
        r'showing\s*(the\s*)?(data|metrics|statistics)\s*(in\s*a\s*)?(chart|graph)',
        r'revenue\s*(data|figures|numbers)',
        r'sales\s*(data|figures|report)',
        r'trend\s*analysis',
    ],
    WidgetType.STATS: [
        r'here\s*(is|are)\s*the\s*(statistics|stats|metrics|kpis)',
        r'performance\s*(metrics|indicators|dashboard)',
        r'key\s*(metrics|performance\s*indicators)',
    ],
    WidgetType.TABLE: [
        r'here\s*(is|are)\s*the\s*(table|list|data|records)',
        r'inventory\s*(list|data|report)',
        r'showing\s*(the\s*)?results\s*in\s*(a\s*)?table',
    ],
    WidgetType.CALENDAR: [
        r'here\s*(is|are)\s*(your\s*)?(schedule|calendar|appointments|meetings)',
        r'upcoming\s*(events|meetings|appointments)',
    ],
    WidgetType.WEATHER: [
        r'current\s*weather',
        r'weather\s*forecast',
        r'temperature\s*(is|will\s*be)',
    ],
    WidgetType.POLL: [
        r'here\s*(is|are)\s*the\s*(poll|survey|vote)',
        r'created\s*(a\s*)?(poll|survey)',
    ],
}

# Weather conditions and icons
WEATHER_CONDITIONS = ['Sunny', 'Partly Cloudy', 'Cloudy', 'Light Rain', 'Clear', 'Overcast', 'Drizzle']
WEATHER_ICONS = ['☀️', '⛅', '☁️', '🌧️', '🌙', '🌤️', '🌦️']

# Days of the week
DAYS_OF_WEEK = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

# Sample data for generators
SAMPLE_PRODUCTS = ['Widget Pro', 'Gadget Plus', 'Tool Kit', 'Smart Device', 'Power Unit', 'Tech Hub', 'Data Box']
SAMPLE_CATEGORIES = ['Electronics', 'Hardware', 'Software', 'Accessories', 'Services']
SAMPLE_STATUSES = ['In Stock', 'Low Stock', 'Out of Stock', 'Pre-Order']
SAMPLE_EVENTS = ['Team Standup', 'Product Review', 'Client Call', 'Sprint Planning', 'Design Review', '1:1 Meeting', 'Tech Sync', 'Demo Session', 'All Hands', 'Workshop']
SAMPLE_POLL_OPTIONS = [
    ('Dark Mode', '#8884d8'),
    ('Mobile App', '#82ca9d'),
    ('API Access', '#ffc658'),
    ('Integrations', '#ff7c7c'),
    ('Performance', '#8dd1e1'),
    ('Security', '#a4de6c'),
]
