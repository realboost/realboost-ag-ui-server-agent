"""
A2A Agent Executor for the Orchestrator
Implements the AgentExecutor interface required by the A2A SDK
"""

import json
from typing import Dict, Any

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.utils import new_agent_text_message, get_message_text, new_text_artifact
from a2a.types import TaskArtifactUpdateEvent

from .workflow_orchestrator import DynamicOrchestrator


class OrchestratorAgentExecutor(AgentExecutor):
    """
    Agent executor that wraps our DynamicOrchestrator for A2A SDK compatibility
    """
    
    def __init__(self):
        self.orchestrator = DynamicOrchestrator()

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """Execute the orchestrator workflow and stream results via event queue"""
        import logging
        import traceback
        
        logger = logging.getLogger(__name__)
        
        try:
            logger.info("🚀 A2A Agent Executor: Starting workflow execution with STREAMING")
            
            # Extract message text from context using A2A SDK utilities
            from a2a.utils import get_message_text
            
            message_text = ""
            if context.message:
                message_text = get_message_text(context.message)
                logger.info(f"📝 Extracted message text: {message_text[:100]}...")
            
            # If no message found, use a default
            if not message_text.strip():
                message_text = "Execute workflow"
                logger.warning("⚠️ No message text found, using default")
            
            logger.info("🔄 Starting DynamicOrchestrator STREAMING execution")
            
            # Stream the workflow execution and send each message as an artifact
            message_count = 0
            all_messages = []
            
            async for chat_message in self.orchestrator.execute_workflow_with_input_stream(message_text):
                message_count += 1
                
                # Extract text from ChatMessage
                if hasattr(chat_message, 'text'):
                    message_text_content = chat_message.text
                else:
                    message_text_content = str(chat_message)
                
                # Store for final summary
                all_messages.append(message_text_content)
                
                logger.info(f"📤 Streaming message #{message_count} ({len(message_text_content)} chars)")
                
                # Send each message as an artifact chunk
                artifact = new_text_artifact(
                    name=f"workflow_chunk_{message_count}",
                    text=message_text_content,
                    description=f"Workflow result chunk {message_count}"
                )
                
                # Send as artifact update (not the final one yet)
                artifact_event = TaskArtifactUpdateEvent(
                    artifact=artifact,
                    context_id=context.context_id or "",
                    task_id=context.task_id or "",
                    last_chunk=False  # More chunks may follow
                )
                
                await event_queue.enqueue_event(artifact_event)
                logger.info(f"✅ Streamed chunk #{message_count}")
            
            logger.info(f"✅ Streaming completed: {message_count} message(s) sent")
            
            # Send final artifact with complete result
            if all_messages:
                final_text = "\n\n".join(all_messages)
                final_artifact = new_text_artifact(
                    name="workflow_result",
                    text=final_text,
                    description="Complete workflow result"
                )
                
                final_artifact_event = TaskArtifactUpdateEvent(
                    artifact=final_artifact,
                    context_id=context.context_id or "",
                    task_id=context.task_id or "",
                    last_chunk=True  # This is the final chunk
                )
                
                await event_queue.enqueue_event(final_artifact_event)
                logger.info("✅ Final artifact sent")
            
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
            logger.exception(f"❌ Workflow execution failed: {e}")
            
            error_message = f"Workflow execution failed: {str(e)}\n\nTraceback:\n{traceback.format_exc()}"
            await event_queue.enqueue_event(new_agent_text_message(error_message))

    async def cancel(
        self, 
        context: RequestContext, 
        event_queue: EventQueue
    ) -> None:
        """Cancel the current execution"""
        cancel_message = "Workflow execution cancelled"
        await event_queue.enqueue_event(new_agent_text_message(cancel_message))