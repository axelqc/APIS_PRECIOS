"""
Review Analyst API — dportenis.mx
Mock server que implementa los 6 endpoints de review_analyst_tools.yaml.
Puerto: 8002

Ejecutar:
    pip install flask
    python review_analyst_api.py
"""

from flask import Flask, request, jsonify
from datetime import date, timedelta
import random

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Datos mock
# ---------------------------------------------------------------------------

REVIEWS_DB = {
    "ASICS-GT2160-28": {
        "product_sku": "ASICS-GT2160-28",
        "total_reviews": 312,
        "average_rating": 4.6,
        "reviews": [
            {"review_id": "R001", "rating": 5, "text": "Excelente soporte, ideal para media maratón. Amortiguación perfecta.", "activity_tag": "running", "runner_level": "intermediate", "source": "dportenis", "date": "2025-03-12"},
            {"review_id": "R002", "rating": 5, "text": "Muy cómodos desde el primer uso, sin necesidad de rodarlos.", "activity_tag": "running", "runner_level": "recreational", "source": "dportenis", "date": "2025-02-28"},
            {"review_id": "R003", "rating": 4, "text": "Buenos tenis pero tallan un poco pequeño, pedí medio número más grande.", "activity_tag": "running", "runner_level": "beginner", "source": "google", "date": "2025-01-15"},
            {"review_id": "R004", "rating": 5, "text": "Perfectos para entrenamiento de 10K. Muy ligeros.", "activity_tag": "running", "runner_level": "intermediate", "source": "dportenis", "date": "2024-12-20"},
            {"review_id": "R005", "rating": 3, "text": "La suela se desgastó más rápido de lo esperado después de 400km.", "activity_tag": "running", "runner_level": "advanced", "source": "mercadolibre", "date": "2024-11-05"},
        ],
    },
    "NIKE-AM270-275": {
        "product_sku": "NIKE-AM270-275",
        "total_reviews": 198,
        "average_rating": 4.4,
        "reviews": [
            {"review_id": "R010", "rating": 5, "text": "Muy cómodos para uso casual y caminar todo el día.", "activity_tag": "casual", "runner_level": "beginner", "source": "dportenis", "date": "2025-04-01"},
            {"review_id": "R011", "rating": 4, "text": "Buen diseño, aunque no son los más ligeros.", "activity_tag": "casual", "runner_level": "recreational", "source": "google", "date": "2025-03-20"},
            {"review_id": "R012", "rating": 5, "text": "Excelente amortiguación de aire, vale la pena el precio.", "activity_tag": "casual", "runner_level": "recreational", "source": "dportenis", "date": "2025-02-10"},
        ],
    },
}

MODELS_DB = {
    "ASICS-GT2160-28": {"sku": "ASICS-GT2160-28", "name": "Asics GT-2160", "price_mxn": 2104, "weight_g": 290, "drop_mm": 10, "cushioning_score": 8.0, "stability_score": 9.0, "durability_score": 8.5, "activity_fit_score": 9.0, "recommended_for": "Corredores con pronación, medio maratón, entrenamiento diario"},
    "NIKE-AM270-275": {"sku": "NIKE-AM270-275", "name": "Nike Air Max 270", "price_mxn": 3199, "weight_g": 310, "drop_mm": 8, "cushioning_score": 9.0, "stability_score": 6.5, "durability_score": 7.5, "activity_fit_score": 5.0, "recommended_for": "Uso casual, lifestyle, caminata"},
    "HOKA-CLIFTON9-275": {"sku": "HOKA-CLIFTON9-275", "name": "Hoka Clifton 9", "price_mxn": 2799, "weight_g": 252, "drop_mm": 5, "cushioning_score": 9.5, "stability_score": 7.5, "durability_score": 8.0, "activity_fit_score": 9.5, "recommended_for": "Corredores de todo nivel, ultra, recuperación"},
    "ADIDAS-UB22-275": {"sku": "ADIDAS-UB22-275", "name": "adidas Ultraboost 22", "price_mxn": 3499, "weight_g": 320, "drop_mm": 10, "cushioning_score": 9.5, "stability_score": 7.0, "durability_score": 7.0, "activity_fit_score": 8.5, "recommended_for": "Running recreativo, distancias medias"},
}

