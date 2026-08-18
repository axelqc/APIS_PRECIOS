"""
Deal Hunter API — dportenis.mx
Mock server que implementa los 6 endpoints de deal_hunter_tools.yaml.
Puerto: 8001

Ejecutar:
    pip install flask
    python deal_hunter_api.py
"""

from flask import Flask, request, jsonify
from datetime import date, timedelta
import math

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Datos mock — refleja el perfil de Carlos Reyes (demo)
# ---------------------------------------------------------------------------

PRODUCTS = {
    "ASICS-GT2160-28": {
        "sku": "ASICS-GT2160-28",
        "name": "Tenis Asics GT-2160 Hombre Talla 28",
        "regular_price": 2499.00,
        "promo_price": 2104.00,
        "currency": "MXN",
    },
    "NIKE-AM270-275": {
        "sku": "NIKE-AM270-275",
        "name": "Nike Air Max 270 Hombre Talla 27.5",
        "regular_price": 3199.00,
        "promo_price": None,
        "currency": "MXN",
    },
    "ADIDAS-SHORT-KC4952": {
        "sku": "ADIDAS-SHORT-KC4952",
        "name": "Short adidas Adi365 Hombre",
        "regular_price": 649.00,
        "promo_price": None,
        "currency": "MXN",
    },
    "ADIDAS-PLAYERA-KZ0027": {
        "sku": "ADIDAS-PLAYERA-KZ0027",
        "name": "Playera adidas Adizero Running Hombre",
        "regular_price": 799.00,
        "promo_price": None,
        "currency": "MXN",
    },
}

LOYALTY = {
    "CUS-MX-44821": {
        "customer_id": "CUS-MX-44821",
        "points_balance": 1800,
        "mxn_equivalent": 360.00,
        "tier": "plus",
    }
}

BANK_PROMOS = [
    {
        "bank": "BBVA",
        "discount_type": "percentage_off",
        "discount_value": 15.0,
        "conditions": "Tarjetas de crédito BBVA. Mínimo $499.",
        "valid_until": str(date.today() + timedelta(days=30)),
        "applies_to": ["running", "training", "casual", "basketball", "padel"],
    },
    {
        "bank": "Banorte",
        "discount_type": "percentage_off",
        "discount_value": 15.0,
        "conditions": "Tarjetas de crédito Banorte. Mínimo $499.",
        "valid_until": str(date.today() + timedelta(days=30)),
        "applies_to": ["running", "training", "casual"],
    },
    {
        "bank": "Aplazo",
        "discount_type": "percentage_off",
        "discount_value": 10.0,
        "conditions": "Pago con Aplazo en la app dportenis.",
        "valid_until": str(date.today() + timedelta(days=60)),
        "applies_to": ["running", "training", "casual", "basketball", "padel", "futbol"],
    },
    {
        "bank": "PayPal",
        "discount_type": "percentage_off",
        "discount_value": 10.0,
        "conditions": "Primera compra con PayPal.",
        "valid_until": str(date.today() + timedelta(days=60)),
        "applies_to": ["running", "training", "casual"],
    },
    {
        "bank": "SPEI",
        "discount_type": "percentage_off",
        "discount_value": 20.0,
        "conditions": "Primera compra pagando con SPEI. Mínimo $999.",
        "valid_until": str(date.today() + timedelta(days=90)),
        "applies_to": ["running", "training", "casual", "basketball"],
    },
    {
        "bank": "App",
        "discount_type": "percentage_off",
        "discount_value": 15.0,
        "conditions": "Compra desde la App dportenis (iOS/Android).",
        "valid_until": str(date.today() + timedelta(days=90)),
        "applies_to": ["running", "training", "casual", "basketball", "padel", "futbol", "kids"],
    },
    {
        "bank": "MercadoPago",
        "discount_type": "cashback",
        "discount_value": 8.0,
        "conditions": "Cashback con MercadoPago. Máximo $200 de regreso.",
        "valid_until": str(date.today() + timedelta(days=15)),
        "applies_to": ["running", "casual"],
    },
]

MSI_RATES = {
    3:  {"BBVA": 0.0, "Banorte": 0.0, "Citibanamex": 0.0, "HSBC": 0.0, "Santander": 0.0},
    6:  {"BBVA": 0.0, "Banorte": 0.0, "Citibanamex": 0.0, "HSBC": 0.0, "Santander": 0.0},
    9:  {"BBVA": 0.0, "Banorte": 0.0, "Citibanamex": 4.5, "HSBC": 4.5, "Santander": 4.5},
    12: {"BBVA": 0.0, "Banorte": 0.0, "Citibanamex": 7.0, "HSBC": 7.0, "Santander": 7.0},
}

