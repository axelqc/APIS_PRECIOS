"""
Comparador de Precios API — dportenis.mx
Implementa los 4 endpoints de comparador_precios_tools.yaml.
Puerto: 8005

Este servidor llama a la API real de Tavily para búsquedas web y provee
utilidades para construir la tabla comparativa de precios.

Prerrequisitos:
    pip install flask requests python-dotenv

Variables de entorno:
    TAVILY_API_KEY=tvly-xxxxxxxxxxxx    ← Requerida para búsqueda web real
    PORT=8005                           ← Opcional, default 8005

Ejecutar:
    export TAVILY_API_KEY="tvly-xxxxxxxxxxxx"
    python comparador_precios_api.py

Demo sin API key (modo mock):
    python comparador_precios_api.py --mock
"""

import os
import sys
import uuid
import requests
from datetime import datetime, date, timedelta
from flask import Flask, request, jsonify

app = Flask(__name__)

MOCK_MODE = "--mock" in sys.argv
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")
TAVILY_URL = "https://api.tavily.com/search"

# ---------------------------------------------------------------------------
# Datos mock para modo demo sin API key
# ---------------------------------------------------------------------------

MOCK_SEARCH_RESULTS = {
    "dportenis": {
        "answer": "El precio del producto en dportenis.mx es de $2,104 MXN con envío gratis.",
        "results": [
            {"title": "Tenis Asics GT-2160 Hombre — dportenis.mx", "url": "https://www.dportenis.mx/p/asics-gt2160", "content": "Precio: $2,104 MXN (antes $2,499). Envío gratis a partir de $999. 3 y 6 MSI con BBVA. Disponible en tallas 25-29 cm.", "score": 0.97},
        ],
    },
    "innovasport": {
        "answer": "Innovasport tiene el producto a $2,299 MXN.",
        "results": [
            {"title": "Tenis Asics GT-2160 Hombre — Innovasport", "url": "https://www.innovasport.com/p/asics-gt2160", "content": "Precio: $2,299 MXN. Envío estándar $99. Disponible en tiendas.", "score": 0.91},
        ],
    },
    "netshoes": {
        "answer": "En Netshoes el precio es $2,199 MXN.",
        "results": [
            {"title": "Asics GT-2160 — Netshoes México", "url": "https://www.netshoes.com.mx/p/asics-gt2160", "content": "Precio: $2,199 MXN. Envío gratis en compras mayores a $699.", "score": 0.88},
        ],
    },
    "amazon": {
        "answer": "Amazon México vende el producto a $2,450 MXN.",
        "results": [
            {"title": "Asics GT-2160 Hombre — Amazon.com.mx", "url": "https://www.amazon.com.mx/dp/ASIN123", "content": "Precio: $2,450 MXN. Envío Prime gratis. Vendedor: Asics MX oficial.", "score": 0.85},
        ],
    },
    "liverpool": {
        "answer": "Liverpool tiene el producto a $2,599 MXN.",
        "results": [
            {"title": "Tenis Asics GT-2160 — Liverpool", "url": "https://www.liverpool.com.mx/p/asics-gt2160", "content": "Precio: $2,599 MXN. Envío gratis a tienda. 6 MSI con tarjeta Liverpool.", "score": 0.82},
        ],
    },
}

MOCK_EXTRACT_RESULT = {
    "dportenis.mx": {
        "store": "dportenis.mx",
        "product_name": "Tenis Asics GT-2160 Hombre Talla 28",
        "price_mxn": 2104.0,
        "original_price_mxn": 2499.0,
        "availability": "in_stock",
        "promotions": ["15% BBVA", "15% Banorte", "3 y 6 MSI sin intereses", "Hot Fashion — gana puntos"],
        "shipping": "Envío gratis",
    }
}

