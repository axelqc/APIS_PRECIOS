"""
Personal Shopper API — dportenis.mx
Mock server que implementa los 6 endpoints de personal_shopper_tools.yaml.
Puerto: 8003

Ejecutar:
    pip install flask
    python personal_shopper_api.py
"""

from flask import Flask, request, jsonify
from datetime import date, timedelta, datetime

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Datos mock
# ---------------------------------------------------------------------------

PURCHASE_HISTORY = {
    "CUS-MX-44821": [
        {"sku": "ADIDAS-SHORT-KC4952",  "name": "Short adidas Adi365 Hombre", "size": "M", "category": "ropa", "purchase_date": "2024-11-20", "price_paid": 649.0},
        {"sku": "ADIDAS-PLAYERA-KZ0027", "name": "Playera adidas Adizero Running Hombre", "size": "M", "category": "ropa", "purchase_date": "2024-11-20", "price_paid": 799.0},
        {"sku": "ASICS-GT2160-28",       "name": "Tenis Asics GT-2160 Hombre Talla 28", "size": "28", "category": "calzado", "purchase_date": "2025-01-10", "price_paid": 2104.0},
    ]
}

OUTFITS = {
    ("half_marathon", "M"): {
        "activity": "half_marathon",
        "gender": "M",
        "outfit_name": "Outfit Running Media Maratón — Hombre",
        "items": [
            {"sku": "ASICS-GT2160-HOMBRE", "name": "Tenis Asics GT-2160 Running", "category": "calzado", "price_mxn": 2104.0, "why": "Soporte y amortiguación óptima para distancias largas"},
            {"sku": "ADIDAS-PLAYERA-KZ0027", "name": "Playera adidas Adizero Running", "category": "ropa", "price_mxn": 799.0, "why": "Tejido ultraligero y transpirable para running de alto rendimiento"},
            {"sku": "ADIDAS-SHORT-KC4952", "name": "Short adidas Adi365 Hombre", "category": "ropa", "price_mxn": 649.0, "why": "Short ligero con bolsillos para gel energético"},
            {"sku": "ASICS-CALCETAS-RUN", "name": "Calcetas Asics Running", "category": "accesorios", "price_mxn": 249.0, "why": "Calcetas técnicas que previenen ampollas"},
        ],
        "total_price_mxn": 3801.0,
        "already_owned": ["ADIDAS-PLAYERA-KZ0027", "ADIDAS-SHORT-KC4952"],
    }
}

ACTIVE_PROMOTIONS = {
    "second_item_30": {
        "promo_id": "2ND-30-JUL25",
        "name": "30% en 2do artículo",
        "description": "30% de descuento en el segundo artículo de menor precio al comprar 2 o más prendas.",
        "discount_value": 30.0,
        "min_items": 2,
        "eligible_categories": ["ropa", "accesorios"],
        "valid_until": str(date.today() + timedelta(days=20)),
        "active": True,
    }
}

INVENTORY = {
    ("ASICS-GT2160-HOMBRE", "28"):    {"available": True, "units": 3, "channel": "web"},
    ("ADIDAS-PLAYERA-KZ0027", "M"):   {"available": True, "units": 8, "channel": "web"},
    ("ADIDAS-SHORT-KC4952", "M"):     {"available": True, "units": 5, "channel": "web"},
    ("ASICS-CALCETAS-RUN", "M"):      {"available": True, "units": 12, "channel": "web"},
    ("HOKA-CLIFTON9-275", "27.5"):    {"available": True, "units": 2, "channel": "web"},
}

COMPLEMENTARY = {
    "ASICS-GT2160-HOMBRE": [
        {"sku": "ASICS-CALCETAS-RUN",    "name": "Calcetas Asics Running", "category": "accesorios", "price_mxn": 249.0, "reason": "Diseñadas específicamente para el GT-2160, previenen ampollas"},
        {"sku": "ADIDAS-SHORT-KC4952",   "name": "Short adidas Adi365",    "category": "ropa",       "price_mxn": 649.0, "reason": "Short ligero ideal para running"},
        {"sku": "ADIDAS-PLAYERA-KZ0027", "name": "Playera adidas Adizero", "category": "ropa",       "price_mxn": 799.0, "reason": "Tecnología HEAT.RDY para mayor transpirabilidad"},
    ],
    "NIKE-AM270-275": [
        {"sku": "NIKE-CALCETA-CREW", "name": "Calceta Nike Crew", "category": "accesorios", "price_mxn": 199.0, "reason": "Calceta casual que complementa el estilo AM270"},
        {"sku": "NIKE-JOGGER-MX",   "name": "Jogger Nike Sportswear", "category": "ropa", "price_mxn": 1299.0, "reason": "Look lifestyle completo con Air Max 270"},
    ],
}

