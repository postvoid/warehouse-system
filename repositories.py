from typing import List, Optional, TypeVar, Generic, Type, Dict, Any
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload
from models import (
    BaseModel,
    Product,
    Warehouse,
    Inventory,
    Operation,
    ProductCategory,
    OperationType,
    OperationStatus,
)
import logging

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class BaseRepository(Generic[T]):

    def __init__(self, model: Type[T], session: Session) -> None:
        self.model = model
        self.session = session

    def get_by_id(self, id: int) -> Optional[T]:
        try:
            return self.session.query(self.model).filter(self.model.id == id).first()
        except Exception as e:
            logger.error(
                f"Ошибка при получении объекта {self.model.__name__} по ID {id}: {e}"
            )
            return None

    def get_all(self) -> List[T]:
        try:
            return self.session.query(self.model).all()
        except Exception as e:
            logger.error(
                f"Ошибка при получении всех объектов {self.model.__name__}: {e}"
            )
            return []

    def create(self, **kwargs) -> Optional[T]:
        try:
            obj = self.model(**kwargs)
            self.session.add(obj)
            return obj
        except Exception as e:
            logger.error(f"Ошибка при создании объекта {self.model.__name__}: {e}")
            self.session.rollback()
            return None

    def update(self, id: int, **kwargs) -> Optional[T]:
        try:
            obj = self.get_by_id(id)
            if not obj:
                return None
            for key, value in kwargs.items():
                if hasattr(obj, key):
                    setattr(obj, key, value)
            return obj
        except Exception as e:
            logger.error(f"Ошибка при обновлении объекта {self.model.__name__}: {e}")
            return None

    def delete(self, id: int) -> bool:
        try:
            obj = self.get_by_id(id)
            if obj:
                self.session.delete(obj)
                return True
            return False
        except Exception as e:
            logger.error(
                f"Ошибка при удалении объекта {self.model.__name__} по ID {id}: {e}"
            )
            return False

    def filter_by(self, **filters) -> List[T]:
        try:
            query = self.session.query(self.model)
            for key, value in filters.items():
                if hasattr(self.model, key):
                    query = query.filter(getattr(self.model, key) == value)
            return query.all()
        except Exception as e:
            logger.error(f"Ошибка при фильтрации {self.model.__name__}: {e}")
            return []

    def count(self) -> int:
        try:
            return self.session.query(self.model).count()
        except Exception as e:
            logger.error(f"Ошибка при подсчете {self.model.__name__}: {e}")
            return 0


class ProductRepository(BaseRepository[Product]):
    def __init__(self, session: Session) -> None:
        super().__init__(Product, session)

    def get_by_sku(self, sku: str) -> Optional[Product]:
        try:
            return self.session.query(Product).filter(Product.sku == sku).first()
        except Exception as e:
            logger.error(f"Ошибка при получении товара по SKU {sku}: {e}")
            return None

    def get_by_category(self, category: ProductCategory) -> List[Product]:
        return self.filter_by(category=category)

    def get_active_products(self) -> List[Product]:
        return self.filter_by(is_active=True)

    def search_by_name(self, name: str) -> List[Product]:
        try:
            return (
                self.session.query(Product)
                .filter(Product.name.ilike(f"%{name}%"))
                .all()
            )
        except Exception as e:
            logger.error(f"Ошибка при поиске товаров по имени {name}: {e}")
            return []


