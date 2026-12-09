"""Начальное меню. Добавляется только при первом создании базы."""
from .models import Pizza

MENU = [
    ("Пепперони", "Пикантная пепперони, моцарелла и насыщенный томатный соус. Та самая классика.", 549, "meat", True, "pepperoni.jpg"),
    ("Маргарита", "Моцарелла, томатный соус и свежий базилик. Когда всё на своём месте.", 399, "vegetarian", False, "margherita.jpg"),
    ("Четыре сыра", "Моцарелла, чеддер, пармезан и сыр с голубой плесенью на сливочной основе.", 599, "vegetarian", False, "four-cheese.jpg"),
    ("Цыплёнок BBQ", "Нежный цыплёнок, красный лук, моцарелла и соус барбекю с дымным характером.", 599, "meat", False, "bbq.jpg"),
    ("Грибная", "Шампиньоны, моцарелла, пармезан и сливочный соус с ароматными травами.", 499, "vegetarian", False, "mushroom.jpg"),
    ("Овощная", "Сладкий перец, томаты, брокколи, красный лук, оливки и моцарелла.", 499, "vegetarian", False, "veggie.jpg"),
]


def seed_menu(db):
    if db.query(Pizza).count() == 0:
        for name, description, price, category, spicy, image in MENU:
            db.add(Pizza(
                name=name, description=description, price=price,
                price_30=price + 150, price_35=price + 300,
                category=category, spicy=spicy, image=image,
            ))
        db.commit()
