class WarehouseException(Exception):
    """Базовое исключение для складской системы"""

    pass


class InsufficientStockError(WarehouseException):
    """Исключение при недостаточном количестве товара"""

    def __init__(
        self, product_id: int, warehouse_id: int, requested: int, available: int
    ):
        self.product_id = product_id
        self.warehouse_id = warehouse_id
        self.requested = requested
        self.available = available
        super().__init__(
            f"Недостаточно товара (product_id={product_id}, warehouse_id={warehouse_id}): "
            f"запрошено {requested}, доступно {available}"
        )


class WarehouseFullError(WarehouseException):
    """Исключение при переполнении склада"""

    def __init__(
        self, warehouse_id: int, required_space: float, available_space: float
    ):
        self.warehouse_id = warehouse_id
        self.required_space = required_space
        self.available_space = available_space
        super().__init__(
            f"Склад {warehouse_id} переполнен: требуется {required_space}, "
            f"доступно {available_space}"
        )


class ProductNotFoundError(WarehouseException):
    """Исключение при ненайденном товаре"""

    pass


class WarehouseNotFoundError(WarehouseException):
    """Исключение при ненайденном складе"""

    pass


class InvalidOperationError(WarehouseException):
    """Исключение при невалидной операции"""

    pass
