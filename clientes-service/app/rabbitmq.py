import json
import logging
import aio_pika
from .config import settings

logger = logging.getLogger(__name__)
EXCHANGE_NAME = "microservicios"

async def publish_event(routing_key: str, body: dict) -> None:
    try:
        connection = await aio_pika.connect_robust(settings.rabbitmq_url)
        async with connection:
            channel = await connection.channel()
            exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True)
            message = aio_pika.Message(
                body=json.dumps(body, ensure_ascii=False).encode(),
                content_type="application/json",
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            )
            await exchange.publish(message, routing_key=routing_key)
            logger.info(f"📨 Evento [{routing_key}] publicado")
    except Exception as exc:
        logger.error(f"❌ Error RabbitMQ: {exc}")

async def get_rabbitmq_channel():
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    try:
        yield channel
    finally:
        await connection.close()
