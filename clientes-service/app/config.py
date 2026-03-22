from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "mysql+aiomysql://clientes_user:clientes_pass@localhost:3306/clientes_db"
    rabbitmq_url: str = "amqp://admin:admin1234@localhost:5672/"
    pedidos_service_url: str = "http://localhost:8001"
    service_port: int = 8000
    class Config:
        env_file = ".env"

settings = Settings()