SIZE_GUIDE_DB = {
    "ASICS": {"sizing_behavior": "runs_small", "recommendation_offset": +0.5, "confidence": "high", "based_on_reviews": 180},
    "NIKE":  {"sizing_behavior": "runs_true",  "recommendation_offset": 0.0,  "confidence": "high", "based_on_reviews": 95},
    "HOKA":  {"sizing_behavior": "runs_true",  "recommendation_offset": 0.0,  "confidence": "medium", "based_on_reviews": 62},
    "ADIDAS":{"sizing_behavior": "runs_true",  "recommendation_offset": 0.0,  "confidence": "high", "based_on_reviews": 88},
}

ACTIVITY_FIT = {
    "ASICS-GT2160-28": {
        "half_marathon": {"fit_score": 9.0, "strengths": ["Soporte medial", "Amortiguación gel Nimbus"], "limitations": ["Algo pesado para pace rápido"], "verdict": "Excelente elección para media maratón, especialmente con pronación."},
        "10k":           {"fit_score": 9.0, "strengths": ["Ligero para su categoría", "Suela durable"], "limitations": [], "verdict": "Muy buena opción para 10K recreativo a intermedio."},
        "training":      {"fit_score": 8.5, "strengths": ["Estabilidad", "Durabilidad"], "limitations": ["No el más ligero para crossfit"], "verdict": "Funciona bien para entrenamiento diario mixto."},
        "casual":        {"fit_score": 6.0, "strengths": ["Cómodo"], "limitations": ["Diseño demasiado técnico para uso casual"], "verdict": "Funcional pero diseño demasiado técnico para el día a día."},
    },
    "NIKE-AM270-275": {
        "casual":    {"fit_score": 9.5, "strengths": ["Amortiguación de aire", "Diseño premium"], "limitations": [], "verdict": "Top de su clase para uso casual y lifestyle."},
        "training":  {"fit_score": 5.0, "strengths": ["Cómodo"], "limitations": ["Suela no optimizada para gym", "Poco soporte lateral"], "verdict": "No recomendado para entrenamiento intenso."},
        "10k":       {"fit_score": 4.0, "strengths": [], "limitations": ["Pesado", "Sin soporte de pronación"], "verdict": "No diseñado para running de rendimiento."},
    },
}

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.route("/v1/products/<product_sku>/reviews", methods=["GET"])
def fetch_product_reviews(product_sku):
    min_rating = request.args.get("min_rating", type=int)
    sources_param = request.args.getlist("sources")

    product_reviews = REVIEWS_DB.get(product_sku, {
        "product_sku": product_sku,
        "total_reviews": 45,
        "average_rating": 4.2,
        "reviews": [{"review_id": "R_GEN_01", "rating": 4, "text": "Buen producto, como se esperaba.", "activity_tag": "running", "runner_level": "recreational", "source": "dportenis", "date": str(date.today())}],
    })

    reviews = product_reviews["reviews"]
    if min_rating:
        reviews = [r for r in reviews if r["rating"] >= min_rating]
    if sources_param:
        reviews = [r for r in reviews if r["source"] in sources_param]

    return jsonify({**product_reviews, "reviews": reviews})


@app.route("/v1/products/compare", methods=["GET"])
def compare_models():
    skus = request.args.getlist("skus")
    activity = request.args.get("activity", "running")
    runner_level = request.args.get("runner_level", "recreational")

    models = []
    for sku in skus[:3]:
        m = MODELS_DB.get(sku)
        if m:
            # Adjust activity_fit_score based on activity
            af = ACTIVITY_FIT.get(sku, {}).get(activity)
            if af:
                m = {**m, "activity_fit_score": af["fit_score"]}
            models.append(m)

    models.sort(key=lambda x: x["activity_fit_score"], reverse=True)
    return jsonify({"activity": activity, "runner_level": runner_level, "models": models})


