from __future__ import annotations

from uuid import UUID

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from apps.pipelines.models import PipelineExecution
from apps.pipelines.realtime import execution_group_name


class ExecutionConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        raw_execution_id = self.scope["url_route"]["kwargs"].get("execution_id")

        try:
            self.execution_id = UUID(str(raw_execution_id))
        except (TypeError, ValueError):
            await self.accept()
            await self.send_json(
                {
                    "type": "connection_error",
                    "message": "Invalid execution id.",
                }
            )
            await self.close(code=4400)
            return

        if not await self.execution_exists(self.execution_id):
            await self.accept()
            await self.send_json(
                {
                    "type": "connection_error",
                    "message": "Execution not found.",
                }
            )
            await self.close(code=4404)
            return

        self.group_name = execution_group_name(self.execution_id)
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send_json(
            {
                "type": "connection_established",
                "execution_id": str(self.execution_id),
            }
        )

    async def disconnect(self, close_code):
        group_name = getattr(self, "group_name", None)
        if group_name:
            await self.channel_layer.group_discard(group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        await self.send_json(
            {
                "type": "heartbeat",
                "execution_id": str(self.execution_id),
            }
        )

    async def execution_event(self, event):
        await self.send_json(event["payload"])

    @database_sync_to_async
    def execution_exists(self, execution_id: UUID) -> bool:
        return PipelineExecution.objects.filter(id=execution_id).exists()
