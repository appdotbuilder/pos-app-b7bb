from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from datetime import datetime
from typing import Optional, List, Dict, Any
from decimal import Decimal
from enum import Enum


# Enums for better type safety
class UserRole(str, Enum):
    ADMIN = "admin"
    TELLER = "teller"
    CASHIER = "cashier"
    DRIVER = "driver"


class OrderStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    FINALIZED = "finalized"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class OrderType(str, Enum):
    IN_STORE = "in_store"
    DELIVERY = "delivery"


class PaymentMethod(str, Enum):
    CASH = "cash"
    CARD = "card"
    MOBILE = "mobile"
    BANK_TRANSFER = "bank_transfer"


class InventoryMethod(str, Enum):
    FIFO = "fifo"
    AVERAGE_COST = "average_cost"


class StockMovementType(str, Enum):
    PURCHASE = "purchase"
    SALE = "sale"
    ADJUSTMENT = "adjustment"
    RETURN = "return"
    DAMAGE = "damage"


# User Management
class User(SQLModel, table=True):
    __tablename__ = "users"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(max_length=50, unique=True, index=True)
    email: str = Field(max_length=255, unique=True, regex=r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    full_name: str = Field(max_length=100)
    role: UserRole = Field(index=True)
    is_active: bool = Field(default=True)
    password_hash: str = Field(max_length=255)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    created_orders: List["Order"] = Relationship(
        back_populates="created_by", sa_relationship_kwargs={"foreign_keys": "[Order.created_by_id]"}
    )
    finalized_orders: List["Order"] = Relationship(
        back_populates="finalized_by", sa_relationship_kwargs={"foreign_keys": "[Order.finalized_by_id]"}
    )
    deliveries: List["Delivery"] = Relationship(back_populates="driver")
    stock_movements: List["StockMovement"] = Relationship(back_populates="user")


# Supplier Management
class Supplier(SQLModel, table=True):
    __tablename__ = "suppliers"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100, unique=True)
    contact_person: str = Field(max_length=100)
    phone: str = Field(max_length=20)
    email: Optional[str] = Field(default=None, max_length=255)
    address: str = Field(max_length=500)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    products: List["Product"] = Relationship(back_populates="supplier")
    purchase_orders: List["PurchaseOrder"] = Relationship(back_populates="supplier")


# Product and Inventory Management
class Category(SQLModel, table=True):
    __tablename__ = "categories"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100, unique=True)
    description: Optional[str] = Field(default=None, max_length=500)
    is_active: bool = Field(default=True)

    # Relationships
    products: List["Product"] = Relationship(back_populates="category")


class Product(SQLModel, table=True):
    __tablename__ = "products"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    sku: str = Field(max_length=50, unique=True, index=True)
    name: str = Field(max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    category_id: Optional[int] = Field(default=None, foreign_key="categories.id")
    supplier_id: Optional[int] = Field(default=None, foreign_key="suppliers.id")
    unit_of_measure: str = Field(max_length=20)  # kg, pcs, liters, etc.
    current_stock: Decimal = Field(default=Decimal("0"), decimal_places=3)
    reorder_point: Decimal = Field(default=Decimal("0"), decimal_places=3)
    selling_price: Decimal = Field(decimal_places=2)
    cost_price: Decimal = Field(decimal_places=2)
    inventory_method: InventoryMethod = Field(default=InventoryMethod.FIFO)
    is_active: bool = Field(default=True)
    # Special handling for eggs (peti return required if > 10kg)
    requires_peti_return: bool = Field(default=False)
    peti_return_threshold: Decimal = Field(default=Decimal("10.0"), decimal_places=3)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    category: Optional[Category] = Relationship(back_populates="products")
    supplier: Optional[Supplier] = Relationship(back_populates="products")
    stock_movements: List["StockMovement"] = Relationship(back_populates="product")
    order_items: List["OrderItem"] = Relationship(back_populates="product")
    inventory_batches: List["InventoryBatch"] = Relationship(back_populates="product")


class InventoryBatch(SQLModel, table=True):
    __tablename__ = "inventory_batches"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="products.id")
    batch_number: str = Field(max_length=100)
    quantity: Decimal = Field(decimal_places=3)
    remaining_quantity: Decimal = Field(decimal_places=3)
    cost_per_unit: Decimal = Field(decimal_places=4)
    expiry_date: Optional[datetime] = Field(default=None)
    received_date: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    product: Product = Relationship(back_populates="inventory_batches")


