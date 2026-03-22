import asyncio
import json
import logging
import aio_pika
from .config import settings

logger = logging.getLogger(__name__)
EXCHANGE_NAME = "microservicios"
QUEUE_NAME = "clientes.pedidos_events"
ROUTING_KEY = "pedidos.*"

async def on_message(message: aio_pika.IncomingMessage) -> None:
    async with message.process():
        try:
            body = json.loads(message.body.decode())
            tipo = body.get("tipo", "desconocido")
            logger.info(f"📩 Evento recibido [{message.routing_key}]: {body}")
            if tipo == "pedido_creado":
                logger.info(f"✅ Nuevo pedido #{body.get('pedido_id')} para cliente {body.get('cliente_id')}")
            elif tipo == "pedido_cancelado":
                logger.info(f"❌ Pedido #{body.get('pedido_id')} cancelado")
        except Exception as exc:
            logger.error(f"Error procesando mensaje: {exc}")

async def start_consumer() -> None:
    logger.info("🔌 Conectando consumidor RabbitMQ (Clientes)...")
    try:
        connection = await aio_pika.connect_robust(settings.rabbitmq_url)
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=10)
        exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True)
        queue = await channel.declare_queue(QUEUE_NAME, durable=True)
        await queue.bind(exchange, routing_key=ROUTING_KEY)
        logger.info(f"👂 Escuchando '{QUEUE_NAME}'")
        await queue.consume(on_message)
        await asyncio.Future()
    except asyncio.CancelledError:
        logger.info("Consumidor Clientes detenido.")
    except Exception as exc:
        logger.error(f"Error en consumidor: {exc}")
