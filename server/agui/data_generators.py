"""
Widget Data Generators

Generates mock data for different AG-UI widget types.
In production, these can be replaced with real data sources
or connected to actual A2A agents.
"""

import random
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

from .widget_types import (
    WidgetType,
    WEATHER_CONDITIONS,
    WEATHER_ICONS,
    DAYS_OF_WEEK,
    SAMPLE_PRODUCTS,
    SAMPLE_CATEGORIES,
    SAMPLE_STATUSES,
    SAMPLE_EVENTS,
    SAMPLE_POLL_OPTIONS,
)

logger = logging.getLogger(__name__)


class WidgetDataGenerator:
    """
    Generates mock widget data for different widget types.

    Each generator method returns a complete widget data structure
    that can be sent via STATE_SNAPSHOT event.
    """

    @classmethod
    def generate(cls, intent: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Generate widget data based on detected intent.

        Args:
            intent: Dict containing 'type' and optional 'variant' and extra params

        Returns:
            Widget structure with type, variant, and data, or None if generation fails
        """
        widget_type = intent.get('type')
        variant = intent.get('variant')

        # Convert WidgetType enum to string if needed
        type_str = widget_type.value if isinstance(widget_type, WidgetType) else widget_type
        
        logger.info(f"🔧 Generating widget data: type={type_str}, variant={variant}")

        generators = {
            'weather': cls.generate_weather,
            'chart': cls.generate_chart,
            'poll': cls.generate_poll,
            'stats': cls.generate_stats,
            'calendar': cls.generate_calendar,
            'table': cls.generate_table,
        }

        generator = generators.get(type_str)
        if generator:
            try:
                logger.debug(f"🏭 Calling generator function for {type_str}")
                data = generator(intent)
                logger.info(f"✅ Generated {type_str} widget with {len(str(data))} chars of data")
                
                widget_result = {
                    'type': type_str,
                    'variant': variant,
                    'data': data
                }
                logger.debug(f"📦 Widget result keys: {list(widget_result.keys())}")
                if 'data' in widget_result and isinstance(widget_result['data'], dict):
                    logger.debug(f"📦 Widget data keys: {list(widget_result['data'].keys())}")
                
                return widget_result
            except Exception as e:
                logger.error(f"❌ Error generating {type_str} widget data: {e}", exc_info=True)
                return None

        logger.warning(f"⚠️ No generator found for widget type: {type_str}")
        return None

    @classmethod
    def generate_weather(cls, intent: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate weather widget data in AG-UI starterkit format.

        Args:
            intent: Intent dict with optional 'location' param

        Returns:
            Weather data in simplified AG-UI format matching frontend expectations
        """
        location = intent.get('location', 'Austin, TX')
        base_temp = random.randint(60, 90)
        condition_idx = random.randint(0, len(WEATHER_CONDITIONS) - 1)

        # Generate 5-day forecast (simplified format)
        forecast = []
        today_idx = datetime.now().weekday()
        for i in range(5):
            day_idx = (today_idx + i) % 7
            high = base_temp + random.randint(5, 15)
            low = base_temp - random.randint(5, 15)
            forecast.append({
                'day': DAYS_OF_WEEK[day_idx],
                'high': high,
                'low': low,
                'condition': random.choice(WEATHER_CONDITIONS),
                'icon': random.choice(WEATHER_ICONS)
            })

        # Return simplified AG-UI compatible structure
        return {
            'location': location,
            'temperature': base_temp,
            'condition': WEATHER_CONDITIONS[condition_idx],
            'icon': WEATHER_ICONS[condition_idx],
            'humidity': random.randint(30, 80),
            'windSpeed': random.randint(5, 25),
            'feelsLike': base_temp + random.randint(-5, 5),
            'forecast': forecast
        }

    @classmethod
    def generate_chart(cls, intent: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate chart widget data.

        Args:
            intent: Intent dict with 'variant' (line, bar, pie, area)

        Returns:
            Chart data with time series and pie chart data
        """
        variant = intent.get('variant', 'line')
        logger.debug(f"📈 Generating chart widget data with variant: {variant}")
        
        months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']

        # Time series data for line/bar/area charts
        data = []
        for month in months:
            revenue = random.randint(3000, 9000)
            data.append({
                'month': month,  # Frontend expects 'month' not 'name'
                'revenue': revenue,
                'profit': int(revenue * random.uniform(0.2, 0.4)),  # For line/area charts
                'expenses': int(revenue * random.uniform(0.5, 0.7)),  # For bar charts
            })

        # Pie chart data
        pie_data = [
            {'name': 'Product A', 'value': random.randint(200, 500), 'color': '#8884d8'},
            {'name': 'Product B', 'value': random.randint(150, 450), 'color': '#82ca9d'},
            {'name': 'Product C', 'value': random.randint(100, 400), 'color': '#ffc658'},
            {'name': 'Product D', 'value': random.randint(80, 350), 'color': '#ff7c7c'},
        ]

        title = 'Sales Analytics' if variant == 'pie' else 'Revenue Analytics'

        chart_data = {
            'title': title,
            'data': data,
            'pieData': pie_data
        }
        
        logger.info(f"📈 Generated {variant} chart with {len(data)} data points, title: {title}")
        return chart_data

    @classmethod
    def generate_poll(cls, intent: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate poll widget data.

        Args:
            intent: Intent dict (no specific params needed)

        Returns:
            Poll data with question and voting options
        """
        questions = [
            'What feature should we prioritize next?',
            'Which improvement matters most to you?',
            'What would you like to see in the next release?',
            'Which area needs the most attention?',
        ]

        # Select 4 random options
        options = random.sample(SAMPLE_POLL_OPTIONS, 4)

        return {
            'question': random.choice(questions),
            'options': [
                {
                    'id': str(i + 1),
                    'label': opt[0],
                    'votes': random.randint(15, 120),
                    'color': opt[1]
                }
                for i, opt in enumerate(options)
            ],
            'totalVotes': 0,  # Will be calculated by client
            'userVoted': False
        }

    @classmethod
    def generate_stats(cls, intent: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate stats/dashboard widget data.

        Args:
            intent: Intent dict (no specific params needed)

        Returns:
            Stats data with KPI metrics matching frontend StatsWidget schema
        """
        def make_metric(id: str, label: str, value: str, trend: int, icon: str) -> Dict[str, Any]:
            """Helper to create a metric with proper schema."""
            is_positive = trend >= 0
            change = f"+{trend}%" if is_positive else f"{trend}%"
            return {
                'id': id,
                'label': label,
                'value': value,
                'change': change,
                'isPositive': is_positive,
                'icon': icon,  # Must be: 'dollar', 'users', 'trend', 'cart', 'activity'
            }

        return {
            'metrics': [
                make_metric('1', 'Total Revenue', f"${random.randint(100, 800)}K",
                           random.randint(-15, 35), 'dollar'),
                make_metric('2', 'Active Users', f"{random.randint(10, 75)}K",
                           random.randint(5, 40), 'users'),
                make_metric('3', 'Conversion Rate', f"{random.randint(2, 12)}.{random.randint(0, 9)}%",
                           random.randint(-8, 20), 'trend'),
                make_metric('4', 'Avg. Order Value', f"${random.randint(45, 200)}",
                           random.randint(-5, 15), 'cart'),
            ],
            'period': 'Last 30 days',
            'lastUpdated': datetime.now().isoformat(),
        }

    @classmethod
    def generate_calendar(cls, intent: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate calendar widget data.

        Args:
            intent: Intent dict (no specific params needed)

        Returns:
            Calendar data with events
        """
        events = []
        for i in range(10):
            event_date = datetime.now() + timedelta(days=random.randint(0, 14))
            hour = random.randint(8, 18)
            events.append({
                'id': str(i + 1),
                'title': random.choice(SAMPLE_EVENTS),
                'date': event_date.strftime('%Y-%m-%d'),
                'time': f"{hour:02d}:00",
                'duration': random.choice([30, 45, 60, 90])
            })

        # Sort by date and time
        events.sort(key=lambda x: (x['date'], x['time']))

        return {'events': events}

    @classmethod
    def generate_table(cls, intent: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate table widget data.

        Args:
            intent: Intent dict (no specific params needed)

        Returns:
            Table data with columns and rows
        """
        logger.debug(f"📊 Generating table widget data")
        
        rows = []
        for i, product in enumerate(random.sample(SAMPLE_PRODUCTS, min(6, len(SAMPLE_PRODUCTS)))):
            stock = random.randint(0, 500)
            status = 'Out of Stock' if stock == 0 else ('Low Stock' if stock < 50 else 'In Stock')

            rows.append({
                'id': str(i + 1),
                'name': product,
                'category': random.choice(SAMPLE_CATEGORIES),
                'price': round(random.uniform(29.99, 399.99), 2),
                'stock': stock,
                'status': status
            })

        table_data = {
            'columns': [
                {'key': 'name', 'label': 'Product Name', 'sortable': True},
                {'key': 'category', 'label': 'Category', 'sortable': True},
                {'key': 'price', 'label': 'Price', 'sortable': True},
                {'key': 'stock', 'label': 'Stock', 'sortable': True},
                {'key': 'status', 'label': 'Status', 'sortable': False}
            ],
            'rows': rows
        }
        
        logger.info(f"📊 Generated table with {len(table_data['columns'])} columns and {len(table_data['rows'])} rows")
        return table_data


# Convenience function for quick widget generation
def generate_widget(widget_type: str, variant: str = None, **kwargs) -> Optional[Dict[str, Any]]:
    """
    Quick widget generation by type.

    Args:
        widget_type: The widget type string
        variant: Optional variant (for chart type)
        **kwargs: Additional parameters (e.g., location for weather)

    Returns:
        Generated widget data or None
    """
    intent = {'type': widget_type, 'variant': variant, **kwargs}
    return WidgetDataGenerator.generate(intent)