class StockMovement(SQLModel, table=True):
    __tablename__ = "stock_movements"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="products.id")
    movement_type: StockMovementType
    quantity: Decimal = Field(decimal_places=3)
    unit_cost: Decimal = Field(decimal_places=4)
    reference_id: Optional[int] = Field(default=None)  # Order ID, Purchase Order ID, etc.
    reference_type: Optional[str] = Field(default=None, max_length=50)
    notes: Optional[str] = Field(default=None, max_length=500)
    user_id: int = Field(foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    product: Product = Relationship(back_populates="stock_movements")
    user: User = Relationship(back_populates="stock_movements")


# Purchase Order Management
class PurchaseOrder(SQLModel, table=True):
    __tablename__ = "purchase_orders"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    supplier_id: int = Field(foreign_key="suppliers.id")
    order_number: str = Field(max_length=100, unique=True)
    order_date: datetime = Field(default_factory=datetime.utcnow)
    expected_delivery: Optional[datetime] = Field(default=None)
    total_amount: Decimal = Field(default=Decimal("0"), decimal_places=2)
    status: str = Field(default="pending", max_length=20)
    notes: Optional[str] = Field(default=None, max_length=1000)

    # Relationships
    supplier: Supplier = Relationship(back_populates="purchase_orders")
    items: List["PurchaseOrderItem"] = Relationship(back_populates="purchase_order")


class PurchaseOrderItem(SQLModel, table=True):
    __tablename__ = "purchase_order_items"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    purchase_order_id: int = Field(foreign_key="purchase_orders.id")
    product_id: int = Field(foreign_key="products.id")
    quantity_ordered: Decimal = Field(decimal_places=3)
    quantity_received: Decimal = Field(default=Decimal("0"), decimal_places=3)
    unit_cost: Decimal = Field(decimal_places=4)
    total_cost: Decimal = Field(decimal_places=2)

    # Relationships
    purchase_order: PurchaseOrder = Relationship(back_populates="items")
    product: Product = Relationship()


# Order Management
class Order(SQLModel, table=True):
    __tablename__ = "orders"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    order_number: str = Field(max_length=100, unique=True, index=True)
    order_type: OrderType = Field(index=True)
    status: OrderStatus = Field(default=OrderStatus.PENDING, index=True)
    customer_name: Optional[str] = Field(default=None, max_length=100)
    customer_phone: Optional[str] = Field(default=None, max_length=20)
    customer_address: Optional[str] = Field(default=None, max_length=500)
    subtotal: Decimal = Field(default=Decimal("0"), decimal_places=2)
    tax_amount: Decimal = Field(default=Decimal("0"), decimal_places=2)
    total_amount: Decimal = Field(default=Decimal("0"), decimal_places=2)
    payment_method: Optional[PaymentMethod] = Field(default=None)
    payment_status: str = Field(default="pending", max_length=20)
    notes: Optional[str] = Field(default=None, max_length=1000)
    created_by_id: int = Field(foreign_key="users.id")
    finalized_by_id: Optional[int] = Field(default=None, foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    finalized_at: Optional[datetime] = Field(default=None)

    # Relationships
    created_by: User = Relationship(
        back_populates="created_orders", sa_relationship_kwargs={"foreign_keys": "[Order.created_by_id]"}
    )
    finalized_by: Optional[User] = Relationship(
        back_populates="finalized_orders", sa_relationship_kwargs={"foreign_keys": "[Order.finalized_by_id]"}
    )
    items: List["OrderItem"] = Relationship(back_populates="order")
    delivery: Optional["Delivery"] = Relationship(back_populates="order")
    peti_returns: List["PetiReturn"] = Relationship(back_populates="order")


class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="orders.id")
    product_id: int = Field(foreign_key="products.id")
    quantity: Decimal = Field(decimal_places=3)
    unit_price: Decimal = Field(decimal_places=2)
    total_price: Decimal = Field(decimal_places=2)
    cost_per_unit: Decimal = Field(decimal_places=4)  # For profit calculation

    # Relationships
    order: Order = Relationship(back_populates="items")
    product: Product = Relationship(back_populates="order_items")


# Delivery Management
class Delivery(SQLModel, table=True):
    __tablename__ = "deliveries"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="orders.id", unique=True)
    driver_id: int = Field(foreign_key="users.id")
    co_driver_id: Optional[int] = Field(default=None, foreign_key="users.id")
    scheduled_time: Optional[datetime] = Field(default=None)
    pickup_time: Optional[datetime] = Field(default=None)
    delivery_time: Optional[datetime] = Field(default=None)
    delivery_status: str = Field(default="pending", max_length=20)
    delivery_notes: Optional[str] = Field(default=None, max_length=500)
    photo_proof: Optional[str] = Field(default=None, max_length=500)  # File path for payment proof
    gps_coordinates: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    order: Order = Relationship(back_populates="delivery")
    driver: User = Relationship(
        back_populates="deliveries", sa_relationship_kwargs={"foreign_keys": "[Delivery.driver_id]"}
    )


