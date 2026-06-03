from database import DatabaseManager
from repositories import ProductRepository, WarehouseRepository, InventoryRepository
from models import ProductCategory, OperationType
from services import WarehouseService
import logging
from typing import cast

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def demo_wh_operations():
    """Демонстрация работы складской системы"""

    # Инициализация БД
    db = DatabaseManager()
    db.create_tables()

    with db.session_scope() as session:
        # Инициализация репозиториев и сервисов
        product_repo = ProductRepository(session)
        warehouse_repo = WarehouseRepository(session)
        inventory_repo = InventoryRepository(session)
        service = WarehouseService(session)

        print("=" * 60)
        print("ДЕМОНСТРАЦИЯ РАБОТЫ СКЛАДСКОЙ СИСТЕМЫ")
        print("=" * 60)

        # 1. СОЗДАНИЕ ТОВАРОВ
        print("\n1. Создание товаров:")
        print("-" * 40)

        product1 = product_repo.create(
            name="Ноутбук Dell XPS",
            category=ProductCategory.ELECTRONICS,
            price=1200.0,
            description="Мощный ноутбук для работы",
        )
        if product1 is None:
            print("❌ Ошибка: не удалось создать товар product1")
            return
        product1_id = cast(int, product1.id)
        print(f"✓ Создан товар: {product1}")

        product2 = product_repo.create(
            name="Мышь Logitech",
            category=ProductCategory.ELECTRONICS,
            price=50.0,
            description="Беспроводная мышь",
        )
        if product2 is None:
            print("❌ Ошибка: не удалось создать товар product2")
            return
        product2_id = cast(int, product2.id)
        print(f"✓ Создан товар: {product2}")

        product3 = product_repo.create(
            name="Книга Python",
            category=ProductCategory.BOOKS,
            price=100.0,
            description="Учебник по Python",
        )
        if product3 is None:
            print("❌ Ошибка: не удалось создать товар product3")
            return
        product3_id = cast(int, product3.id)
        print(f"✓ Создан товар: {product3}")

        # 2. СОЗДАНИЕ СКЛАДОВ
        print("\n2. Создание складов:")
        print("-" * 40)

        warehouse1 = warehouse_repo.create(
            name="Основной склад",
            address="ул. Пушкина, 1",
            capacity=1000.0,
            current_capacity=0.0,
            is_active=True,
        )
        if warehouse1 is None:
            print("❌ Ошибка: не удалось создать склад warehouse1")
            return
        warehouse1_id = cast(int, warehouse1.id)
        print(f"✓ Создан склад: {warehouse1}")

        warehouse2 = warehouse_repo.create(
            name="Резервный склад",
            address="ул. Строителей, 15",
            capacity=500.0,
            current_capacity=0.0,
            is_active=True,
        )
        if warehouse2 is None:
            print("❌ Ошибка: не удалось создать склад warehouse2")
            return
        warehouse2_id = cast(int, warehouse2.id)
        print(f"✓ Создан склад: {warehouse2}")

        # 3. ОПЕРАЦИИ ПРИХОДА
        print("\n3. Операции прихода товаров:")
        print("-" * 40)

        try:
            service.receive_product(product1_id, warehouse1_id, 10, volume_per_unit=2.5)
            print(f"✓ Приход: 10 шт. {product1.name} на склад '{warehouse1.name}'")
        except Exception as e:
            print(f"❌ Ошибка при приходе: {e}")

        try:
            service.receive_product(product2_id, warehouse1_id, 50, volume_per_unit=0.5)
            print(f"✓ Приход: 50 шт. {product2.name} на склад '{warehouse1.name}'")
        except Exception as e:
            print(f"❌ Ошибка при приходе: {e}")

        try:
            service.receive_product(product3_id, warehouse2_id, 30, volume_per_unit=1.0)
            print(f"✓ Приход: 30 шт. {product3.name} на склад '{warehouse2.name}'")
        except Exception as e:
            print(f"❌ Ошибка при приходе: {e}")

        # 4. ОПЕРАЦИИ ОТГРУЗКИ
        print("\n4. Операции отгрузки товаров:")
        print("-" * 40)

        try:
            service.ship_product(product2_id, warehouse1_id, 10, volume_per_unit=0.5)
            print(f"✓ Отгрузка: 10 шт. {product2.name} со склада '{warehouse1.name}'")
        except Exception as e:
            print(f"❌ Ошибка при отгрузке: {e}")

        # 5. ОПЕРАЦИИ ПЕРЕМЕЩЕНИЯ
        print("\n5. Операции перемещения товаров:")
        print("-" * 40)

        try:
            service.transfer_product(
                product1_id, warehouse1_id, warehouse2_id, 3, volume_per_unit=2.5
            )
            print(
                f"✓ Перемещение: 3 шт. {product1.name} со склада '{warehouse1.name}' "
                f"на склад '{warehouse2.name}'"
            )
        except Exception as e:
            print(f"❌ Ошибка при перемещении: {e}")

        # 6. ПРОВЕРКА ОСТАТКОВ
        print("\n6. Проверка остатков товаров:")
        print("-" * 40)

        try:
            availability1 = service.get_product_availability(product1_id)
            print(f"📦 {availability1['product_name']}:")
            print(f"   Общее количество: {availability1['total_quantity']} шт.")
            for loc in availability1["locations"]:
                print(f"   - Склад '{loc['warehouse_name']}': {loc['quantity']} шт.")
        except Exception as e:
            print(f"❌ Ошибка при получении доступности: {e}")

        try:
            availability2 = service.get_product_availability(product2_id)
            print(f"\n📦 {availability2['product_name']}:")
            print(f"   Общее количество: {availability2['total_quantity']} шт.")
            for loc in availability2["locations"]:
                print(f"   - Склад '{loc['warehouse_name']}': {loc['quantity']} шт.")
        except Exception as e:
            print(f"❌ Ошибка при получении доступности: {e}")

        # 7. СТАТИСТИКА СКЛАДОВ
        print("\n7. Статистика складов:")
        print("-" * 40)

        try:
            stats = warehouse_repo.get_warehouses_summary()
            print(f"📊 Общая статистика:")
            print(f"   - Всего складов: {stats['total_warehouses']}")
            print(f"   - Активных складов: {stats['active_warehouses']}")
            print(f"   - Средняя загрузка: {stats['avg_usage_percent']}%")
        except Exception as e:
            print(f"❌ Ошибка при получении статистики: {e}")

        # 8. ТОВАРЫ С НИЗКИМ ОСТАТКОМ
        print("\n8. Товары с низким остатком:")
        print("-" * 40)

        try:
            low_stock_items = inventory_repo.get_low_stock()
            if low_stock_items:
                for item in low_stock_items:
                    item_quantity = item.quantity if item.quantity is not None else 0
                    warehouse_name = (
                        item.warehouse.name if item.warehouse else "Unknown"
                    )
                    print(
                        f"⚠️  {item.product.name}: {item_quantity} шт. "
                        f"(min: {item.min_stock}) на складе '{warehouse_name}'"
                    )
            else:
                print("✓ Нет товаров с критически низким остатком")
        except Exception as e:
            print(f"❌ Ошибка при получении низких остатков: {e}")

        # 9. ПОИСК ТОВАРОВ
        print("\n9. Поиск товаров:")
        print("-" * 40)

        try:
            search_results = product_repo.search_by_name("мышь")
            for product in search_results:
                price = product.price if product.price is not None else 0
                print(f"🔍 Найден: {product.name} - {price}$")
        except Exception as e:
            print(f"❌ Ошибка при поиске: {e}")

        # 10. ВСЕ ТОВАРЫ НА СКЛАДАХ
        print("\n10. Все товары в системе:")
        print("-" * 40)

        try:
            all_products = product_repo.get_all()
            for product in all_products:
                sku_display = "N/A"
                if product.sku is not None:
                    sku_str = str(product.sku)
                    sku_display = sku_str[:8] if len(sku_str) > 8 else sku_str
                print(
                    f"📦 {product.name} (SKU: {sku_display}...): {product.total_quantity} шт. всего"
                )
        except Exception as e:
            print(f"❌ Ошибка при получении всех товаров: {e}")

        # 11. ОБНОВЛЕНИЕ СКЛАДА
        print("\n11. Обновление вместимости склада:")
        print("-" * 40)

        try:
            updated_warehouse = warehouse_repo.update_capacity(warehouse1_id, 2000.0)
            if updated_warehouse:
                capacity = (
                    updated_warehouse.capacity
                    if updated_warehouse.capacity is not None
                    else 0
                )
                print(
                    f"✓ Вместимость склада '{updated_warehouse.name}' увеличена до {capacity}"
                )
        except Exception as e:
            print(f"❌ Ошибка при обновлении склада: {e}")

        # 12. ДЕМОНСТРАЦИЯ ОБРАБОТКИ ОШИБОК
        print("\n12. Проверка обработки ошибок:")
        print("-" * 40)

        try:
            service.ship_product(product2_id, warehouse1_id, 1000, volume_per_unit=0.5)
        except Exception as e:
            print(f"❌ Ожидаемая ошибка: {e}")

        # ФИНАЛЬНЫЙ ОТЧЕТ
        print("\n" + "=" * 60)
        print("ИТОГОВЫЙ ОТЧЕТ ПО СИСТЕМЕ")
        print("=" * 60)

        from repositories import OperationRepository

        op_repo = OperationRepository(session)
        all_operations = op_repo.get_all()
        print(f"\n📝 Всего выполнено операций: {len(all_operations)}")

        receipts = op_repo.get_by_type(OperationType.RECEIPT)
        shipments = op_repo.get_by_type(OperationType.SHIPMENT)
        transfers = op_repo.get_by_type(OperationType.TRANSFER)

        print(f"   - Приходы: {len(receipts)}")
        print(f"   - Отгрузки: {len(shipments)}")
        print(f"   - Перемещения: {len(transfers)}")

        print("\n✅ Демонстрация завершена успешно!")


if __name__ == "__main__":
    demo_wh_operations()