CARTS = {}

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.route("/v1/customers/<customer_id>/purchase-history", methods=["GET"])
def get_purchase_history(customer_id):
    limit = int(request.args.get("limit", 10))
    category = request.args.get("category")
    history = PURCHASE_HISTORY.get(customer_id, [])
    if category:
        history = [h for h in history if h["category"] == category]
    return jsonify({
        "customer_id": customer_id,
        "total_purchases": len(history),
        "items": history[:limit],
    })


@app.route("/v1/outfits/by-activity", methods=["GET"])
def get_outfit_by_activity():
    activity = request.args.get("activity", "running")
    gender = request.args.get("gender", "M")
    customer_id = request.args.get("customer_id")
    budget = request.args.get("budget_mxn", type=float)

    outfit_key = (activity, gender)
    outfit = OUTFITS.get(outfit_key, {
        "activity": activity,
        "gender": gender,
        "outfit_name": f"Outfit {activity.title()} — {'Hombre' if gender == 'M' else 'Mujer'}",
        "items": [
            {"sku": "GENERIC-TENIS", "name": "Tenis para " + activity, "category": "calzado", "price_mxn": 1999.0, "why": "Calzado técnico para " + activity},
        ],
        "total_price_mxn": 1999.0,
        "already_owned": [],
    })

    # Mark already_owned if customer provided
    if customer_id:
        history_skus = [h["sku"] for h in PURCHASE_HISTORY.get(customer_id, [])]
        outfit = {**outfit, "already_owned": [i["sku"] for i in outfit["items"] if i["sku"] in history_skus]}

    return jsonify(outfit)


@app.route("/v1/promotions/second-item", methods=["GET"])
def check_second_item_promo():
    skus = request.args.getlist("skus")
    promo = ACTIVE_PROMOTIONS.get("second_item_30")
    if not promo or not promo["active"]:
        return jsonify({"active": False})

    eligible_items = []
    total_savings = 0.0
    for sku in skus:
        for category_key, items in COMPLEMENTARY.items():
            for item in items:
                if item["sku"] == sku and item["category"] in promo["eligible_categories"]:
                    eligible_items.append(item)

    if len(eligible_items) >= 2:
        cheapest = min(eligible_items, key=lambda x: x["price_mxn"])
        total_savings = round(cheapest["price_mxn"] * promo["discount_value"] / 100, 2)

    return jsonify({
        "active": promo["active"],
        "promo_name": promo["name"],
        "discount_value": promo["discount_value"],
        "eligible_items": eligible_items,
        "potential_savings_mxn": total_savings,
        "valid_until": promo["valid_until"],
        "min_items_required": promo["min_items"],
    })


@app.route("/v1/inventory/check-size", methods=["GET"])
def check_size_stock():
    sku = request.args.get("sku", "")
    size = request.args.get("size", "")
    channel = request.args.get("channel", "web")

    stock = INVENTORY.get((sku, size))
    if stock:
        return jsonify({"sku": sku, "size": size, "channel": channel, **stock})
    return jsonify({"sku": sku, "size": size, "channel": channel, "available": False, "units": 0, "channel_note": "Sin stock en este canal"})


@app.route("/v1/products/<product_sku>/complementary", methods=["GET"])
def get_complementary_items(product_sku):
    budget = request.args.get("budget_mxn", type=float)
    customer_id = request.args.get("customer_id")
    items = COMPLEMENTARY.get(product_sku, [])
    if budget:
        items = [i for i in items if i["price_mxn"] <= budget]
    return jsonify({
        "product_sku": product_sku,
        "complementary_items": items,
        "second_item_promo_active": ACTIVE_PROMOTIONS["second_item_30"]["active"],
    })


@app.route("/v1/carts/<cart_id>/outfit", methods=["POST"])
def add_outfit_to_cart(cart_id):
    body = request.get_json() or {}
    skus = body.get("skus", [])
    customer_id = body.get("customer_id", "")

    # Build cart items from known inventory
    all_items = {**{k: v for d in COMPLEMENTARY.values() for k in [i["sku"] for i in d]}}
    added_items = []
    total = 0.0

    for sku in skus:
        for items_list in COMPLEMENTARY.values():
            for item in items_list:
                if item["sku"] == sku:
                    added_items.append({"sku": sku, "name": item["name"], "price_mxn": item["price_mxn"]})
                    total += item["price_mxn"]
                    break

    CARTS[cart_id] = {"items": added_items, "total": total}
    return jsonify({
        "cart_id": cart_id,
        "customer_id": customer_id,
        "items_added": added_items,
        "subtotal_mxn": round(total, 2),
        "checkout_url": f"https://www.dportenis.mx/cart/{cart_id}",
        "estimated_delivery": str(date.today() + timedelta(days=3)),
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "personal_shopper_api", "port": 8003})


if __name__ == "__main__":
    print("🟢 Personal Shopper API corriendo en http://localhost:8003")
    app.run(port=8003, debug=False)