# Peti (Box) Return Management for Eggs
class PetiReturn(SQLModel, table=True):
    __tablename__ = "peti_returns"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="orders.id")
    product_id: int = Field(foreign_key="products.id")
    quantity_sold: Decimal = Field(decimal_places=3)  # Quantity that requires peti return
    peti_required: int = Field()  # Number of boxes to be returned
    peti_returned: int = Field(default=0)  # Number of boxes actually returned
    return_deadline: Optional[datetime] = Field(default=None)
    status: str = Field(default="pending", max_length=20)  # pending, partial, complete
    notes: Optional[str] = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    order: Order = Relationship(back_populates="peti_returns")
    product: Product = Relationship()


# Reporting and Analytics
class DailySummary(SQLModel, table=True):
    __tablename__ = "daily_summaries"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    summary_date: datetime = Field(unique=True, index=True)
    total_sales: Decimal = Field(default=Decimal("0"), decimal_places=2)
    total_orders: int = Field(default=0)
    cash_sales: Decimal = Field(default=Decimal("0"), decimal_places=2)
    card_sales: Decimal = Field(default=Decimal("0"), decimal_places=2)
    mobile_sales: Decimal = Field(default=Decimal("0"), decimal_places=2)
    delivery_orders: int = Field(default=0)
    in_store_orders: int = Field(default=0)
    top_products: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)


# System Configuration
class SystemConfig(SQLModel, table=True):
    __tablename__ = "system_config"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    key: str = Field(max_length=100, unique=True)
    value: str = Field(max_length=1000)
    description: Optional[str] = Field(default=None, max_length=500)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# Non-persistent schemas for validation and API
class UserCreate(SQLModel, table=False):
    username: str = Field(max_length=50)
    email: str = Field(max_length=255)
    full_name: str = Field(max_length=100)
    role: UserRole
    password: str = Field(min_length=6)


class UserUpdate(SQLModel, table=False):
    username: Optional[str] = Field(default=None, max_length=50)
    email: Optional[str] = Field(default=None, max_length=255)
    full_name: Optional[str] = Field(default=None, max_length=100)
    role: Optional[UserRole] = Field(default=None)
    is_active: Optional[bool] = Field(default=None)


