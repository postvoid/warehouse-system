from typing import Dict, Any, cast
from sqlalchemy.orm import Session
import logging
from models import Operation, OperationType, OperationStatus
from repositories import (
    ProductRepository,
    WarehouseRepository,
    InventoryRepository,
    OperationRepository,
)
from exceptions import (
    InsufficientStockError,
    WarehouseFullError,
    ProductNotFoundError,
    WarehouseNotFoundError,
)

logger = logging.getLogger(__name__)


class WarehouseService:
    """Сервис для управления складскими операциями"""

    def __init__(self, session: Session):
        self.session = session
        self.product_repo = ProductRepository(session)
        self.warehouse_repo = WarehouseRepository(session)
        self.inventory_repo = InventoryRepository(session)
        self.operation_repo = OperationRepository(session)

    def _get_quantity(self, inventory) -> int:
        """Вспомогательный метод для получения количества как int"""
        if inventory is None:
            return 0
        # Приводим к int, игнорируя предупреждения Pyright
        return int(cast(Any, inventory.quantity))

    def _get_capacity(self, warehouse) -> float:
        """Вспомогательный метод для получения вместимости как float"""
        if warehouse is None:
            return 0.0
        # Приводим к float, игнорируя предупреждения Pyright
        return float(cast(Any, warehouse.current_capacity))

    def _get_available_capacity(self, warehouse) -> float:
        """Вспомогательный метод для получения доступной вместимости"""
        if warehouse is None:
            return 0.0
        # Используем свойство available_capacity
        return float(cast(Any, warehouse.available_capacity))

    def receive_product(
        self,
        product_id: int,
        warehouse_id: int,
        quantity: int,
        volume_per_unit: float = 1.0,
        notes: str = "",
    ) -> Operation:
        """
        Приход товара на склад

        Args:
            product_id: ID товара
            warehouse_id: ID склада
            quantity: количество
            volume_per_unit: объем одной единицы товара (для расчета загрузки склада)
            notes: примечания
        """
        # Проверяем существование товара и склада
        product = self.product_repo.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(f"Товар с ID {product_id} не найден")

        warehouse = self.warehouse_repo.get_by_id(warehouse_id)
        if warehouse is None:
            raise WarehouseNotFoundError(f"Склад с ID {warehouse_id} не найден")

        # Проверяем вместимость склада
        required_volume = quantity * volume_per_unit
        available_capacity = self._get_available_capacity(warehouse)

        # Явное сравнение с преобразованными значениями
        if required_volume > available_capacity:
            raise WarehouseFullError(warehouse_id, required_volume, available_capacity)

        # Получаем или создаем запись inventory
        inventory = self.inventory_repo.get_by_product_and_warehouse(
            product_id, warehouse_id
        )
        if inventory is None:
            # Создаем новую запись inventory
            inventory = self.inventory_repo.create(
                product_id=product_id, warehouse_id=warehouse_id, quantity=0
            )
            if inventory is None:
                raise RuntimeError("Не удалось создать запись inventory")
            self.session.flush()

        # Обновляем количество
        current_quantity = self._get_quantity(inventory)
        cast(Any, inventory).quantity = current_quantity + quantity  # type: ignore

        # Обновляем загрузку склада
        current_capacity = self._get_capacity(warehouse)
        cast(Any, warehouse).current_capacity = current_capacity + required_volume  # type: ignore

        # Создаем запись операции
        operation = self.operation_repo.create(
            operation_type=OperationType.RECEIPT,
            product_id=product_id,
            warehouse_id=warehouse_id,
            quantity=quantity,
            status=OperationStatus.COMPLETED,
            notes=notes,
        )

        if operation is None:
            raise RuntimeError("Не удалось создать операцию")

        logger.info(
            f"Приход: товар {product_id} на склад {warehouse_id}, "
            f"количество {quantity}, новый остаток {cast(Any, inventory).quantity}"
        )

        return operation

    def ship_product(
        self,
        product_id: int,
        warehouse_id: int,
        quantity: int,
        volume_per_unit: float = 1.0,
        notes: str = "",
    ) -> Operation:
        """
        Отгрузка товара со склада
        """
        # Проверяем существование товара и склада
        product = self.product_repo.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(f"Товар с ID {product_id} не найден")

        warehouse = self.warehouse_repo.get_by_id(warehouse_id)
        if warehouse is None:
            raise WarehouseNotFoundError(f"Склад с ID {warehouse_id} не найден")

        # Проверяем наличие товара
        inventory = self.inventory_repo.get_by_product_and_warehouse(
            product_id, warehouse_id
        )
        if inventory is None:
            raise InsufficientStockError(product_id, warehouse_id, quantity, 0)

        # Проверяем количество
        current_quantity = self._get_quantity(inventory)
        if current_quantity < quantity:
            raise InsufficientStockError(
                product_id, warehouse_id, quantity, current_quantity
            )

        # Обновляем количество
        cast(Any, inventory).quantity = current_quantity - quantity  # type: ignore

        # Обновляем загрузку склада
        removed_volume = quantity * volume_per_unit
        current_capacity = self._get_capacity(warehouse)
        new_capacity = max(0.0, current_capacity - removed_volume)
        cast(Any, warehouse).current_capacity = new_capacity  # type: ignore

        # Создаем запись операции
        operation = self.operation_repo.create(
            operation_type=OperationType.SHIPMENT,
            product_id=product_id,
            warehouse_id=warehouse_id,
            quantity=quantity,
            status=OperationStatus.COMPLETED,
            notes=notes,
        )

        if operation is None:
            raise RuntimeError("Не удалось создать операцию")

        logger.info(
            f"Отгрузка: товар {product_id} со склада {warehouse_id}, "
            f"количество {quantity}, новый остаток {cast(Any, inventory).quantity}"
        )

        return operation

    def transfer_product(
        self,
        product_id: int,
        from_warehouse_id: int,
        to_warehouse_id: int,
        quantity: int,
        volume_per_unit: float = 1.0,
        notes: str = "",
    ) -> Operation:
        """
        Перемещение товара между складами
        """
        # Проверяем существование складов
        from_warehouse = self.warehouse_repo.get_by_id(from_warehouse_id)
        if from_warehouse is None:
            raise WarehouseNotFoundError(
                f"Склад-источник с ID {from_warehouse_id} не найден"
            )

        to_warehouse = self.warehouse_repo.get_by_id(to_warehouse_id)
        if to_warehouse is None:
            raise WarehouseNotFoundError(
                f"Склад-назначение с ID {to_warehouse_id} не найден"
            )

        # Проверяем наличие товара на источнике
        from_inventory = self.inventory_repo.get_by_product_and_warehouse(
            product_id, from_warehouse_id
        )
        if from_inventory is None:
            raise InsufficientStockError(product_id, from_warehouse_id, quantity, 0)

        # Проверяем количество на источнике
        from_quantity = self._get_quantity(from_inventory)
        if from_quantity < quantity:
            raise InsufficientStockError(
                product_id, from_warehouse_id, quantity, from_quantity
            )

        # Проверяем вместимость целевого склада
        required_volume = quantity * volume_per_unit
        available_capacity = self._get_available_capacity(to_warehouse)

        if required_volume > available_capacity:
            raise WarehouseFullError(
                to_warehouse_id, required_volume, available_capacity
            )

        # Уменьшаем на складе-источнике
        cast(Any, from_inventory).quantity = from_quantity - quantity  # type: ignore

        # Обновляем загрузку склада-источника
        from_current_capacity = self._get_capacity(from_warehouse)
        from_new_capacity = max(0.0, from_current_capacity - required_volume)
        cast(Any, from_warehouse).current_capacity = from_new_capacity  # type: ignore

        # Увеличиваем на складе-назначении
        to_inventory = self.inventory_repo.get_by_product_and_warehouse(
            product_id, to_warehouse_id
        )
        if to_inventory is None:
            to_inventory = self.inventory_repo.create(
                product_id=product_id, warehouse_id=to_warehouse_id, quantity=0
            )
            if to_inventory is None:
                raise RuntimeError(
                    "Не удалось создать запись inventory для целевого склада"
                )
            self.session.flush()

        # Обновляем количество на целевом складе
        to_current_quantity = self._get_quantity(to_inventory)
        cast(Any, to_inventory).quantity = to_current_quantity + quantity  # type: ignore

        # Обновляем загрузку склада-назначения
        to_current_capacity = self._get_capacity(to_warehouse)
        cast(Any, to_warehouse).current_capacity = to_current_capacity + required_volume  # type: ignore

        # Создаем запись операции
        operation = self.operation_repo.create(
            operation_type=OperationType.TRANSFER,
            product_id=product_id,
            warehouse_id=from_warehouse_id,
            quantity=quantity,
            status=OperationStatus.COMPLETED,
            target_warehouse_id=to_warehouse_id,
            notes=notes,
        )

        if operation is None:
            raise RuntimeError("Не удалось создать операцию")

        logger.info(
            f"Перемещение: товар {product_id} со склада {from_warehouse_id} "
            f"на склад {to_warehouse_id}, количество {quantity}"
        )

        return operation

    def get_product_availability(self, product_id: int) -> Dict[str, Any]:
        """Получить информацию о доступности товара на всех складах"""
        product = self.product_repo.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(f"Товар с ID {product_id} не найден")

        inventories = self.inventory_repo.get_by_product(product_id)

        # Получаем общее количество
        total_quantity = 0
        locations = []

        for inv in inventories:
            # Используем вспомогательный метод
            quantity_value = self._get_quantity(inv)
            total_quantity += quantity_value

            warehouse_name = inv.warehouse.name if inv.warehouse else "Unknown"

            # Определяем needs_replenishment
            try:
                needs_replenishment = cast(Any, inv).needs_replenishment
            except:
                min_stock = inv.min_stock if inv.min_stock is not None else 0
                needs_replenishment = quantity_value <= min_stock

            locations.append(
                {
                    "warehouse_id": inv.warehouse_id,
                    "warehouse_name": warehouse_name,
                    "quantity": quantity_value,
                    "min_stock": inv.min_stock or 0,
                    "needs_replenishment": bool(needs_replenishment),
                }
            )

        return {
            "product_id": product_id,
            "product_name": product.name,
            "total_quantity": total_quantity,
            "locations": locations,
        }
