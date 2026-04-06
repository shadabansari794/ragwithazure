from __future__ import annotations

from collections.abc import Callable
from typing import Any

from azure.servicebus import ServiceBusClient, ServiceBusMessage

from rag_app.azure_services.identity import build_service_bus_fqdn
from rag_app.models import IngestionMessage


class ServiceBusAdapter:
    def __init__(self, client: ServiceBusClient, queue_name: str) -> None:
        self._client = client
        self._queue_name = queue_name

    def enqueue_ingestion(self, message: IngestionMessage) -> None:
        with self._client.get_queue_sender(queue_name=self._queue_name) as sender:
            sender.send_messages(ServiceBusMessage(message.model_dump_json()))

    def consume_ingestion_messages(
        self,
        handler: Callable[[IngestionMessage], None],
        max_messages: int = 5,
        wait_time_seconds: int = 10,
    ) -> int:
        processed = 0
        with self._client.get_queue_receiver(queue_name=self._queue_name, max_wait_time=wait_time_seconds) as receiver:
            messages = receiver.receive_messages(max_message_count=max_messages, max_wait_time=wait_time_seconds)
            for raw in messages:
                try:
                    msg = self.parse_ingestion_message(raw)
                    handler(msg)
                    receiver.complete_message(raw)
                    processed += 1
                except Exception:
                    receiver.abandon_message(raw)
                    raise
        return processed

    def parse_ingestion_message(self, raw_message: Any) -> IngestionMessage:
        payload = b"".join(bytes(part) for part in raw_message.body).decode("utf-8")
        return IngestionMessage.model_validate_json(payload)


def create_service_bus_adapter(namespace: str, credential: object, queue_name: str) -> ServiceBusAdapter:
    fqdn = build_service_bus_fqdn(namespace)
    client = ServiceBusClient(fully_qualified_namespace=fqdn, credential=credential)
    return ServiceBusAdapter(client=client, queue_name=queue_name)