class WarehouseRepository(BaseRepository[Warehouse]):
    def __init__(self, session: Session) -> None:
        super().__init__(Warehouse, session)

    def get_active_warehouses(self) -> List[Warehouse]:
        return self.filter_by(is_active=True)

    def get_warehouses_with_capacity(
        self, min_available_capacity: float = 0
    ) -> List[Warehouse]:
        try:
            return (
                self.session.query(Warehouse)
                .filter(
                    (Warehouse.capacity - Warehouse.current_capacity)
                    >= min_available_capacity
                )
                .all()
            )
        except Exception as e:
            logger.error(f"Ошибка при получении складов с вместимостью: {e}")
            return []

    def get_warehouses_with_inventory(self) -> List[Warehouse]:
        try:
            return (
                self.session.query(Warehouse)
                .options(
                    joinedload(Warehouse.inventories).joinedload(Inventory.product)
                )
                .all()
            )
        except Exception as e:
            logger.error(f"Ошибка при получении складов с остатками: {e}")
            return []

    def get_warehouses_by_usage(
        self, max_usage_percent: float = 80.0
    ) -> List[Warehouse]:
        try:
            max_allowed_capacity = Warehouse.capacity * (max_usage_percent / 100)
            return (
                self.session.query(Warehouse)
                .filter(Warehouse.current_capacity <= max_allowed_capacity)
                .all()
            )
        except Exception as e:
            logger.error(f"Ошибка при получении складов по загрузке: {e}")
            return []

    def get_warehouse_utilization_stats(self) -> Dict[str, Any]:
        try:
            total_warehouses = self.count()

            valid_warehouses = (
                self.session.query(Warehouse)
                .filter(Warehouse.capacity.isnot(None), Warehouse.capacity > 0)
                .all()
            )

            if not valid_warehouses:
                return {
                    "total_warehouses": total_warehouses,
                    "warehouses_with_capacity": 0,
                    "avg_usage_percent": 0.0,
                    "max_usage_percent": 0.0,
                    "min_usage_percent": 0.0,
                }

            usage_percents = []
            for warehouse in valid_warehouses:
                usage_percent = (warehouse.current_capacity / warehouse.capacity) * 100
                usage_percents.append(usage_percent)
            return {
                "total_warehouses": total_warehouses,
                "warehouses_with_capacity": len(valid_warehouses),
                "avg_usage_percent": round(
                    sum(usage_percents) / len(usage_percents), 2
                ),
                "max_usage_percent": round(max(usage_percents), 2),
                "min_usage_percent": round(min(usage_percents), 2),
            }
        except Exception as e:
            logger.error(f"Ошибка при получении статистики складов: {e}")
            return {}

    def get_warehouse_by_name(self, name: str) -> Optional[Warehouse]:
        try:
            return self.session.query(Warehouse).filter(Warehouse.name == name).first()
        except Exception as e:
            logger.error(f"Ошибка при получении склада по имени '{name}': {e}")
            return None

    def search_warehouses(self, search_term: str) -> List[Warehouse]:
        try:
            return (
                self.session.query(Warehouse)
                .filter(
                    or_(
                        Warehouse.name.ilike(f"%{search_term}%"),
                        Warehouse.address.ilike(f"%{search_term}%"),
                    )
                )
                .all()
            )
        except Exception as e:
            logger.error(f"Ошибка при поиске складов по '{search_term}': {e}")
            return []

    def update_capacity(
        self, warehouse_id: int, new_capacity: float
    ) -> Optional[Warehouse]:
        try:
            if new_capacity < 0:
                raise ValueError("Вместимость не может быть отрицательной")

            warehouse = self.get_by_id(warehouse_id)
            if not warehouse:
                return None

            if new_capacity < warehouse.current_capacity:  # type: ignore
                raise ValueError(
                    "Новая вместимость не может быть меньше текущей загрузки"
                )

            warehouse.capacity = new_capacity  # type: ignore
            return warehouse

        except ValueError as e:
            logger.warning(f"Валидация не пройдена: {e}")
            return None
        except Exception as e:
            logger.error(f"Ошибка при обновлении склада {warehouse_id}: {e}")
            return None

    def get_warehouses_summary(self) -> Dict[str, Any]:
        """Получение общей сводки по складам."""
        try:
            total_warehouses = self.count()
            active_warehouses = len(self.get_active_warehouses())

            overfilled_warehouses = (
                self.session.query(Warehouse)
                .filter(Warehouse.current_capacity > Warehouse.capacity)
                .count()
            )

            warehouses_with_capacity = (
                self.session.query(Warehouse)
                .filter(Warehouse.capacity.isnot(None), Warehouse.capacity > 0)
                .all()
            )

            # Упрощенный расчет средней загрузки
            avg_usage = 0.0
            if warehouses_with_capacity:
                usage_sum = 0.0
                for warehouse in warehouses_with_capacity:
                    usage_percent = (
                        warehouse.current_capacity / warehouse.capacity
                    ) * 100
                    usage_sum += float(usage_percent)  # type: ignore
                avg_usage = usage_sum / len(warehouses_with_capacity)

            return {
                "total_warehouses": total_warehouses,
                "active_warehouses": active_warehouses,
                "inactive_warehouses": total_warehouses - active_warehouses,
                "overfilled_warehouses": overfilled_warehouses,
                "avg_usage_percent": round(avg_usage, 2),
                "warehouses_with_capacity": len(warehouses_with_capacity),
            }
        except Exception as e:
            logger.error(f"Ошибка при получении сводки по складам: {e}")
            return {
                "total_warehouses": 0,
                "active_warehouses": 0,
                "inactive_warehouses": 0,
                "overfilled_warehouses": 0,
                "avg_usage_percent": 0.0,
                "warehouses_with_capacity": 0,
            }


