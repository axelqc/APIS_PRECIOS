"""
Customer Service API — dportenis.mx
Mock server que implementa los 7 endpoints de service_agent_tools.yaml.
Puerto: 8004

Ejecutar:
    pip install flask
    python service_agent_api.py
"""

from flask import Flask, request, jsonify
from datetime import date, timedelta, datetime
import uuid

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Datos mock
# ---------------------------------------------------------------------------

ORDERS = {
    "DP-44821": {
        "order_id": "DP-44821",
        "customer_id": "CUS-MX-44821",
        "order_date": "2025-01-10",
        "status": "delivered",
        "items": [
            {"sku": "ASICS-GT2160-28", "name": "Tenis Asics GT-2160 Hombre", "size": "28", "quantity": 1, "price_paid": 2104.0}
        ],
        "delivery_address": {"city": "Monterrey", "state": "Nuevo León"},
        "tracking": {
            "carrier": "FedEx",
            "tracking_number": "FX-MX-90241882",
            "current_status": "Entregado",
            "estimated_delivery": "2025-01-13",
        },
        "days_since_delivery": 2,
    }
}

RETURN_POLICIES = {
    "size_exchange":      {"return_type": "exchange",    "requires_packaging": False, "days_window": 30, "policy_note": "Cambio de talla gratuito dentro de 30 días desde la entrega. Producto en condición original."},
    "defective_product":  {"return_type": "full_refund", "requires_packaging": False, "days_window": 30, "policy_note": "Reembolso completo por producto defectuoso. No requiere empaque original."},
    "wrong_item":         {"return_type": "full_refund", "requires_packaging": True,  "days_window": 30, "policy_note": "Reembolso completo si el artículo no coincide con lo pedido."},
    "change_of_mind":     {"return_type": "store_credit","requires_packaging": True,  "days_window": 30, "policy_note": "Crédito de tienda por arrepentimiento. Producto sin usar, con empaque original."},
    "damaged_in_transit": {"return_type": "full_refund", "requires_packaging": False, "days_window": 30, "policy_note": "Reembolso completo por daño en tránsito. Toma fotos como evidencia."},
}

STORES = {
    "Monterrey": [
        {"store_id": "MTY-01", "store_name": "dportenis Plaza Fiesta San Agustín", "address": "Av. Gómez Morín 9009, San Pedro", "hours": "Lun-Dom 11:00-21:00"},
        {"store_id": "MTY-02", "store_name": "dportenis Galerías Valle Oriente",  "address": "Av. Lázaro Cárdenas 1000, Garza García", "hours": "Lun-Dom 11:00-21:00"},
        {"store_id": "MTY-03", "store_name": "dportenis Citadel",                 "address": "Blvd. Antonio L. Rodríguez 3000, Apodaca", "hours": "Lun-Dom 11:00-21:00"},
    ],
    "CDMX": [
        {"store_id": "CDM-01", "store_name": "dportenis Antara Fashion Hall", "address": "Ejército Nacional 843B, Polanco", "hours": "Lun-Dom 11:00-21:00"},
    ],
    "Guadalajara": [
        {"store_id": "GDL-01", "store_name": "dportenis Andares", "address": "Blvd. Puerta de Hierro 4965, Zapopan", "hours": "Lun-Dom 11:00-21:00"},
    ],
}

INVENTORY_STORES = {
    ("ASICS-GT2160-28", "28", "Monterrey"): {"MTY-01": 1, "MTY-02": 0, "MTY-03": 2},
    ("ASICS-GT2160-28", "27.5", "Monterrey"): {"MTY-01": 3, "MTY-02": 1, "MTY-03": 0},
    ("NIKE-AM270-275", "27.5", "Monterrey"): {"MTY-01": 2, "MTY-02": 2, "MTY-03": 1},
}

LOYALTY = {
    "CUS-MX-44821": {"points_balance": 1800, "mxn_equivalent": 360.0}
}

CASES = {}

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.route("/v1/orders", methods=["GET"])
def get_order_details():
    order_id = request.args.get("order_id")
    customer_id = request.args.get("customer_id")

    if order_id:
        order = ORDERS.get(order_id)
        if not order:
            return jsonify({"error": f"Pedido {order_id} no encontrado"}), 404
        return jsonify(order)

    if customer_id:
        # Return most recent order
        customer_orders = [o for o in ORDERS.values() if o["customer_id"] == customer_id]
        if not customer_orders:
            return jsonify({"error": f"No hay pedidos para el cliente {customer_id}"}), 404
        latest = sorted(customer_orders, key=lambda o: o["order_date"], reverse=True)[0]
        return jsonify(latest)

    return jsonify({"error": "Proporciona order_id o customer_id"}), 400


@app.route("/v1/orders/<order_id>/return-eligibility", methods=["GET"])
def check_return_eligibility(order_id):
    reason = request.args.get("reason", "change_of_mind")
    order = ORDERS.get(order_id)
    if not order:
        return jsonify({"error": f"Pedido {order_id} no encontrado"}), 404

    days_since = order.get("days_since_delivery", 0)
    policy = RETURN_POLICIES.get(reason, RETURN_POLICIES["change_of_mind"])
    window = policy["days_window"]
    days_remaining = window - days_since
    eligible = days_remaining > 0 and order["status"] == "delivered"

    return jsonify({
        "order_id": order_id,
        "eligible": eligible,
        "reason": reason,
        "days_remaining": max(0, days_remaining),
        "return_type": policy["return_type"],
        "policy_note": policy["policy_note"],
        "requires_original_packaging": policy["requires_packaging"],
    })