DPORTENIS_ADVANTAGES = {
    "active_campaigns": [
        {"name": "Hot Sale dportenis", "description": "Hasta 40% de descuento en marcas seleccionadas.", "valid_until": str(date.today() + timedelta(days=20))},
        {"name": "30% en 2do artículo", "description": "30% de descuento en el segundo artículo de menor precio.", "valid_until": str(date.today() + timedelta(days=20))},
    ],
    "shipping_advantages": [
        "Envío gratis en compras mayores a $999 MXN",
        "Entrega en 1-3 días hábiles a CDMX, MTY, GDL",
        "Entrega express mismo día en Monterrey (pedidos antes de 2pm)",
        "Pick-up en tienda: disponible en más de 30 tiendas en México",
    ],
    "payment_advantages": [
        "BBVA: 15% de descuento con tarjeta de crédito",
        "Banorte: 15% de descuento con tarjeta de crédito",
        "App dportenis: 15% adicional en compras desde la app",
        "SPEI: 20% de descuento en primera compra",
        "Aplazo: 10% de descuento",
        "3, 6 y 9 meses sin intereses con bancos participantes",
    ],
    "loyalty_program": {
        "name": "Hot Fashion",
        "description": "Gana 1 punto por cada $10 MXN de compra. 100 puntos = $20 MXN de descuento.",
        "current_multiplier": 1.0,
    },
    "physical_stores": 34,
    "return_policy": "30 días para devolución o cambio desde la entrega. Guía de devolución prepagada disponible en OXXO o BBVA.",
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def call_tavily(query: str, search_depth: str = "advanced", max_results: int = 8) -> dict:
    """Calls the real Tavily API. Falls back to mock on error."""
    if MOCK_MODE or not TAVILY_API_KEY:
        # Return mock data based on keyword detection
        query_lower = query.lower()
        for key, data in MOCK_SEARCH_RESULTS.items():
            if key in query_lower:
                return {**data, "query": query, "search_id": f"mock-{uuid.uuid4().hex[:8]}"}
        # Default mock
        return {
            "query": query,
            "answer": "Precio aproximado encontrado en la búsqueda.",
            "results": [{"title": f"Resultado para: {query}", "url": "https://www.dportenis.mx", "content": "Consulta el precio actualizado directamente en la tienda.", "score": 0.75}],
            "search_id": f"mock-{uuid.uuid4().hex[:8]}",
        }

    payload = {
        "api_key": TAVILY_API_KEY,
        "query": query,
        "search_depth": search_depth,
        "max_results": max_results,
        "include_answer": True,
    }
    try:
        resp = requests.post(TAVILY_URL, json=payload, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        return {
            "query": query,
            "answer": data.get("answer", ""),
            "results": data.get("results", []),
            "search_id": f"tvly-{uuid.uuid4().hex[:8]}",
        }
    except Exception as e:
        return {
            "query": query,
            "answer": f"Error en búsqueda: {str(e)}",
            "results": [],
            "search_id": f"err-{uuid.uuid4().hex[:8]}",
        }


def detect_store_from_url(url: str) -> str:
    mapping = {
        "dportenis.mx": "dportenis.mx",
        "innovasport.com": "Innovasport",
        "netshoes.com.mx": "Netshoes",
        "amazon.com.mx": "Amazon MX",
        "liverpool.com.mx": "Liverpool",
        "coppel.com": "Coppel",
        "mercadolibre.com.mx": "Mercado Libre",
        "sears.com.mx": "Sears",
    }
    for domain, name in mapping.items():
        if domain in url:
            return name
    return "Tienda externa"


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.route("/v1/comparador/search", methods=["POST"])
def web_search_price():
    body = request.get_json() or {}
    query = body.get("query", "")
    if not query:
        return jsonify({"error": "El campo 'query' es requerido"}), 400

    search_depth = body.get("search_depth", "advanced")
    max_results = int(body.get("max_results", 8))
    max_results = max(1, min(max_results, 20))

    result = call_tavily(query, search_depth, max_results)
    return jsonify(result)


@app.route("/v1/comparador/extract-price", methods=["POST"])
def extract_price_from_url():
    body = request.get_json() or {}
    url = body.get("url", "")
    if not url:
        return jsonify({"error": "El campo 'url' es requerido"}), 400

    extract_fields = body.get("extract_fields", ["price", "name", "availability", "promotions", "shipping"])
    store = detect_store_from_url(url)

    if MOCK_MODE or not TAVILY_API_KEY:
        # Return mock extract based on store
        mock_key = next((k for k in MOCK_EXTRACT_RESULT if k in url), None)
        if mock_key:
            return jsonify({**MOCK_EXTRACT_RESULT[mock_key], "url": url, "extracted_at": datetime.utcnow().isoformat() + "Z"})
        return jsonify({
            "url": url,
            "store": store,
            "product_name": "Producto encontrado",
            "price_mxn": 1999.0,
            "original_price_mxn": None,
            "availability": "in_stock",
            "promotions": [],
            "shipping": "Ver condiciones en tienda",
            "extracted_at": datetime.utcnow().isoformat() + "Z",
        })

    # Use Tavily to scrape the URL
    query = f"precio disponibilidad promociones envio {url}"
    result = call_tavily(query, "advanced", 3)
    content = result.get("answer") or (result["results"][0]["content"] if result.get("results") else "")

    return jsonify({
        "url": url,
        "store": store,
        "product_name": "Extraído de " + store,
        "price_mxn": None,       # Agent LLM parses from `content`
        "original_price_mxn": None,
        "availability": "unknown",
        "promotions": [],
        "shipping": "",
        "raw_content": content,   # Let the LLM parse this
        "extracted_at": datetime.utcnow().isoformat() + "Z",
    })


@app.route("/v1/comparador/build-table", methods=["POST"])
def build_price_comparison_table():
    body = request.get_json() or {}
    product_name = body.get("product_name", "Producto")
    stores_data = body.get("stores_data", [])
    dportenis_first = body.get("dportenis_is_first", True)

    if not stores_data:
        return jsonify({"error": "stores_data no puede estar vacío"}), 400

    # Filter out entries without price
    valid = [s for s in stores_data if s.get("price_mxn") is not None]
    if not valid:
        return jsonify({"error": "Ninguna tienda tiene precio válido"}), 400

    # Sort by price ascending
    sorted_stores = sorted(valid, key=lambda x: x["price_mxn"])
    max_price = max(s["price_mxn"] for s in valid)

    # Build table
    table = []
    for i, store in enumerate(sorted_stores):
        table.append({
            "rank": i + 1,
            "store": store["store"],
            "price_mxn": store["price_mxn"],
            "savings_vs_most_expensive": round(max_price - store["price_mxn"], 2),
            "availability": store.get("availability", "unknown"),
            "promotions": store.get("promotions", ""),
            "shipping": store.get("shipping", ""),
            "url": store.get("url", ""),
        })

    # If dportenis_first, move dportenis to top (keep rank accurate)
    if dportenis_first:
        dp_entries = [r for r in table if "dportenis" in r["store"].lower()]
        others = [r for r in table if "dportenis" not in r["store"].lower()]
        table = dp_entries + others

    # Find dportenis rank
    dp_rank = next((r["rank"] for r in table if "dportenis" in r["store"].lower()), None)
    best_rank = min(r["rank"] for r in table)
    dp_price = next((r["price_mxn"] for r in table if "dportenis" in r["store"].lower()), None)
    dp_promotions = next((r.get("promotions", "") for r in table if "dportenis" in r["store"].lower()), "")

    # Determine advantage
    if dp_rank == best_rank or (dp_price and dp_price == min(s["price_mxn"] for s in valid)):
        advantage = "mejor_precio"
    elif any("msi" in str(dp_promotions).lower() or "meses" in str(dp_promotions).lower()):
        advantage = "msi_disponible"
    elif any("envío gratis" in str(dp_promotions).lower() or "gratis" in str(dp_promotions).lower()):
        advantage = "mejor_envio"
    else:
        advantage = "mejores_promociones"

    return jsonify({
        "product_name": product_name,
        "comparison_table": table,
        "dportenis_rank": dp_rank,
        "dportenis_advantage": advantage,
        "generated_at": datetime.utcnow().isoformat() + "Z",
    })


@app.route("/v1/comparador/dportenis-advantages", methods=["GET"])
def get_dportenis_advantages():
    category = request.args.get("category")
    advantages = dict(DPORTENIS_ADVANTAGES)
    # Category-specific notes (extensible)
    if category == "running":
        advantages["category_note"] = "Mayor catálogo de running en México: Nike, adidas, Asics, Hoka, On Running, New Balance, Brooks."
    elif category == "futbol":
        advantages["category_note"] = "Especialistas en fútbol: tacos, tenis y ropa de las principales ligas."
    return jsonify(advantages)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "comparador_precios_api",
        "port": 8005,
        "tavily_configured": bool(TAVILY_API_KEY),
        "mock_mode": MOCK_MODE,
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8005))
    mode_label = "MOCK (sin API key)" if (MOCK_MODE or not TAVILY_API_KEY) else f"LIVE (Tavily key: {TAVILY_API_KEY[:12]}...)"
    print(f"🟢 Comparador de Precios API corriendo en http://localhost:{port}")
    print(f"   Modo: {mode_label}")
    print(f"   Agrega TAVILY_API_KEY al entorno para búsquedas reales.")
    app.run(port=port, debug=False)
