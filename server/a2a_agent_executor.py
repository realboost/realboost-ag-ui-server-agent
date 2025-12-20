"""
A2A Agent Executor for Simple RAG Agent
Implements the AgentExecutor interface required by the A2A SDK
"""

import json
from typing import Dict, Any

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.utils import new_agent_text_message, get_message_text, new_text_artifact
from a2a.types import TaskArtifactUpdateEvent

from .simple_rag_agent import SimpleRAGAgent


class OrchestratorAgentExecutor(AgentExecutor):
    """
    Agent executor that wraps SimpleRAGAgent for A2A SDK compatibility
    """
    
    def __init__(self):
        self.agent = SimpleRAGAgent()

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Execute the RAG agent and return results via event queue"""
        import logging
        import traceback
        
        logger = logging.getLogger(__name__)
        
        try:
            logger.info("🚀 A2A Agent Executor: Starting RAG agent execution")
            
            # Extract message text from context using A2A SDK utilities
            from a2a.utils import get_message_text
            
            message_text = ""
            if context.message:
                message_text = get_message_text(context.message)
                logger.info(f"📝 Extracted message text: {message_text[:100]}...")
            
            # If no message found, use a default
            if not message_text.strip():
                message_text = "Hello"
                logger.warning("⚠️ No message text found, using default")
            
            logger.info("🔄 Starting SimpleRAGAgent execution")
            
            # Build messages for the agent
            messages = [{"role": "user", "content": message_text}]
            
            # Generate response using RAG agent
            response_text = await self.agent.generate_response(messages)
            
            logger.info(f"✅ Agent execution completed ({len(response_text)} chars)")
            
            # Send response as an artifact
            artifact = new_text_artifact(
                name="agent_response",
                text=response_text,
                description="RAG agent response"
            )
            
            artifact_event = TaskArtifactUpdateEvent(
                artifact=artifact,
                context_id=context.context_id or "",
                task_id=context.task_id or "",
                last_chunk=True  # This is the final chunk
            )
            
            await event_queue.enqueue_event(artifact_event)
            logger.info("✅ Response artifact sent")
            
            # Send completion status
            from a2a.types import TaskStatusUpdateEvent, TaskStatus
            completion_event = TaskStatusUpdateEvent(
                status=TaskStatus(state="completed"),
                context_id=context.context_id or "",
                task_id=context.task_id or "",
                final=True
            )
            await event_queue.enqueue_event(completion_event)
            logger.info("✅ Task marked as completed")
            
        except Exception as e:
            logger.exception(f"❌ Agent execution failed: {e}")
            
            error_message = f"Agent execution failed: {str(e)}\n\nTraceback:\n{traceback.format_exc()}"
            await event_queue.enqueue_event(new_agent_text_message(error_message))

    async def cancel(
        self, 
        context: RequestContext, 
        event_queue: EventQueue
    ) -> None:
        """Cancel the current execution"""
        cancel_message = "Agent execution cancelled"
        await event_queue.enqueue_event(new_agent_text_message(cancel_message))