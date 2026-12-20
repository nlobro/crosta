"""Три таблицы. Заказ связан с позициями, каждая позиция — с пиццей."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from .database import Base


class Pizza(Base):
    __tablename__ = "pizzas"

    id = Column(Integer, primary_key=True)
    name = Column(String(80), nullable=False)
    description = Column(String(500), nullable=False)
    price = Column(Integer, nullable=False)  # Цена 25 см, целые рубли.
    price_30 = Column(Integer, nullable=False)
    price_35 = Column(Integer, nullable=False)
    category = Column(String(20), nullable=False)
    spicy = Column(Boolean, nullable=False, default=False)
    image = Column(String(80), nullable=False)
    active = Column(Boolean, nullable=False, default=True)

    # Схема запроса допускает три размера, поэтому последняя ветка относится к 35 см.
    def price_for_size(self, size):
        if size == 25:
            return self.price
        if size == 30:
            return self.price_30
        return self.price_35


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    customer_name = Column(String(80), nullable=False)
    phone = Column(String(25), nullable=False)
    order_type = Column(String(20), nullable=False)
    address = Column(String(250), nullable=False, default="")
    comment = Column(String(500), nullable=False, default="")
    status = Column(String(20), nullable=False, default="new")
    total = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    # Связь позволяет получить все позиции заказа через order.items.
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, index=True)
    pizza_id = Column(Integer, ForeignKey("pizzas.id"), nullable=False)
    second_pizza_id = Column(Integer, ForeignKey("pizzas.id"), nullable=True)
    # Сохраняем название и цену на момент покупки: изменения меню не меняют старый заказ.
    name = Column(String(200), nullable=False)
    size = Column(Integer, nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Integer, nullable=False)
    order = relationship("Order", back_populates="items")