ACTIVE_PROMOS = [
    {
        "promo_id": "HF-2025",
        "name": "Hot Fashion",
        "description": "Gana puntos Hot Fashion en cada compra: 1 punto por cada $10 MXN.",
        "discount_type": "loyalty_points",
        "discount_value": 0.0,
        "applies_to_categories": ["running", "training", "futbol", "casual", "basketball", "padel", "trail", "kids"],
        "valid_from": "2025-01-01",
        "valid_until": "2025-12-31",
        "min_items": 1,
    },
    {
        "promo_id": "2ND-30-JUL25",
        "name": "30% en 2do artículo",
        "description": "30% de descuento en el segundo artículo de menor precio al comprar 2 o más.",
        "discount_type": "percentage_off",
        "discount_value": 30.0,
        "applies_to_categories": ["running", "training", "casual", "kids"],
        "valid_from": str(date.today() - timedelta(days=5)),
        "valid_until": str(date.today() + timedelta(days=20)),
        "min_items": 2,
    },
]

CARTS = {}  # cart_id -> cart data

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.route("/v1/products/<product_sku>/price", methods=["GET"])
def get_product_price(product_sku):
    channel = request.args.get("channel", "web")
    product = PRODUCTS.get(product_sku.upper(), PRODUCTS.get(product_sku))
    if not product:
        # Return a generic product so the demo doesn't break with unknown SKUs
        return jsonify({
            "sku": product_sku,
            "name": f"Producto {product_sku}",
            "regular_price": 1999.00,
            "promo_price": None,
            "currency": "MXN",
            "channel": channel,
        })
    return jsonify({**product, "channel": channel})


@app.route("/v1/customers/<customer_id>/loyalty/balance", methods=["GET"])
def get_hot_fashion_points(customer_id):
    loyalty = LOYALTY.get(customer_id)
    if not loyalty:
        return jsonify({
            "customer_id": customer_id,
            "points_balance": 0,
            "mxn_equivalent": 0.0,
            "tier": "standard",
        })
    return jsonify(loyalty)


@app.route("/v1/promotions/bank", methods=["GET"])
def get_bank_promotions():
    bank = request.args.get("bank")
    category = request.args.get("product_category")
    promos = BANK_PROMOS
    if bank:
        promos = [p for p in promos if p["bank"].upper() == bank.upper()]
    if category:
        promos = [p for p in promos if category in p.get("applies_to", [])]
    return jsonify(promos)


@app.route("/v1/promotions/msi", methods=["GET"])
def calculate_msi_cost():
    price = float(request.args.get("price", 0))
    bank = request.args.get("bank", "BBVA")
    results = []
    for months, bank_rates in MSI_RATES.items():
        rate = bank_rates.get(bank, None)
        if rate is None:
            continue
        if price < 400:
            available = False
        else:
            available = True
        monthly = price / months if rate == 0 else (price * (rate / 100) * math.pow(1 + rate / 100, months)) / (math.pow(1 + rate / 100, months) - 1)
        total = monthly * months
        results.append({
            "months": months,
            "monthly_payment": round(monthly, 2),
            "total_cost": round(total, 2),
            "interest_rate": rate,
            "available": available,
        })
    return jsonify(results)


@app.route("/v1/promotions/active", methods=["GET"])
def get_active_promotions():
    category = request.args.get("category")
    query_date_str = request.args.get("date", str(date.today()))
    try:
        query_date = date.fromisoformat(query_date_str)
    except ValueError:
        query_date = date.today()

    promos = []
    for p in ACTIVE_PROMOS:
        valid_from = date.fromisoformat(p["valid_from"])
        valid_until = date.fromisoformat(p["valid_until"])
        if valid_from <= query_date <= valid_until:
            if category is None or category in p.get("applies_to_categories", []):
                promos.append(p)
    return jsonify(promos)


@app.route("/v1/carts/<cart_id>/loyalty", methods=["POST"])
def apply_points_to_cart(cart_id):
    body = request.get_json() or {}
    customer_id = body.get("customer_id", "")
    points_to_redeem = int(body.get("points_to_redeem", 0))

    loyalty = LOYALTY.get(customer_id, {"points_balance": 0, "mxn_equivalent": 0})
    available = loyalty["points_balance"]

    if points_to_redeem < 100:
        return jsonify({"error": "Mínimo 100 puntos para canjear"}), 400
    if points_to_redeem > available:
        return jsonify({"error": "Puntos insuficientes"}), 400

    discount = round(points_to_redeem * 0.20, 2)
    remaining = available - points_to_redeem

    # Update mock loyalty balance
    if customer_id in LOYALTY:
        LOYALTY[customer_id]["points_balance"] = remaining
        LOYALTY[customer_id]["mxn_equivalent"] = round(remaining * 0.20, 2)

    cart_total = CARTS.get(cart_id, {}).get("total", 2104.00)
    new_total = max(0, cart_total - discount)
    CARTS[cart_id] = {"total": new_total}

    return jsonify({
        "cart_id": cart_id,
        "points_redeemed": points_to_redeem,
        "discount_applied_mxn": discount,
        "new_cart_total": new_total,
        "remaining_points": remaining,
    })


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "deal_hunter_api", "port": 8001})


if __name__ == "__main__":
    print("🟢 Deal Hunter API corriendo en http://localhost:8001")
    app.run(port=8001, debug=False)