@app.route("/v1/reviews/filter-by-profile", methods=["POST"])
def filter_by_runner_profile():
    body = request.get_json() or {}
    sku = body.get("product_sku", "")
    runner_level = body.get("runner_level", "recreational")
    target_distance = body.get("target_distance", "10k")

    all_reviews = REVIEWS_DB.get(sku, {"reviews": []})["reviews"]
    filtered = [r for r in all_reviews if r.get("runner_level") == runner_level]

    if not filtered:
        filtered = all_reviews[:2]

    avg = sum(r["rating"] for r in filtered) / len(filtered) if filtered else 4.0

    return jsonify({
        "filtered_reviews_count": len(filtered),
        "average_rating_filtered": round(avg, 1),
        "top_positive": ["Amortiguación excelente", "Cómodo desde el primer uso", "Buen soporte"],
        "top_negative": ["Puede tallar pequeño", "Algo pesado"],
        "representative_quote": filtered[0]["text"] if filtered else "Sin reviews para este perfil.",
    })


@app.route("/v1/products/<product_sku>/size-guide", methods=["GET"])
def get_size_guide(product_sku):
    usual_size = request.args.get("usual_size", "27.5")
    brand = product_sku.split("-")[0].upper()
    guide = SIZE_GUIDE_DB.get(brand, {"sizing_behavior": "runs_true", "recommendation_offset": 0.0, "confidence": "low", "based_on_reviews": 10})

    try:
        base_size = float(usual_size)
        rec_size = str(base_size + guide["recommendation_offset"])
        if rec_size.endswith(".0"):
            rec_size = rec_size[:-2]
    except ValueError:
        rec_size = usual_size

    return jsonify({
        "product_sku": product_sku,
        "brand": brand,
        "sizing_behavior": guide["sizing_behavior"],
        "recommendation": f"Talla {rec_size}" + (" (pide medio número más que tu talla habitual)" if guide["recommendation_offset"] > 0 else " (tu talla habitual es correcta)"),
        "confidence": guide["confidence"],
        "based_on_reviews": guide["based_on_reviews"],
    })


@app.route("/v1/reviews/quality-issues", methods=["POST"])
def detect_quality_issues():
    body = request.get_json() or {}
    sku = body.get("product_sku", "")
    min_mentions = int(body.get("min_mentions", 3))

    known_issues = {
        "ASICS-GT2160-28": [{"issue": "Desgaste de suela a partir de 400km", "mentions": 4, "severity": "low"}],
        "NIKE-AM270-275": [{"issue": "Colores disponibles limitados en tallas grandes", "mentions": 3, "severity": "low"}],
    }
    issues = [i for i in known_issues.get(sku, []) if i["mentions"] >= min_mentions]

    return jsonify({
        "has_significant_issues": any(i["severity"] in ["medium", "high"] for i in issues),
        "issues": issues,
    })


@app.route("/v1/products/<product_sku>/activity-fit", methods=["GET"])
def get_activity_fit_score(product_sku):
    activity = request.args.get("activity", "running")
    runner_level = request.args.get("runner_level", "recreational")

    fit_data = ACTIVITY_FIT.get(product_sku, {}).get(activity, {
        "fit_score": 6.0,
        "strengths": ["Construcción sólida"],
        "limitations": ["No optimizado específicamente para esta actividad"],
        "verdict": "Funcional pero no especializado para esta actividad.",
    })

    return jsonify({
        "product_sku": product_sku,
        "activity": activity,
        "runner_level": runner_level,
        **fit_data,
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "review_analyst_api", "port": 8002})


if __name__ == "__main__":
    print("🟢 Review Analyst API corriendo en http://localhost:8002")
    app.run(port=8002, debug=False)
