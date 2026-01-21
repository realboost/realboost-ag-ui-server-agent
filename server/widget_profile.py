"""
Widget Profile
Provides metadata about all available widgets and their capabilities
"""

# Widget catalog with detailed information
WIDGET_CATALOG = {
    "weather": {
        "id": "weather",
        "name": "Weather",
        "icon": "☀️",
        "category": "other_tools",
        "description": "Check current weather and 7-day forecast",
        "commands": ["weather", "what's the weather", "forecast"],
        "capabilities": [
            "Real-time weather conditions",
            "7-day forecast",
            "Temperature, humidity, wind speed",
            "Location-based weather data"
        ],
        "example_queries": [
            "What's the weather?",
            "Show me the weather",
            "weather forecast"
        ],
        "status": "live"
    },
    "chart": {
        "id": "chart",
        "name": "Sales Chart",
        "icon": "📊",
        "category": "analytics",
        "description": "View sales performance with interactive charts",
        "commands": ["chart", "sales chart", "show me sales chart"],
        "capabilities": [
            "Line, bar, and area chart variants",
            "Monthly revenue and profit trends",
            "Sales performance visualization",
            "Summary statistics"
        ],
        "example_queries": [
            "Show me sales chart",
            "chart",
            "sales performance"
        ],
        "status": "live"
    },
    "stats": {
        "id": "stats",
        "name": "Dashboard Stats",
        "icon": "📈",
        "category": "analytics",
        "description": "Key metrics: revenue, clients, deals, conversion",
        "commands": ["stats", "dashboard stats", "show me stats"],
        "capabilities": [
            "Total revenue tracking",
            "Active client count",
            "Closed deals metrics",
            "Conversion rate analysis",
            "Trend indicators"
        ],
        "example_queries": [
            "Show me stats",
            "dashboard stats",
            "key metrics"
        ],
        "status": "live"
    },
    "table": {
        "id": "table",
        "name": "Listings Table",
        "icon": "📑",
        "category": "analytics",
        "description": "View active listings in organized table",
        "commands": ["table", "listings table", "show listings table"],
        "capabilities": [
            "Active property listings",
            "Price and status information",
            "Days on market tracking",
            "Sortable columns"
        ],
        "example_queries": [
            "Show listings table",
            "table",
            "active listings"
        ],
        "status": "live"
    },
    "poll": {
        "id": "poll",
        "name": "Create Poll",
        "icon": "📋",
        "category": "scheduling",
        "description": "Create polls for client preferences",
        "commands": ["poll", "create a poll", "create poll"],
        "capabilities": [
            "Multiple choice polls",
            "Vote count tracking",
            "Client preference gathering",
            "Meeting time selection"
        ],
        "example_queries": [
            "Create a poll",
            "poll",
            "schedule poll"
        ],
        "status": "live"
    },
    "calendar": {
        "id": "calendar",
        "name": "Calendar",
        "icon": "📅",
        "category": "scheduling",
        "description": "View this week's schedule and appointments",
        "commands": ["calendar", "show my calendar", "schedule"],
        "capabilities": [
            "Weekly calendar view",
            "Appointments and events",
            "Open houses, closings, showings",
            "Client meetings tracking"
        ],
        "example_queries": [
            "Show my calendar",
            "calendar",
            "this week's schedule"
        ],
        "status": "live"
    },
    "opportunity_selection": {
        "id": "opportunity_selection",
        "name": "Select Opportunity",
        "icon": "🎯",
        "category": "opportunity_management",
        "description": "Browse and select from 15 client opportunities",
        "commands": ["select opportunity", "opportunities", "browse opportunities"],
        "capabilities": [
            "Browse 15 active opportunities",
            "Search by name, property, or stage",
            "Filter by stage (Lead, Qualified, Showing, Offer, Negotiation, Closing)",
            "Sort by value, date, probability, or name",
            "View detailed client information",
            "Expandable opportunity cards"
        ],
        "example_queries": [
            "Select opportunity",
            "show me opportunities",
            "browse opportunities"
        ],
        "status": "active",
        "stats": {
            "total_opportunities": 15,
            "active_stages": 6
        }
    },
    "opportunity_flow": {
        "id": "opportunity_flow",
        "name": "Create Opportunity",
        "icon": "➕",
        "category": "opportunity_management",
        "description": "Guided 4-step flow to create new opportunity",
        "commands": ["create opportunity", "create new opportunity", "new opportunity"],
        "capabilities": [
            "4-step guided creation flow",
            "Client information collection",
            "Property details entry",
            "Financial information tracking",
            "Commission calculation",
            "Progress visualization",
            "Data persistence across steps",
            "Review and confirm before creation"
        ],
        "example_queries": [
            "Create new opportunity",
            "create opportunity",
            "new opportunity"
        ],
        "status": "active",
        "flow_steps": 4
    },
    "help": {
        "id": "help",
        "name": "Help & Widget Menu",
        "icon": "🎯",
        "category": "system",
        "description": "Interactive widget launcher with all available tools",
        "commands": ["help", "widgets", "commands"],
        "capabilities": [
            "View all available widgets",
            "Organized by category",
            "Clickable widget cards",
            "Quick action launcher",
            "Widget descriptions and examples"
        ],
        "example_queries": [
            "help",
            "show me widgets",
            "what can you do"
        ],
        "status": "live"
    }
}

