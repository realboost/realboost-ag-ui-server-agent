"""
Simple RAG Agent with AG-UI Protocol Support
Direct Azure OpenAI integration without workflow orchestration
"""

import logging
import asyncio
from typing import AsyncIterator, List, Dict
from openai import AzureOpenAI

from .config import get_config

logger = logging.getLogger(__name__)


class SimpleRAGAgent:
    """Simple RAG agent using Azure OpenAI directly"""
    
    def __init__(self):
        self.config = get_config()
        self._client = None
        logger.info("✅ Simple RAG Agent initialized")
    
    def _get_client(self) -> AzureOpenAI:
        """Get or create Azure OpenAI client"""
        if self._client is None:
            if not self.config.llm_endpoint or not self.config.llm_key:
                raise ValueError("Azure OpenAI configuration missing. Set LLM_ENDPOINT and LLM_KEY environment variables.")
            
            self._client = AzureOpenAI(
                azure_endpoint=self.config.llm_endpoint,
                api_key=self.config.llm_key,
                api_version=self.config.llm_version or "2024-10-21"
            )
            logger.info("✅ Azure OpenAI client initialized")
        return self._client
    
    async def stream_response(self, messages: List[Dict[str, str]]) -> AsyncIterator[str]:
        """
        Stream responses from Azure OpenAI
        
        Args:
            messages: List of conversation messages with role and content
            
        Yields:
            Text chunks for streaming
        """
        try:
            client = self._get_client()
            
            # Build system message
            system_message = {
                "role": "system",
                "content": (
                    "You are an intelligent AI assistant powered by the EY.ai AG-UI Server Agent. "
                    "Provide helpful, accurate, and concise responses. "
                    "You can help with analysis, writing, coding, and general questions."
                )
            }
            
            # Combine system message with user messages
            all_messages = [system_message] + messages
            
            logger.info(f"🤖 Calling Azure OpenAI with {len(all_messages)} messages")
            
            # Create streaming completion
            stream = client.chat.completions.create(
                model=self.config.llm_deployment_name or "gpt-4o",
                messages=all_messages,
                stream=True,
                max_tokens=self.config.llm_max_tokens or 4000,
                temperature=self.config.llm_temperature or 0.7
            )
            
            # Stream the response chunks
            for chunk in stream:
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if delta and delta.content:
                        yield delta.content
                        await asyncio.sleep(0.001)  # Small delay for smoother streaming
            
            logger.info("✅ Azure OpenAI streaming completed")
            
        except Exception as e:
            logger.error(f"❌ Azure OpenAI error: {e}")
            error_message = f"I apologize, but I encountered an error: {str(e)}. Please check the server configuration."
            yield error_message
    
    async def generate_response(self, messages: List[Dict[str, str]]) -> str:
        """
        Generate a complete response (non-streaming)
        
        Args:
            messages: List of conversation messages
            
        Returns:
            Complete response text
        """
        try:
            client = self._get_client()
            
            system_message = {
                "role": "system",
                "content": (
                    "You are an intelligent AI assistant powered by the EY.ai AG-UI Server Agent. "
                    "Provide helpful, accurate, and concise responses."
                )
            }
            
            all_messages = [system_message] + messages
            
            response = client.chat.completions.create(
                model=self.config.llm_deployment_name or "gpt-4o",
                messages=all_messages,
                max_tokens=self.config.llm_max_tokens or 4000,
                temperature=self.config.llm_temperature or 0.7
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"❌ Error generating response: {e}")
            return f"Error: {str(e)}"