class ProductCreate(SQLModel, table=False):
    sku: str = Field(max_length=50)
    name: str = Field(max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    category_id: Optional[int] = Field(default=None)
    supplier_id: Optional[int] = Field(default=None)
    unit_of_measure: str = Field(max_length=20)
    reorder_point: Decimal = Field(decimal_places=3)
    selling_price: Decimal = Field(decimal_places=2)
    cost_price: Decimal = Field(decimal_places=2)
    inventory_method: InventoryMethod = Field(default=InventoryMethod.FIFO)
    requires_peti_return: bool = Field(default=False)
    peti_return_threshold: Decimal = Field(default=Decimal("10.0"), decimal_places=3)


class ProductUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    category_id: Optional[int] = Field(default=None)
    supplier_id: Optional[int] = Field(default=None)
    reorder_point: Optional[Decimal] = Field(default=None, decimal_places=3)
    selling_price: Optional[Decimal] = Field(default=None, decimal_places=2)
    cost_price: Optional[Decimal] = Field(default=None, decimal_places=2)
    is_active: Optional[bool] = Field(default=None)


class OrderCreate(SQLModel, table=False):
    order_type: OrderType
    customer_name: Optional[str] = Field(default=None, max_length=100)
    customer_phone: Optional[str] = Field(default=None, max_length=20)
    customer_address: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = Field(default=None, max_length=1000)


class OrderItemCreate(SQLModel, table=False):
    product_id: int
    quantity: Decimal = Field(decimal_places=3)


class OrderUpdate(SQLModel, table=False):
    status: Optional[OrderStatus] = Field(default=None)
    customer_name: Optional[str] = Field(default=None, max_length=100)
    customer_phone: Optional[str] = Field(default=None, max_length=20)
    customer_address: Optional[str] = Field(default=None, max_length=500)
    payment_method: Optional[PaymentMethod] = Field(default=None)
    payment_status: Optional[str] = Field(default=None, max_length=20)
    notes: Optional[str] = Field(default=None, max_length=1000)


class DeliveryCreate(SQLModel, table=False):
    order_id: int
    driver_id: int
    co_driver_id: Optional[int] = Field(default=None)
    scheduled_time: Optional[datetime] = Field(default=None)


class DeliveryUpdate(SQLModel, table=False):
    pickup_time: Optional[datetime] = Field(default=None)
    delivery_time: Optional[datetime] = Field(default=None)
    delivery_status: Optional[str] = Field(default=None, max_length=20)
    delivery_notes: Optional[str] = Field(default=None, max_length=500)
    photo_proof: Optional[str] = Field(default=None, max_length=500)
    gps_coordinates: Optional[Dict[str, Any]] = Field(default=None)


class StockAdjustment(SQLModel, table=False):
    product_id: int
    quantity_change: Decimal = Field(decimal_places=3)
    reason: str = Field(max_length=500)
    unit_cost: Decimal = Field(decimal_places=4)


class PurchaseOrderCreate(SQLModel, table=False):
    supplier_id: int
    expected_delivery: Optional[datetime] = Field(default=None)
    notes: Optional[str] = Field(default=None, max_length=1000)


class PurchaseOrderItemCreate(SQLModel, table=False):
    product_id: int
    quantity_ordered: Decimal = Field(decimal_places=3)
    unit_cost: Decimal = Field(decimal_places=4)


class InventoryReport(SQLModel, table=False):
    product_id: int
    product_name: str
    current_stock: Decimal
    reorder_point: Decimal
    stock_value: Decimal
    days_of_stock: Optional[int] = Field(default=None)
    needs_reorder: bool


class SalesReport(SQLModel, table=False):
    period_start: datetime
    period_end: datetime
    total_sales: Decimal
    total_orders: int
    average_order_value: Decimal
    top_products: List[Dict[str, Any]]
    payment_methods: Dict[str, Decimal]