# Category definitions
CATEGORIES = {
    "analytics": {
        "name": "Analytics & Reports",
        "icon": "📊",
        "description": "Sales charts, statistics, and data visualization",
        "widgets": ["chart", "stats", "table"]
    },
    "opportunity_management": {
        "name": "Opportunity Management",
        "icon": "🏡",
        "description": "Browse, select, and create client opportunities",
        "widgets": ["opportunity_selection", "opportunity_flow"]
    },
    "scheduling": {
        "name": "Scheduling & Events",
        "icon": "📅",
        "description": "Calendar management and event scheduling",
        "widgets": ["calendar", "poll"]
    },
    "other_tools": {
        "name": "Other Tools",
        "icon": "🌤️",
        "description": "Weather and additional utilities",
        "widgets": ["weather"]
    },
    "system": {
        "name": "System",
        "icon": "⚙️",
        "description": "Help and system commands",
        "widgets": ["help"]
    }
}


def get_widget_profile():
    """Get complete widget profile with all widgets and categories"""
    return {
        "version": "1.0.0",
        "total_widgets": len(WIDGET_CATALOG),
        "categories": CATEGORIES,
        "widgets": WIDGET_CATALOG,
        "statistics": {
            "total_capabilities": sum(len(w["capabilities"]) for w in WIDGET_CATALOG.values()),
            "total_commands": sum(len(w["commands"]) for w in WIDGET_CATALOG.values()),
            "active_widgets": sum(1 for w in WIDGET_CATALOG.values() if w["status"] in ["live", "active"])
        }
    }


def get_widget_by_id(widget_id):
    """Get a specific widget by ID"""
    return WIDGET_CATALOG.get(widget_id)


def get_widgets_by_category(category):
    """Get all widgets in a specific category"""
    if category not in CATEGORIES:
        return None
    
    widget_ids = CATEGORIES[category]["widgets"]
    return {
        "category": CATEGORIES[category],
        "widgets": [WIDGET_CATALOG[wid] for wid in widget_ids if wid in WIDGET_CATALOG]
    }


def search_widgets(query):
    """Search widgets by query string"""
    query_lower = query.lower()
    results = []
    
    for widget_id, widget in WIDGET_CATALOG.items():
        # Search in name, description, commands, capabilities
        searchable_text = " ".join([
            widget["name"],
            widget["description"],
            *widget["commands"],
            *widget["capabilities"],
            *widget["example_queries"]
        ]).lower()
        
        if query_lower in searchable_text:
            results.append(widget)
    
    return results
