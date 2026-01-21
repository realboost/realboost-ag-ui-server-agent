# response_summarizer.py
"""
Response Summarizer: Handles summarization of multiple agent responses using a local summarizer agent
"""

import logging
from typing import List
from agent_framework import BaseAgent, ChatMessage, Role
from .orchestrator_models import AgentConfig, AgentType
from .agent_factory import AgentFactory
from .config import get_config

logger = logging.getLogger(__name__)


class ResponseSummarizer:
    """Handles summarization of multiple agent responses using a specialized local agent"""
    
    def __init__(self, agent_factory: AgentFactory):
        self.agent_factory = agent_factory
        self._summarizer_agent = None
    
    async def _get_summarizer_agent(self) -> BaseAgent:
        """Get or create the summarizer agent (lazy initialization)"""
        if self._summarizer_agent is None:
            self._summarizer_agent = await self._create_summarizer_agent()
        return self._summarizer_agent
    
    async def _create_summarizer_agent(self) -> BaseAgent:
        """Create a specialized summarizer agent for processing multiple agent responses"""
        
        # Get configuration
        config = get_config()
        
        # Get summarizer instructions and description from configuration
        summarizer_instructions = config.summarizer_system_prompt_template
        agent_description = config.summarizer_agent_description

        # log the instructions being used
        logger.info(f"Summarizer Instructions: {summarizer_instructions}")

        # log the agent description being used
        logger.info(f"Summarizer Agent Description: {agent_description}")
        
        summarizer_config = AgentConfig(
            id="summarizer",
            name="SummarizerAgent",
            type=AgentType.LOCAL_AGENT,
            instructions=summarizer_instructions,
            description=agent_description,
            url="",  # Not needed for local agent
            timeout=60,
            retry_count=2
        )
        
        return await self.agent_factory._create_local_agent(summarizer_config)
    
    def _extract_text_from_messages(self, result_messages: List[ChatMessage]) -> str:
        """Extract text from ChatMessage objects without summarization"""
        final_result = ""
        if result_messages:
            text_results = []
            for msg in result_messages:
                if isinstance(msg, ChatMessage):
                    # Extract text from ChatMessage
                    if hasattr(msg, 'text') and msg.text:
                        text_results.append(msg.text)
                    elif hasattr(msg, 'contents') and msg.contents:
                        # Extract text from contents if available
                        for content in msg.contents:
                            # Only TextContent has text attribute
                            if hasattr(content, 'text'):
                                text_results.append(getattr(content, 'text', str(content)))
                            else:
                                text_results.append(str(content))
                    else:
                        text_results.append(str(msg))
                else:
                    text_results.append(str(msg))
            final_result = "\n".join(text_results)
        return final_result
    
    async def summarize_responses(self, result_messages: List[ChatMessage]) -> str:
        """Use summarizer agent to process and summarize all agent responses"""
        if not result_messages:
            return ""
        
        try:
            # Get summarizer agent
            summarizer_agent = await self._get_summarizer_agent()
            
            # Prepare input for summarizer - combine all messages with separators
            messages_text = []
            for i, msg in enumerate(result_messages, 1):
                if isinstance(msg, ChatMessage):
                    if hasattr(msg, 'text') and msg.text:
                        messages_text.append(f"=== Agent Response {i} ===\n{msg.text}")
                    else:
                        messages_text.append(f"=== Agent Response {i} ===\n{str(msg)}")
                else:
                    messages_text.append(f"=== Agent Response {i} ===\n{str(msg)}")
            
            combined_input = "\n\n".join(messages_text)
            
            # Create input message for summarizer
            summary_input = f"Combined responses from Agent:\n\n{combined_input}"
            
            # Use summarizer agent to process the combined responses
            # Note: We'll need to determine the correct method to call on the agent
            # For now, let's assume it's similar to other agents and try different approaches
            
            try:
                # Try different methods to invoke the agent safely
                summary_response = None
                
                if hasattr(summarizer_agent, 'invoke') and callable(getattr(summarizer_agent, 'invoke')):
                    summary_response = await getattr(summarizer_agent, 'invoke')(summary_input)
                elif hasattr(summarizer_agent, 'run') and callable(getattr(summarizer_agent, 'run')):
                    summary_message = ChatMessage(role=Role.USER, text=summary_input)
                    summary_response = await getattr(summarizer_agent, 'run')([summary_message])
                elif hasattr(summarizer_agent, 'process') and callable(getattr(summarizer_agent, 'process')):
                    summary_response = await getattr(summarizer_agent, 'process')(summary_input)
                else:
                    # If we can't find the right method, log available methods for debugging
                    available_methods = [method for method in dir(summarizer_agent) if not method.startswith('_') and callable(getattr(summarizer_agent, method, None))]
                    logger.warning(f"Available summarizer agent methods: {available_methods}")
                    raise AttributeError("Could not find appropriate method to invoke summarizer agent")
                
                if summary_response is None:
                    raise ValueError("Summarizer agent returned None response")
                
                # Extract summarized text from response
                if hasattr(summary_response, 'text') and summary_response.text:
                    return summary_response.text
                elif hasattr(summary_response, 'contents') and summary_response.contents:
                    # Extract from contents if available
                    summary_parts = []
                    for content in summary_response.contents:
                        if hasattr(content, 'text'):
                            summary_parts.append(content.text)
                        else:
                            summary_parts.append(str(content))
                    return "\n".join(summary_parts)
                else:
                    return str(summary_response)
                    
            except Exception as invoke_error:
                logger.exception(f"Error invoking summarizer agent: {invoke_error}")
                raise invoke_error
                
        except Exception as e:
            logger.exception(f"Error during summarization: {e}")
            # Fallback to basic extraction if summarization fails
            logger.info("Falling back to basic text extraction")
            return self._extract_text_from_messages(result_messages)
    
    def extract_text_only(self, result_messages: List[ChatMessage]) -> str:
        """Extract text from messages without summarization (fallback method)"""
        return self._extract_text_from_messages(result_messages)