class InventoryRepository(BaseRepository[Inventory]):
    def __init__(self, session: Session) -> None:
        super().__init__(Inventory, session)

    def get_by_product_and_warehouse(
        self, product_id: int, warehouse_id: int
    ) -> Optional[Inventory]:
        try:
            return (
                self.session.query(Inventory)
                .filter(
                    Inventory.product_id == product_id,
                    Inventory.warehouse_id == warehouse_id,
                )
                .first()
            )
        except Exception as e:
            logger.error(
                f"Ошибка при получении остатков product={product_id}, warehouse={warehouse_id}: {e}"
            )
            return None

    def get_low_stock(self) -> List[Inventory]:
        """
        Получение товаров с низким остатком
        threshold_percent: процент от min_stock для определения критического уровня
        """
        try:
            # Получаем inventory, где quantity <= min_stock
            low_stock = (
                self.session.query(Inventory)
                .filter(Inventory.quantity <= Inventory.min_stock)
                .all()
            )

            # Дополнительно: товары, где min_stock = 0, но остаток маленький
            critical_stock = (
                self.session.query(Inventory)
                .filter(
                    Inventory.min_stock == 0,
                    Inventory.quantity > 0,
                    Inventory.quantity <= 10,  # условный порог
                )
                .all()
            )

            return list(set(low_stock + critical_stock))
        except Exception as e:
            logger.error(f"Ошибка при получении товаров с низким остатком: {e}")
            return []

    def get_overstocked(self) -> List[Inventory]:
        """Получение товаров с превышением максимального запаса"""
        try:
            return (
                self.session.query(Inventory)
                .filter(
                    Inventory.max_stock.isnot(None),
                    Inventory.quantity > Inventory.max_stock,
                )
                .all()
            )
        except Exception as e:
            logger.error(f"Ошибка при получении переполненных товаров: {e}")
            return []

    def get_by_product(self, product_id: int) -> List[Inventory]:
        """Получение всех записей inventory для конкретного товара"""
        try:
            return (
                self.session.query(Inventory)
                .filter(Inventory.product_id == product_id)
                .options(joinedload(Inventory.warehouse))
                .all()
            )
        except Exception as e:
            logger.error(f"Ошибка при получении остатков товара {product_id}: {e}")
            return []

    def get_by_warehouse(self, warehouse_id: int) -> List[Inventory]:
        """Получение всех записей inventory для конкретного склада"""
        try:
            return (
                self.session.query(Inventory)
                .filter(Inventory.warehouse_id == warehouse_id)
                .options(joinedload(Inventory.product))
                .all()
            )
        except Exception as e:
            logger.error(f"Ошибка при получении остатков склада {warehouse_id}: {e}")
            return []


class OperationRepository(BaseRepository[Operation]):
    def __init__(self, session: Session) -> None:
        super().__init__(Operation, session)

    def get_by_product(self, product_id: int) -> List[Operation]:
        """Получение всех операций для товара"""
        try:
            return (
                self.session.query(Operation)
                .filter(Operation.product_id == product_id)
                .order_by(Operation.created_at.desc())
                .all()
            )
        except Exception as e:
            logger.error(f"Ошибка при получении операций товара {product_id}: {e}")
            return []

    def get_by_warehouse(self, warehouse_id: int) -> List[Operation]:
        """Получение всех операций для склада"""
        try:
            return (
                self.session.query(Operation)
                .filter(Operation.warehouse_id == warehouse_id)
                .order_by(Operation.created_at.desc())
                .all()
            )
        except Exception as e:
            logger.error(f"Ошибка при получении операций склада {warehouse_id}: {e}")
            return []

    def get_by_type(self, operation_type: OperationType) -> List[Operation]:
        """Получение операций по типу"""
        return self.filter_by(operation_type=operation_type)

    def get_by_status(self, status: OperationStatus) -> List[Operation]:
        """Получение операций по статусу"""
        return self.filter_by(status=status)

    def get_pending_operations(self) -> List[Operation]:
        """Получение ожидающих операций"""
        return self.filter_by(status=OperationStatus.PENDING)
