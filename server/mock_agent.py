"""
Mock Agent for Testing
Provides realistic responses without requiring OpenAI API
"""

import logging
import asyncio
from typing import AsyncGenerator, List, Dict

logger = logging.getLogger(__name__)


class MockAgent:
    """Mock agent that provides realistic responses for testing"""
    
    def __init__(self):
        logger.info("✅ Mock Agent initialized (no API required)")
    
    async def stream_response(self, messages: List[Dict]) -> AsyncGenerator[str, None]:
        """
        Stream a mock response word-by-word
        Provides realistic real estate focused responses based on keywords
        """
        user_msg = messages[-1]["content"].lower() if messages else "hello"
        
        # Mock responses based on keywords
        if "weather" in user_msg or "☀️" in user_msg:
            response = "🌤️ Looking at the current weather data for Austin, TX: It's a beautiful 72°F with clear skies! The forecast shows sunny conditions throughout the week with temperatures ranging from 68-75°F. Perfect weather for open houses and property showings!"
        
        elif "market" in user_msg or "trend" in user_msg or "📈" in user_msg:
            response = "📊 Current market analysis for your area: The real estate market is showing strong activity with homes selling 8% faster than last month. Average listing prices are up 3.2% year-over-year. Inventory is moderate with 2.4 months of supply. It's a balanced market favoring motivated sellers. Properties priced competitively are receiving multiple offers within the first week."
        
        elif "property" in user_msg or "listing" in user_msg or "home" in user_msg:
            response = "🏡 I found 24 active properties in your portfolio! Here are some highlights: 3 new listings added this week, 12 pending offers under review, 5 properties scheduled for open houses this weekend, and 4 closings scheduled for next week. Your top performing listing at 123 Oak Street has generated 47 inquiries and 12 showing requests. Would you like detailed analytics on any specific property?"
        
        elif "rate" in user_msg or "interest" in user_msg or "mortgage" in user_msg:
            response = "💰 Current mortgage rate snapshot (updated today): 30-Year Fixed at 6.75% (↓0.15% from last week), 15-Year Fixed at 6.25%, 5/1 ARM at 5.95%. These rates are creating renewed buyer interest! Pre-approval recommendations: Encourage buyers to lock rates now as the Fed's recent signals suggest stability in Q1 2025."
        
        elif "calendar" in user_msg or "schedule" in user_msg or "appointment" in user_msg:
            response = "📅 Your schedule for this week: Today 2:00 PM - Open House at 123 Oak St, Wednesday 10:00 AM - Closing at 456 Elm Ave, Friday 3:00 PM - Property showing at 789 Maple Dr. You have 8 additional appointments scheduled including 3 buyer consultations and 2 listing presentations. Would you like me to send you the detailed calendar with all client contact information?"
        
        elif "sale" in user_msg or "revenue" in user_msg or "performance" in user_msg:
            response = "💵 Sales performance update: Year-to-date total sales: $12.4M across 42 closed transactions. This represents a 23% increase compared to last year. Average sale price: $295,238. Your commission earnings: $372,000 YTD. Top performing month: November with $2.1M in closings. Current pipeline value: $8.7M in pending transactions."
        
        elif "client" in user_msg or "buyer" in user_msg or "seller" in user_msg:
            response = "👥 Client portfolio overview: You have 67 active clients in your database. 24 are active sellers with listings, 31 are qualified buyers currently searching, and 12 are past clients for follow-up. This week's priorities: 5 new buyer consultations scheduled, 3 listing presentations to prepare, and 8 clients requiring status updates on their transactions."
        
        elif "analytics" in user_msg or "dashboard" in user_msg or "report" in user_msg:
            response = "📊 Analytics Dashboard Summary: Active Listings: 24 properties | Total Sales YTD: $12.4M | Pending Offers: 12 | Average Days on Market: 18 days | This Week's Showings: 23 scheduled | Open Houses: 5 planned | Conversion Rate: 34% (buyers to offers) | Client Satisfaction Score: 4.8/5.0 stars"
        
        elif "help" in user_msg or "widgets" in user_msg or "commands" in user_msg:
            # Don't send text response, just trigger the help widget
            response = ""  # Empty string instead of None to avoid split() error
        
        elif "hello" in user_msg or "hi" in user_msg or "hey" in user_msg:
            response = "👋 Hello! I'm your RealBoost AI assistant, here to help with all your real estate needs. I can provide market insights, property analytics, schedule management, rate updates, client information, and more. Type 'help' to see all available widgets and commands!"
        
        else:
            response = f"I received your question: '{messages[-1]['content']}'. As your RealBoost AI agent, I'm here to help with property listings, market analysis, scheduling, rate information, client management, and sales performance. Type 'help' to see all available widgets and commands, or tell me what you'd like to know about!"
        
        # Stream word by word for realistic effect
        words = response.split()
        for i, word in enumerate(words):
            yield word + (" " if i < len(words) - 1 else "")
            await asyncio.sleep(0.04)  # 40ms per word for natural reading pace
        
        logger.info(f"✅ Mock response completed: {len(words)} words streamed")
