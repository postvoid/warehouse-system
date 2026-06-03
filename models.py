from datetime import datetime, timezone
from sqlalchemy import (
    Float,
    ForeignKey,
    Integer,
    Column,
    DateTime,
    String,
    Text,
    Boolean,
    Enum,
)
from sqlalchemy.ext.declarative import declarative_base
import logging
from uuid import uuid4
import enum
from sqlalchemy.orm import relationship

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()


class BaseModel(Base):

    __abstract__ = True

    id = Column(Integer, primary_key=True, autoincrement=True)
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)

    def to_dict(self, exclude_fields=None):
        if exclude_fields is None:
            exclude_fields = []

        result = {}
        for column in self.__table__.columns:
            if column.name not in exclude_fields:
                value = getattr(self, column.name)
                if isinstance(value, datetime):
                    value = value.isoformat()
                elif isinstance(value, enum.Enum):
                    value = value.value
                result[column.name] = value
        return result

    def __repr__(self):
        class_name = self.__class__.__name__
        attributes = []
        for column in self.__table__.columns:
            if column.name in [
                "id",
                "name",
                "title",
                "sku",
            ]:
                value = getattr(self, column.name)
                attributes.append(f"{column.name}={value}")

        return f"<{class_name}({', '.join(attributes)})>"


class ProductCategory(enum.Enum):
    ELECTRONICS = "electronics"
    CLOTHING = "clothing"
    BOOKS = "books"
    FOOD = "food"
    OTHER = "other"


class ProductUnit(enum.Enum):
    PIECE = "piece"
    KILOGRAM = "kg"
    GRAM = "g"
    LITER = "l"
    METER = "m"
    SQUARE_METER = "m²"
    CUBIC_METER = "m³"


class Product(BaseModel):

    __tablename__ = "products"

    name = Column(String(100), nullable=False, index=True)
    sku = Column(String(50), unique=True, default=lambda: str(uuid4()))
    description = Column(Text)
    category = Column(
        Enum(ProductCategory), nullable=False, default=ProductCategory.OTHER, index=True
    )
    unit = Column(Enum(ProductUnit), nullable=False, default=ProductUnit.PIECE)
    price = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True)

    inventories = relationship(
        "Inventory", back_populates="product", cascade="all, delete-orphan"
    )
    operations = relationship("Operation", back_populates="product")

    def __init__(self, name: str, category: ProductCategory, **kwargs) -> None:
        super().__init__(name=name, category=category, **kwargs)

    @property
    def total_quantity(self) -> int:
        if not self.inventories:
            return 0
        return sum(inv.quantity for inv in self.inventories)

    @property
    def is_in_stock(self) -> bool:
        return self.total_quantity > 0

    def __repr__(self):
        return f"<Product(id={self.id}, name='{self.name}', price={self.price})>"


class Warehouse(BaseModel):

    __tablename__ = "warehouses"

    name = Column(String(100), nullable=False, index=True)
    address = Column(Text)
    capacity = Column(Float)
    current_capacity = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)

    inventories = relationship(
        "Inventory", back_populates="warehouse", cascade="all, delete-orphan"
    )
    operations = relationship(
        "Operation", foreign_keys="Operation.warehouse_id", back_populates="warehouse"
    )
    target_operations = relationship(
        "Operation",
        foreign_keys="Operation.target_warehouse_id",
        back_populates="target_warehouse",
    )

    def __init__(self, name: str, capacity: float | None = None, **kwargs) -> None:
        if capacity is not None and capacity < 0:
            raise ValueError("Вместимость должна быть положительной")
        super().__init__(name=name, capacity=capacity, **kwargs)

    @property
    def available_capacity(self):
        if self.capacity is None:
            return float("inf")
        return self.capacity - self.current_capacity

    def can_accomodate(self, additional_volume: float):
        return additional_volume <= self.available_capacity

    def __repr__(self) -> str:
        return (
            f"<Warehouse(id={self.id}, name='{self.name}', capacity={self.capacity})>"
        )


class Inventory(BaseModel):

    __tablename__ = "inventory"

    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    warehouse_id = Column(
        Integer, ForeignKey("warehouses.id"), nullable=False, index=True
    )

    quantity = Column(Integer, default=0, nullable=False)
    min_stock = Column(Integer, default=0)
    max_stock = Column(Integer)
    location = Column(String(100))

    product = relationship("Product", back_populates="inventories")
    warehouse = relationship("Warehouse", back_populates="inventories")

    def __init__(
        self,
        product_id: int,
        warehouse_id: int,
        quantity: int = 0,
        min_stock: int = 0,
        max_stock: int | None = None,
        location: str | None = None,
        **kwargs,
    ) -> None:

        if quantity < 0:
            raise ValueError("Кол-во не может быть отрицательным")
        if min_stock < 0:
            raise ValueError("Минимальный запас не может быть отрицательным")
        if max_stock is not None and max_stock < min_stock:
            raise ValueError("Максимальный запас не может быть меньше минимального")

        super().__init__(
            product_id=product_id,
            warehouse_id=warehouse_id,
            quantity=quantity,
            min_stock=min_stock,
            max_stock=max_stock,
            location=location,
            **kwargs,
        )

    @property
    def needs_replenishment(self):
        return self.quantity <= self.min_stock

    @property
    def is_overstocked(self):
        if self.max_stock is None:
            return False
        return self.quantity > self.max_stock

    def __repr__(self):
        return f"<Inventory(product_id={self.product_id}, warehouse_id={self.warehouse_id}, quantity={self.quantity})>"


class OperationType(enum.Enum):
    RECEIPT = "receipt"
    SHIPMENT = "shipment"
    TRANSFER = "transfer"


class OperationStatus(enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Operation(BaseModel):
    __tablename__ = "operations"

    operation_type = Column(Enum(OperationType), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    notes = Column(Text)
    status = Column(
        Enum(OperationStatus), default=OperationStatus.COMPLETED, index=True
    )

    target_warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=True)

    product = relationship("Product", back_populates="operations")
    warehouse = relationship(
        "Warehouse", foreign_keys=[warehouse_id], back_populates="operations"
    )
    target_warehouse = relationship(
        "Warehouse",
        foreign_keys=[target_warehouse_id],
        back_populates="target_operations",
    )

    def __init__(
        self,
        operation_type: OperationType,
        product_id: int,
        warehouse_id: int,
        quantity: int,
        status: OperationStatus = OperationStatus.COMPLETED,
        target_warehouse_id: int | None = None,
        **kwargs,
    ) -> None:
        if quantity <= 0:
            raise ValueError("Количество должно быть положительным")
        super().__init__(
            operation_type=operation_type,
            product_id=product_id,
            warehouse_id=warehouse_id,
            quantity=quantity,
            status=status,
            target_warehouse_id=target_warehouse_id,
            **kwargs,
        )

    def __repr__(self) -> str:
        return f"<Operation(type={self.operation_type}, product_id={self.product_id}, quantity={self.quantity}, status={self.status})>"
