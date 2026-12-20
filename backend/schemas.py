"""Pydantic проверяет входные данные и описывает JSON в Swagger."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["meat", "vegetarian"]
OrderStatus = Literal["new", "cooking", "ready", "completed", "cancelled"]
ImageName = Literal["pepperoni.jpg", "margherita.jpg", "four-cheese.jpg", "bbq.jpg", "mushroom.jpg", "veggie.jpg"]


class PizzaCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=5, max_length=500)
    price: int = Field(gt=0, le=10000, strict=True)
    price_30: int = Field(gt=0, le=10300, strict=True)
    price_35: int = Field(gt=0, le=10300, strict=True)
    category: Category
    spicy: bool = False
    image: ImageName = "margherita.jpg"
    active: bool = True


# Для ответа добавляем ID и читаем поля из объекта SQLAlchemy.
class PizzaResponse(PizzaCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


# В позиции запроса клиент передаёт выбранные вкусы, размер и количество.
class OrderItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pizza_id: int = Field(gt=0, strict=True)
    second_pizza_id: int | None = Field(default=None, gt=0, strict=True, description="ID второй половинки для пиццы из двух вкусов")
    size: Literal[25, 30, 35]
    quantity: int = Field(ge=1, le=20, strict=True)


class OrderCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    customer_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=10, max_length=25, pattern=r"^\+?[0-9 ()-]+$")
    order_type: Literal["pickup", "delivery"] = "pickup"
    address: str = Field(default="", max_length=250)
    comment: str = Field(default="", max_length=500)
    items: list[OrderItemCreate] = Field(min_length=1, max_length=20)


# В ответе появляются название и цена позиции, сохранённые при покупке.
class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    pizza_id: int
    second_pizza_id: int | None = None
    name: str
    size: int
    quantity: int
    unit_price: int


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_name: str
    phone: str
    order_type: str
    address: str
    comment: str
    status: OrderStatus
    total: int
    created_at: datetime
    items: list[OrderItemResponse]


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: OrderStatus
