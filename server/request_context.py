"""Custom RequestContextBuilder that derives related tasks from message metadata.

We cannot modify the upstream `SimpleRequestContextBuilder` in the a2a SDK,
so this builder looks for either:

  1. message.reference_task_ids (if the protobuf/spec eventually supports it), OR
  2. message.metadata["reference_task_ids"] where the value is either:
       - a comma separated list of task ids, or
       - a JSON array string, e.g. '["id1","id2"]'.

If found, it loads those tasks from the TaskStore and populates RequestContext.related_tasks.

The builder also extracts user_id and session_id from message metadata to support personalized RAG.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import List, Dict, Any, Optional

from a2a.server.agent_execution import RequestContext, RequestContextBuilder
from a2a.server.context import ServerCallContext
from a2a.server.tasks import TaskStore
from a2a.types import MessageSendParams, Task

logger = logging.getLogger(__name__)

# Extend RequestContext to include user_id and session_id
class AgentGatewayRequestContext(RequestContext):
    """Extended RequestContext that includes user_id and session_id for personalized RAG."""
    def __init__(
        self,
        request: MessageSendParams | None = None,
        task_id: str | None = None,
        context_id: str | None = None,
        task: Task | None = None,
        related_tasks: list[Task] | None = None,
        call_context: ServerCallContext | None = None,
        user_id: str = "system",
        session_id: str = "default"
    ) -> None:
        super().__init__(
            request=request,
            task_id=task_id,
            context_id=context_id,
            task=task,
            related_tasks=related_tasks,
            call_context=call_context,
        )
        self.user_id = user_id
        self.session_id = session_id


class AgentGatewayRequestContextBuilder(RequestContextBuilder):
    """Populate related tasks using metadata fallback.

    Order of precedence for discovering referenced task ids:
      1. params.message.reference_task_ids (if present)
      2. metadata key 'reference_task_ids' (comma separated or JSON array)
      
    Also extracts user_id and session_id from message metadata.
    """

    def __init__(self, task_store: TaskStore) -> None:
        self._task_store = task_store

    async def build(
        self,
        params: MessageSendParams | None = None,
        task_id: str | None = None,
        context_id: str | None = None,
        task: Task | None = None,
        context: ServerCallContext | None = None,
    ) -> AgentGatewayRequestContext:
        related_tasks: List[Task] | None = None
        user_id: str = "system"
        session_id: str = "default"

        if params and params.message and params.message.metadata:
            md = params.message.metadata or {}
            logger.info(f"Message metadata: {md}", extra={"role": "system"})
            
            # Extract user_id and session_id from metadata
            user_id = md.get("user_id", "system")
            session_id = md.get("session_id", "default") #TODO: remove later after testing redundancy
            logger.info(f"Extracted user_id: {user_id}, session_id: {session_id}", extra={"role": "system"})

            # Process reference task IDs
            referenced: list[str] = []
            if getattr(params.message, "reference_task_ids", None):  # type: ignore[attr-defined]
                referenced = list(params.message.reference_task_ids)  # type: ignore[attr-defined]
            else:
                referenced_str = md.get("referenced_task_ids", "")
                if referenced_str:
                    referenced = referenced_str.split(",")

            if referenced and self._task_store:
                tasks = await asyncio.gather(*[self._task_store.get(tid) for tid in referenced])
                related_tasks = [t for t in tasks if t is not None]

        return AgentGatewayRequestContext(
            request=params,
            task_id=task_id,
            context_id=context_id,
            task=task,
            related_tasks=related_tasks,
            call_context=context,
            user_id=user_id,
            session_id=session_id,
        )
