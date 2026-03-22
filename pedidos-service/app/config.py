from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://pedidos_user:pedidos_pass@localhost:5432/pedidos_db"
    rabbitmq_url: str = "amqp://admin:admin1234@localhost:5672/"
    clientes_service_url: str = "http://localhost:8000"
    service_port: int = 8001
    class Config:
        env_file = ".env"

settings = Settings()
