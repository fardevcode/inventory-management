"""
Tests for restocking API endpoints and the pricing fields on demand forecasts.
"""
import pytest


class TestRestockOrdersEndpoints:
    """Test suite for restock order endpoints."""

    def test_demand_forecasts_have_restock_fields(self, client):
        """Every forecast must carry cost, supplier and lead time."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for forecast in response.json():
            assert isinstance(forecast["unit_cost"], (int, float))
            assert forecast["unit_cost"] > 0
            assert forecast["supplier"]
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["lead_time_days"] > 0

    def test_create_restock_order(self, client):
        """Test submitting a valid restock order."""
        forecast = client.get("/api/demand").json()[0]
        payload = {
            "budget": 100000,
            "items": [{"sku": forecast["item_sku"], "quantity": 10}],
        }

        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert order["budget"] == 100000
        assert order["lead_time_days"] == forecast["lead_time_days"]
        assert "T" in order["expected_delivery"]

    def test_restock_order_total_uses_server_prices(self, client):
        """Totals are computed from forecast data, not client input."""
        forecast = client.get("/api/demand").json()[0]
        payload = {
            "budget": 100000,
            "items": [{"sku": forecast["item_sku"], "quantity": 7}],
        }

        order = client.post("/api/restock-orders", json=payload).json()

        expected = round(7 * forecast["unit_cost"], 2)
        assert abs(order["total_cost"] - expected) < 0.01
        assert order["items"][0]["unit_cost"] == forecast["unit_cost"]
        assert abs(order["items"][0]["line_total"] - expected) < 0.01

    def test_restock_order_lead_time_is_longest_item(self, client):
        """Order lead time equals the slowest line item."""
        forecasts = client.get("/api/demand").json()
        fastest = min(forecasts, key=lambda f: f["lead_time_days"])
        slowest = max(forecasts, key=lambda f: f["lead_time_days"])
        payload = {
            "budget": 1000000,
            "items": [
                {"sku": fastest["item_sku"], "quantity": 1},
                {"sku": slowest["item_sku"], "quantity": 1},
            ],
        }

        order = client.post("/api/restock-orders", json=payload).json()
        assert order["lead_time_days"] == slowest["lead_time_days"]

    def test_restock_order_over_budget_rejected(self, client):
        """An order costing more than the budget returns 400."""
        forecast = client.get("/api/demand").json()[0]
        payload = {
            "budget": 1,
            "items": [{"sku": forecast["item_sku"], "quantity": 100}],
        }

        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 400
        assert "exceeds budget" in response.json()["detail"].lower()

    def test_restock_order_unknown_sku_rejected(self, client):
        """An unknown SKU returns 400."""
        payload = {"budget": 1000, "items": [{"sku": "NOPE-000", "quantity": 1}]}

        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_restock_order_invalid_quantity_rejected(self, client, quantity):
        """Zero or negative quantities fail validation."""
        forecast = client.get("/api/demand").json()[0]
        payload = {
            "budget": 1000,
            "items": [{"sku": forecast["item_sku"], "quantity": quantity}],
        }

        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 422

    def test_restock_order_empty_items_rejected(self, client):
        """An order with no items fails validation."""
        response = client.post("/api/restock-orders", json={"budget": 1000, "items": []})
        assert response.status_code == 422

    def test_get_restock_orders_newest_first(self, client):
        """Submitted orders are listed, newest first."""
        forecast = client.get("/api/demand").json()[0]
        payload = {
            "budget": 100000,
            "items": [{"sku": forecast["item_sku"], "quantity": 1}],
        }
        first = client.post("/api/restock-orders", json=payload).json()
        second = client.post("/api/restock-orders", json=payload).json()

        response = client.get("/api/restock-orders")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        ids = [o["id"] for o in data]
        assert ids.index(second["id"]) < ids.index(first["id"])
