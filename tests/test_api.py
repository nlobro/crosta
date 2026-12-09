"""Проверки бизнес-логики на отдельной временной SQLite. Рабочая БД не меняется."""
import os
import tempfile
import unittest

temporary = tempfile.TemporaryDirectory(prefix="pizza-tests-")
os.environ["PIZZA_DATABASE_URL"] = "sqlite:///" + temporary.name.replace("\\", "/") + "/test.db"

from fastapi.testclient import TestClient
from backend.database import Base, engine
from backend.main import app


class PizzaAPITests(unittest.TestCase):
    def setUp(self):
        self.context = TestClient(app)
        self.client = self.context.__enter__()

    def tearDown(self):
        self.context.__exit__(None, None, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()

    @classmethod
    def tearDownClass(cls):
        engine.dispose()
        temporary.cleanup()

    def order_body(self, **changes):
        body = {"customer_name": "Тестовый покупатель", "phone": "+7 999 123-45-67",
                "items": [{"pizza_id": 1, "size": 35, "quantity": 2},
                          {"pizza_id": 2, "size": 25, "quantity": 1}]}
        body.update(changes)
        return body

    def test_catalog_filters_and_russian_search(self):
        self.assertEqual(len(self.client.get("/api/pizzas").json()), 6)
        self.assertEqual(len(self.client.get("/api/pizzas?category=meat").json()), 2)
        self.assertEqual(len(self.client.get("/api/pizzas?spicy=true").json()), 1)
        self.assertEqual(self.client.get("/api/pizzas?search=ГРИБНАЯ").json()[0]["name"], "Грибная")
        self.assertEqual(self.client.get("/api/pizzas?search=%27%20OR%201=1").json(), [])
        self.assertEqual(self.client.get("/api/pizzas?category=wrong").status_code, 422)

    def test_menu_create_edit_hide_and_restore(self):
        body = {"name": "Новая пицца", "description": "Описание новой пиццы",
                "price": 500, "price_30": 650, "price_35": 800,
                "category": "meat", "image": "bbq.jpg"}
        response = self.client.post("/api/pizzas", json=body)
        self.assertEqual(response.status_code, 201)
        pizza_id = response.json()["id"]
        body["price"] = 600
        self.assertEqual(self.client.put(f"/api/pizzas/{pizza_id}", json=body).json()["price"], 600)
        self.assertEqual(self.client.delete(f"/api/pizzas/{pizza_id}").status_code, 204)
        self.assertEqual(len(self.client.get("/api/pizzas").json()), 6)
        self.assertEqual(len(self.client.get("/api/pizzas?include_hidden=true").json()), 7)
        body["active"] = True
        self.client.put(f"/api/pizzas/{pizza_id}", json=body)
        self.assertEqual(len(self.client.get("/api/pizzas").json()), 7)

    def test_server_total_and_price_tampering(self):
        response = self.client.post("/api/orders", json=self.order_body())
        self.assertEqual(response.status_code, 201)
        order = response.json()
        self.assertEqual(order["total"], (549 + 300) * 2 + 399)
        self.assertEqual(order["status"], "new")
        self.assertEqual(self.client.post("/api/orders", json=self.order_body(total=1)).status_code, 422)
        item = {"pizza_id": 1, "size": 30, "quantity": 1, "unit_price": 1}
        self.assertEqual(self.client.post("/api/orders", json=self.order_body(items=[item])).status_code, 422)

    def test_invalid_orders_are_not_saved(self):
        cases = [self.order_body(items=[]), self.order_body(phone="123"), self.order_body(customer_name="  "),
                 self.order_body(order_type="delivery", address=""),
                 self.order_body(items=[{"pizza_id": 1, "size": 28, "quantity": 1}]),
                 self.order_body(items=[{"pizza_id": 1, "size": 25, "quantity": -1}]),
                 self.order_body(items=[{"pizza_id": 1, "size": 25, "quantity": 1.5}]),
                 self.order_body(items=[{"pizza_id": 1, "size": 25, "quantity": 20}] * 3)]
        for body in cases:
            with self.subTest(body=body):
                self.assertEqual(self.client.post("/api/orders", json=body).status_code, 422)
        self.assertEqual(self.client.get("/api/orders").json(), [])

    def test_unknown_pizza_rolls_back_whole_order(self):
        body = self.order_body()
        body["items"].append({"pizza_id": 9999, "size": 25, "quantity": 1})
        self.assertEqual(self.client.post("/api/orders", json=body).status_code, 404)
        self.assertEqual(self.client.get("/api/orders").json(), [])

    def test_hidden_pizza_cannot_be_ordered(self):
        self.client.delete("/api/pizzas/1")
        self.assertEqual(self.client.post("/api/orders", json=self.order_body()).status_code, 409)
        self.assertEqual(self.client.get("/api/orders").json(), [])

    def test_halves_price_and_order_history(self):
        pizza = self.client.get("/api/pizzas/2").json()
        del pizza["id"]
        pizza["price"] = 400
        pizza["price_35"] = 700
        self.client.put("/api/pizzas/2", json=pizza)

        body = self.order_body(items=[
            {"pizza_id": 1, "second_pizza_id": 2, "size": 35, "quantity": 2},
            {"pizza_id": 2, "size": 25, "quantity": 1},
        ])
        response = self.client.post("/api/orders", json=body)
        self.assertEqual(response.status_code, 201)
        order = response.json()
        self.assertEqual(order["total"], 1950)
        self.assertEqual(order["items"][0]["second_pizza_id"], 2)
        self.assertEqual(order["items"][0]["unit_price"], 775)
        self.assertIsNone(order["items"][1]["second_pizza_id"])

        pizza.update(name="Новая Маргарита", price=1000)
        self.client.put("/api/pizzas/2", json=pizza)
        saved = self.client.get(f"/api/orders/{order['id']}").json()
        self.assertEqual(saved["items"][0]["name"], "Две половинки: Пепперони / Маргарита")
        self.assertEqual(saved["total"], 1950)

    def test_independent_size_prices_for_catalog_and_orders(self):
        pizza = self.client.get("/api/pizzas/1").json()
        del pizza["id"]
        pizza.update(price=510, price_30=650, price_35=990)
        self.assertEqual(self.client.put("/api/pizzas/1", json=pizza).status_code, 200)
        self.assertEqual(self.client.put("/api/pizzas/1", json={**pizza, "price_30": -1}).status_code, 422)
        del pizza["price_35"]
        self.assertEqual(self.client.put("/api/pizzas/1", json=pizza).status_code, 422)

        with TestClient(app) as restarted:
            saved = restarted.get("/api/pizzas").json()[0]
            self.assertEqual((saved["price"], saved["price_30"], saved["price_35"]), (510, 650, 990))
            response = restarted.post("/api/orders", json=self.order_body(items=[
                {"pizza_id": 1, "size": 25, "quantity": 1},
                {"pizza_id": 1, "size": 30, "quantity": 1},
                {"pizza_id": 1, "size": 35, "quantity": 1},
                {"pizza_id": 1, "second_pizza_id": 2, "size": 35, "quantity": 1},
            ]))
            self.assertEqual(response.status_code, 201)
            order = response.json()
            self.assertEqual([item["unit_price"] for item in order["items"]], [510, 650, 990, 845])
            self.assertEqual(order["total"], 2995)

    def test_second_half_must_be_different_and_available(self):
        for second_id, status in [(1, 422), (9999, 404), (2, 409)]:
            with self.subTest(second_id=second_id):
                self.client.delete("/api/pizzas/2")
                item = {"pizza_id": 1, "second_pizza_id": second_id, "size": 30, "quantity": 1}
                response = self.client.post("/api/orders", json=self.order_body(items=[item]))
                self.assertEqual(response.status_code, status)
        self.assertEqual(self.client.get("/api/orders").json(), [])

    def test_old_database_keeps_saved_orders_when_upgraded(self):
        order_id = self.client.post("/api/orders", json=self.order_body()).json()["id"]
        with engine.begin() as connection:
            connection.exec_driver_sql("ALTER TABLE order_items RENAME TO order_items_before_update")
            connection.exec_driver_sql("""
                CREATE TABLE order_items (
                    id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
                    pizza_id INTEGER NOT NULL REFERENCES pizzas(id), name TEXT NOT NULL,
                    size INTEGER NOT NULL, quantity INTEGER NOT NULL, unit_price INTEGER NOT NULL
                )
            """)
            connection.exec_driver_sql("""
                INSERT INTO order_items SELECT id, order_id, pizza_id, name, size, quantity, unit_price
                FROM order_items_before_update
            """)
            connection.exec_driver_sql("DROP TABLE order_items_before_update")
            connection.exec_driver_sql("ALTER TABLE pizzas DROP COLUMN price_30")
            connection.exec_driver_sql("ALTER TABLE pizzas DROP COLUMN price_35")

        with TestClient(app) as upgraded:
            pizza = upgraded.get("/api/pizzas/1").json()
            self.assertEqual((pizza["price"], pizza["price_30"], pizza["price_35"]), (549, 699, 849))
            saved = upgraded.get(f"/api/orders/{order_id}").json()
            self.assertEqual(saved["items"][0]["name"], "Пепперони")
            self.assertIsNone(saved["items"][0]["second_pizza_id"])
            item = {"pizza_id": 1, "second_pizza_id": 2, "size": 30, "quantity": 1}
            self.assertEqual(upgraded.post("/api/orders", json=self.order_body(items=[item])).status_code, 201)

    def test_order_history_survives_menu_changes(self):
        order = self.client.post("/api/orders", json=self.order_body()).json()
        pizza = self.client.get("/api/pizzas/1").json()
        del pizza["id"]
        pizza.update(name="Изменённое название", price=1500)
        self.client.put("/api/pizzas/1", json=pizza)
        self.client.delete("/api/pizzas/1")
        saved = self.client.get(f"/api/orders/{order['id']}").json()
        self.assertEqual(saved["items"][0]["name"], "Пепперони")
        self.assertEqual(saved["items"][0]["unit_price"], 849)
        self.assertEqual(saved["total"], order["total"])

    def test_order_status_flow(self):
        order_id = self.client.post("/api/orders", json=self.order_body()).json()["id"]
        endpoint = f"/api/orders/{order_id}/status"
        self.assertEqual(self.client.patch(endpoint, json={"status": "completed"}).status_code, 409)
        for status in ("cooking", "ready", "completed"):
            response = self.client.patch(endpoint, json={"status": status})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], status)
        self.assertEqual(len(self.client.get("/api/orders?status=completed").json()), 1)
        self.assertEqual(self.client.patch(endpoint, json={"status": "new"}).status_code, 409)

    def test_cancellation_and_delivery(self):
        response = self.client.post("/api/orders", json=self.order_body(order_type="delivery", address="Учебная улица, дом 5"))
        self.assertEqual(response.status_code, 201)
        endpoint = f"/api/orders/{response.json()['id']}/status"
        self.assertEqual(self.client.patch(endpoint, json={"status": "cancelled"}).status_code, 200)
        self.assertEqual(self.client.patch(endpoint, json={"status": "cooking"}).status_code, 409)

    def test_order_survives_application_restart(self):
        order = self.client.post("/api/orders", json=self.order_body()).json()
        with TestClient(app) as another_client:
            self.assertEqual(another_client.get(f"/api/orders/{order['id']}").json()["total"], order["total"])
            self.assertEqual(len(another_client.get("/api/pizzas").json()), 6)

    def test_site_and_docs(self):
        for path in ("/", "/admin.html", "/docs", "/openapi.json", "/api/health", "/img/pepperoni.jpg"):
            self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get("/api/orders/99999").status_code, 404)


if __name__ == "__main__":
    unittest.main()
