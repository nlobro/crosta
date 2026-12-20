"""Локальный REST API пиццерии. Запускать из корня проекта."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session, selectinload

from .database import Base, SessionLocal, engine, get_db, upgrade_database
from .models import Order, OrderItem, Pizza
from .schemas import Category, OrderCreate, OrderResponse, OrderStatus, PizzaCreate, PizzaResponse, StatusUpdate
from .seed import seed_menu

# По текущему статусу заказа находим разрешённые следующие шаги.
STATUS_TRANSITIONS = {
    "new": {"cooking", "cancelled"},
    "cooking": {"ready", "cancelled"},
    "ready": {"completed"},
    "completed": set(),
    "cancelled": set(),
}


@asynccontextmanager
async def lifespan(app):
    # До первого запроса готовим таблицы и добавляем меню, если оно пустое.
    Base.metadata.create_all(bind=engine)
    upgrade_database()
    with SessionLocal() as db:
        seed_menu(db)
    yield


app = FastAPI(
    title="Crosta Pizza API", version="1.0.0", lifespan=lifespan,
    description="Учебный локальный API: меню, заказы, SQLite. Управление без авторизации предназначено только для localhost.",
    openapi_tags=[{"name": "Меню"}, {"name": "Заказы"}],
)


def find_pizza(pizza_id, db):
    pizza = db.get(Pizza, pizza_id)
    if pizza is None:
        raise HTTPException(404, "Пицца не найдена")
    return pizza


def find_available_pizza(pizza_id, db):
    # Скрытая пицца остаётся в базе для старых заказов, но заказать её уже нельзя.
    pizza = find_pizza(pizza_id, db)
    if not pizza.active:
        raise HTTPException(409, f"{pizza.name} сейчас нет в меню. Обновите страницу.")
    return pizza


def find_order(order_id, db):
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "Заказ не найден")
    return order


@app.get("/api/health", tags=["Сервис"])
def health(db: Session = Depends(get_db)):
    db.query(Pizza.id).first()
    return {"status": "ok", "database": "sqlite"}


@app.get("/api/pizzas", response_model=list[PizzaResponse], tags=["Меню"])
def get_pizzas(
    category: Category | None = None,
    spicy: bool | None = None,
    search: str = Query(default="", max_length=80),
    include_hidden: bool = False,
    db: Session = Depends(get_db),
):
    query = db.query(Pizza)
    # Витрина запрашивает активное меню. Админка может включить скрытые позиции.
    if not include_hidden:
        query = query.filter(Pizza.active.is_(True))
    if category is not None:
        query = query.filter(Pizza.category == category)
    if spicy is not None:
        query = query.filter(Pizza.spicy == spicy)
    # Поиск после SQL-фильтра: Python casefold корректно обрабатывает кириллицу.
    pizzas = query.order_by(Pizza.id).all()
    term = search.strip().casefold()
    return [pizza for pizza in pizzas if term in (pizza.name + " " + pizza.description).casefold()]


@app.get("/api/pizzas/{pizza_id}", response_model=PizzaResponse, tags=["Меню"])
def get_pizza(pizza_id: int, db: Session = Depends(get_db)):
    return find_pizza(pizza_id, db)


@app.post("/api/pizzas", response_model=PizzaResponse, status_code=201, tags=["Меню"])
def create_pizza(data: PizzaCreate, db: Session = Depends(get_db)):
    # Передаём проверенные поля формы в модель, которую SQLAlchemy запишет в базу.
    pizza = Pizza(**data.model_dump())
    db.add(pizza)
    db.commit()
    db.refresh(pizza)
    return pizza


@app.put("/api/pizzas/{pizza_id}", response_model=PizzaResponse, tags=["Меню"])
def update_pizza(pizza_id: int, data: PizzaCreate, db: Session = Depends(get_db)):
    # PUT принимает всю форму с тремя ценами и обновляет пиццу по её ID.
    pizza = find_pizza(pizza_id, db)
    pizza.name = data.name
    pizza.description = data.description
    pizza.price = data.price
    pizza.price_30 = data.price_30
    pizza.price_35 = data.price_35
    pizza.category = data.category
    pizza.spicy = data.spicy
    pizza.image = data.image
    pizza.active = data.active
    db.commit()
    db.refresh(pizza)
    return pizza


@app.delete("/api/pizzas/{pizza_id}", status_code=204, tags=["Меню"])
def hide_pizza(pizza_id: int, db: Session = Depends(get_db)):
    """Убирает пиццу из продажи, сохраняя связи с историей заказов."""
    pizza = find_pizza(pizza_id, db)
    pizza.active = False
    db.commit()
    return Response(status_code=204)


@app.post("/api/orders", response_model=OrderResponse, status_code=201, tags=["Заказы"])
def create_order(data: OrderCreate, db: Session = Depends(get_db)):
    # Pydantic уже проверил поля JSON. Здесь проверяем правила всего заказа.
    digits = sum(char.isdigit() for char in data.phone)
    if not 10 <= digits <= 15:
        raise HTTPException(422, "В телефоне должно быть от 10 до 15 цифр")
    if data.order_type == "delivery" and len(data.address) < 8:
        raise HTTPException(422, "Для доставки укажите адрес: минимум 8 символов")
    if sum(item.quantity for item in data.items) > 50:
        raise HTTPException(422, "В заказе может быть не больше 50 пицц")
    order = Order(
        customer_name=data.customer_name,
        phone=data.phone,
        order_type=data.order_type,
        address=data.address if data.order_type == "delivery" else "",
        comment=data.comment,
        total=0,
    )
    # Клиент присылает только ID, размер и количество. Цену считаем на сервере.
    for item in data.items:
        if item.pizza_id == item.second_pizza_id:
            raise HTTPException(422, "Для двух половинок выберите разные вкусы")
        pizza = find_available_pizza(item.pizza_id, db)
        name = pizza.name
        unit_price = pizza.price_for_size(item.size)
        if item.second_pizza_id is not None:
            second = find_available_pizza(item.second_pizza_id, db)
            name = f"Две половинки: {pizza.name} / {second.name}"
            # Средняя цена двух вкусов, округлённая вверх до целого рубля.
            unit_price = (unit_price + second.price_for_size(item.size) + 1) // 2
        order.items.append(OrderItem(
            pizza_id=pizza.id, second_pizza_id=item.second_pizza_id, name=name,
            size=item.size, quantity=item.quantity, unit_price=unit_price,
        ))
        order.total += unit_price * item.quantity
    # После проверки всех позиций одним commit сохраняем заказ и его состав.
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@app.get("/api/orders", response_model=list[OrderResponse], tags=["Заказы"])
def get_orders(
    status: OrderStatus | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    # Загружаем позиции сразу для всей страницы заказов.
    query = db.query(Order).options(selectinload(Order.items))
    if status is not None:
        query = query.filter(Order.status == status)
    return query.order_by(Order.id.desc()).offset(offset).limit(limit).all()


@app.get("/api/orders/{order_id}", response_model=OrderResponse, tags=["Заказы"])
def get_order(order_id: int, db: Session = Depends(get_db)):
    return find_order(order_id, db)


@app.patch("/api/orders/{order_id}/status", response_model=OrderResponse, tags=["Заказы"])
def update_status(order_id: int, data: StatusUpdate, db: Session = Depends(get_db)):
    order = find_order(order_id, db)
    # Повтор того же статуса допустим. Новый статус проверяем по таблице переходов.
    if data.status != order.status and data.status not in STATUS_TRANSITIONS[order.status]:
        raise HTTPException(409, "Такой переход статуса недоступен")
    order.status = data.status
    db.commit()
    db.refresh(order)
    return order


# API объявлен выше, поэтому /api и /docs доступны вместе с сайтом на одном порту.
FRONTEND = Path(__file__).resolve().parent.parent / "client" / "dist"
app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
