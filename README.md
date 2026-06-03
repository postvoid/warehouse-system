# 🏭 Складская система управления (Warehouse Management System)

**Профессиональная система для автоматизации складского учёта на Python с использованием SQLAlchemy. Поддерживает управление товарами, складами, остатками и складскими операциями с полной транзакционной целостностью.**

## 🚀 Возможности

- **Управление товарами** – добавление, поиск по категориям, SKU, названию
- **Управление складами** – создание, контроль вместимости, отслеживание загрузки
- **Складские операции** – приход, отгрузка, перемещение товаров между складами
- **Автоматический контроль** – проверка наличия товара и свободного места на складе
- **Отслеживание остатков** – мониторинг минимальных и максимальных запасов
- **Статистика и отчёты** – аналитика по загрузке складов
- **Транзакционная целостность** – все операции атомарны с автоматическим откатом
- **История операций** – полный аудит всех движений товаров

## 🛠 Технологии

- **Python 3.10+** (аннотации типов, Generics)
- **SQLAlchemy 2.0+** – ORM для работы с БД
- **SQLite** – встроенная БД (легко заменяется на PostgreSQL/MySQL)

## 📦 Установка

```bash
git clone https://github.com/postvoid/warehouse-system.git
cd warehouse-system

python -m venv venv
source venv/bin/activate  # Linux/MacOS
# venv\Scripts\activate   # Windows

pip install -r requirements.txt
```

## 🏃 Быстрый старт

```python
from database import DatabaseManager
from services import WarehouseService
from repositories import ProductRepository, WarehouseRepository
from models import ProductCategory

db = DatabaseManager("sqlite:///warehouse.db")
db.create_tables()

with db.session_scope() as session:
    product_repo = ProductRepository(session)
    warehouse_repo = WarehouseRepository(session)
    service = WarehouseService(session)
    
    # Добавляем товар и склад
    product = product_repo.create(name="Ноутбук", category=ProductCategory.ELECTRONICS)
    warehouse = warehouse_repo.create(name="Основной склад", capacity=1000.0)
    
    # Приход 10 шт (каждая объёмом 2.5 куб.м)
    service.receive_product(product.id, warehouse.id, 10, volume_per_unit=2.5)
    
    # Отгрузка 3 шт
    service.ship_product(product.id, warehouse.id, 3, volume_per_unit=2.5)
    
    # Проверка остатков
    availability = service.get_product_availability(product.id)
    print(f"На складе: {availability['total_quantity']} шт.")
```

## 📖 API Справочник

### Основные модели

**Product (Товар)**
```python
product = Product(name="Смартфон", category=ProductCategory.ELECTRONICS, price=50000.0)
product.total_quantity  # общее количество на всех складах
```

**Warehouse (Склад)**
```python
warehouse = Warehouse(name="Склад №1", capacity=1000.0)
warehouse.available_capacity  # свободное место
```

**Inventory (Остатки)**
```python
inventory = Inventory(product_id=1, warehouse_id=1, quantity=100, min_stock=10)
inventory.needs_replenishment  # нужно ли пополнение
```

### Репозитории

**ProductRepository**
- `get_by_id(id)`, `get_by_sku(sku)`, `get_by_category(category)`
- `search_by_name(name)`, `create()`, `update()`, `delete()`

**WarehouseRepository**
- `get_active_warehouses()`, `get_warehouses_by_usage()`
- `get_warehouse_utilization_stats()`, `update_capacity()`

**InventoryRepository**
- `get_by_product_and_warehouse()`, `get_low_stock()`, `get_overstocked()`

**OperationRepository**
- `get_by_product()`, `get_by_warehouse()`, `get_by_type()`

### Сервисный слой (WarehouseService)

| Метод | Описание |
|-------|----------|
| `receive_product()` | Приход товара |
| `ship_product()` | Отгрузка товара |
| `transfer_product()` | Перемещение между складами |
| `get_product_availability()` | Проверка доступности |

## ⚠️ Исключения

- `ProductNotFoundError` – товар не найден
- `WarehouseNotFoundError` – склад не найден
- `InsufficientStockError` – недостаточно товара
- `WarehouseFullError` – недостаточно места

```python
from exceptions import InsufficientStockError

try:
    service.ship_product(product_id, warehouse_id, 1000)
except InsufficientStockError as e:
    print(f"Доступно: {e.available}, Запрошено: {e.requested}")
```

## 💾 Структура БД

```sql
products (id, name, sku, category, price, is_active)
warehouses (id, name, capacity, current_capacity, is_active)
inventory (id, product_id, warehouse_id, quantity, min_stock, max_stock)
operations (id, operation_type, product_id, warehouse_id, quantity, status)
```

## 📊 Примеры использования

```python
# Статистика складов
stats = warehouse_repo.get_warehouses_summary()
print(f"Средняя загрузка: {stats['avg_usage_percent']}%")

# Товары с низким остатком
low_stock = inventory_repo.get_low_stock()
for item in low_stock:
    print(f"Пополнить {item.product.name}: {item.quantity} шт.")

# История операций
history = op_repo.get_by_product(product_id)
receipts = op_repo.get_by_type(OperationType.RECEIPT)
```

## 🧪 Запуск демонстрации

```bash
python main.py
```

## 📁 Структура проекта

```
warehouse-system/
├── database.py         # Управление подключением к БД
├── models.py           # Модели данных (SQLAlchemy ORM)
├── repositories.py     # Репозитории (Generic + Type hints)
├── services.py         # Бизнес-логика
├── exceptions.py       # Кастомные исключения
├── main.py            # Демонстрационный скрипт
└── requirements.txt   # Зависимости
```

## 🔒 Принципы работы

- **Атомарность** – транзакции с автоматическим откатом
- **Типобезопасность** – Generics и Type hints
- **Разделение ответственности** – репозитории для данных, сервисы для логики
- **Информативные ошибки** – детальные пояснения для каждого исключения