@app.route("/v1/orders/<order_id>/return-label", methods=["POST"])
def generate_return_label(order_id):
    body = request.get_json() or {}
    reason = body.get("return_reason", "size_exchange")
    email = body.get("customer_email", "cliente@email.com")
    dropoff = body.get("preferred_dropoff", "OXXO")
    order = ORDERS.get(order_id)
    if not order:
        return jsonify({"error": f"Pedido {order_id} no encontrado"}), 404

    label_id = f"LBL-{uuid.uuid4().hex[:8].upper()}"
    tracking_return = f"FX-RETURN-{uuid.uuid4().hex[:10].upper()}"
    valid_until = str(date.today() + timedelta(days=15))

    dropoff_instructions = {
        "OXXO": f"Lleva tu paquete a cualquier OXXO con esta guía impresa o en tu teléfono. Código: {tracking_return}.",
        "BBVA": f"Deposita el paquete en cualquier sucursal BBVA. Referencia: {tracking_return}.",
        "tienda_dportenis": "Lleva el paquete a cualquier tienda dportenis con tu confirmación de devolución.",
    }.get(dropoff, "Entrega en el punto autorizado.")

    return jsonify({
        "order_id": order_id,
        "label_id": label_id,
        "carrier": "FedEx",
        "tracking_return": tracking_return,
        "dropoff_instructions": dropoff_instructions,
        "email_sent_to": email,
        "label_valid_until": valid_until,
    })


@app.route("/v1/orders/<order_id>/exchange", methods=["POST"])
def reserve_exchange_item(order_id):
    body = request.get_json() or {}
    sku = body.get("sku", "")
    new_size = body.get("new_size", "")
    method = body.get("fulfillment_method", "ship_to_home")
    store = body.get("pickup_store", "")
    customer_id = body.get("customer_id", "")

    exchange_id = f"EXC-{uuid.uuid4().hex[:8].upper()}"
    expires = datetime.utcnow() + timedelta(hours=48)
    ready = str(date.today() + timedelta(days=2)) if method == "ship_to_home" else str(date.today() + timedelta(days=1))

    return jsonify({
        "exchange_id": exchange_id,
        "original_order_id": order_id,
        "new_item": {"sku": sku, "size": new_size, "name": f"Artículo {sku} talla {new_size}"},
        "fulfillment_method": method,
        "pickup_store": store if method == "store_pickup" else None,
        "reservation_expires": expires.isoformat() + "Z",
        "estimated_ready": ready,
    })


@app.route("/v1/stores/stock", methods=["GET"])
def get_store_availability():
    sku = request.args.get("sku", "")
    size = request.args.get("size", "")
    city = request.args.get("city", "Monterrey")

    city_stores = STORES.get(city, STORES.get("Monterrey"))
    inventory_key = (sku, size, city)
    inventory = INVENTORY_STORES.get(inventory_key, {s["store_id"]: 0 for s in city_stores})

    stores_with_stock = []
    for store in city_stores:
        units = inventory.get(store["store_id"], 0)
        if units > 0:
            stores_with_stock.append({**store, "units_available": units})

    return jsonify({
        "sku": sku,
        "size": size,
        "city": city,
        "stores": stores_with_stock,
        "total_stores_with_stock": len(stores_with_stock),
    })


@app.route("/v1/customers/<customer_id>/loyalty/credit", methods=["POST"])
def credit_hot_fashion_points(customer_id):
    body = request.get_json() or {}
    points = int(body.get("points", 0))
    reason = body.get("reason", "delivery_delay")
    order_id = body.get("order_id", "")

    if points < 50 or points > 1000:
        return jsonify({"error": "Los puntos a acreditar deben estar entre 50 y 1000"}), 400

    current = LOYALTY.get(customer_id, {"points_balance": 0, "mxn_equivalent": 0.0})
    new_balance = current["points_balance"] + points
    new_mxn = round(new_balance * 0.20, 2)

    LOYALTY[customer_id] = {"points_balance": new_balance, "mxn_equivalent": new_mxn}

    reason_msg = {
        "delivery_delay": "retraso en la entrega",
        "size_inconvenience": "inconveniente con la talla",
        "defective_product": "producto con defecto",
        "wrong_item": "artículo incorrecto",
        "damaged_packaging": "empaque dañado",
    }.get(reason, reason)

    return jsonify({
        "customer_id": customer_id,
        "points_credited": points,
        "new_balance": new_balance,
        "mxn_value": new_mxn,
        "confirmation_message": f"Se acreditaron {points} puntos Hot Fashion (${points * 0.20:.2f} MXN) por {reason_msg}. Tu nuevo saldo es {new_balance} puntos (${new_mxn:.2f} MXN).",
    })


@app.route("/v1/cases/escalate", methods=["POST"])
def escalate_to_human():
    body = request.get_json() or {}
    customer_id = body.get("customer_id", "")
    order_id = body.get("order_id", "")
    summary = body.get("issue_summary", "")
    priority = body.get("priority", "medium")
    reason = body.get("reason_for_escalation", "")

    case_id = f"CASE-{uuid.uuid4().hex[:8].upper()}"
    response_times = {"low": "48-72 horas", "medium": "24 horas", "high": "4-8 horas", "urgent": "1-2 horas"}

    CASES[case_id] = {"customer_id": customer_id, "order_id": order_id, "summary": summary, "priority": priority}

    return jsonify({
        "case_id": case_id,
        "assigned_to": "Equipo de Soporte dportenis",
        "estimated_response_time": response_times.get(priority, "24 horas"),
        "contact_channel": "whatsapp" if priority in ["high", "urgent"] else "email",
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "service_agent_api", "port": 8004})


if __name__ == "__main__":
    print("🟢 Customer Service API corriendo en http://localhost:8004")
    app.run(port=8004, debug=False)
