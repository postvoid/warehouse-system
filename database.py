from sqlalchemy import create_engine
from contextlib import contextmanager
from sqlalchemy.orm import sessionmaker
import logging
from models import Base

logger = logging.getLogger(__name__)


class DatabaseManager:

    def __init__(self, database_url: str = "sqlite:///warehouse.db"):
        self.database_url = database_url
        self.engine = create_engine(
            database_url, connect_args={"check_same_thread": False}, echo=True
        )
        self.SessionLocal = sessionmaker(autoflush=True, bind=self.engine)
        logger.info(f"База данных инициализирована: {database_url}")

    def create_tables(self):
        """Создание всех таблиц"""
        Base.metadata.create_all(self.engine)
        logger.info("Таблицы созданы")

    @contextmanager
    def session_scope(self):
        """Контекстный менеджер для автоматического управления сессиями"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
            logging.info("Transaction committed successfully")
        except Exception as e:
            session.rollback()
            logging.error(f"Transaction rolled back due to error: {e}")
            raise
        finally:
            session.close()
            logging.info("Session closed")
