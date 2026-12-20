from sqlalchemy import select

from app.models import PriceHistory, User
from app.services.pricing import alert_reasons

from .conftest import register, run_search


def test_register_login_and_password_is_hashed(client, db):
    auth = register(client, "A@Example.com")
    assert client.get("/api/auth/me", headers=auth).json()["email"] == "a@example.com"
    assert db.scalar(select(User)).hashed_password.startswith("$2")
    ok = client.post("/api/auth/login", json={"email": "a@example.com", "password": "password123"})
    assert ok.status_code == 200 and ok.json()["access_token"]
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "nope"}).status_code == 401
    dup = client.post("/api/auth/register", json={"email": "a@example.com", "password": "password123"})
    assert dup.status_code == 409


def test_validation_auth_errors_and_not_found(client, auth):
    assert client.get("/api/watchlist").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401
    assert client.post("/api/auth/register", json={"email": "x", "password": "1"}).status_code == 422
    assert client.get("/api/products/9999", headers=auth).status_code == 404
    assert client.get("/api/products/compare?ids=1", headers=auth).status_code == 422
    assert client.post("/api/shopping/search", json={"query": "a"}, headers=auth).status_code == 422
    bad = {"query": "laptop", "requirements": {"budget_min": 10, "budget_max": 5}}
    assert client.post("/api/shopping/search", json=bad, headers=auth).status_code == 422


def test_auth_rate_limit(client):
    codes = [client.post("/api/auth/login", json={"email": "z@example.com", "password": "x"}).status_code
             for _ in range(52)]
    assert codes[0] == 401 and codes[-1] == 429


def test_search_runs_every_agent_and_recommends(client, auth):
    search = run_search(client, auth)
    assert search["status"] == "completed"
    results = search["results"]
    assert results["data_mode"] == "demo" and results["verification"]["passed"]
    for item in results["ranked"]:
        assert item["price"] <= 75000
        assert item["specs"]["ram_gb"] >= 16 and item["specs"]["dedicated_gpu"] is True
        assert item["explanation"] and item["score"]["components"]
    assert results["head_to_head"]["reasons"]

    status = client.get(f"/api/agents/status/{search['id']}", headers=auth).json()
    assert {a["status"] for a in status["agents"]} == {"completed"}
    stream = client.get(f"/api/agents/events/{search['id']}", headers=auth).text
    assert "event: agent" in stream and "event: done" in stream
    history = client.get("/api/shopping/history", headers=auth).json()
    assert history["total"] == 1 and history["items"][0]["top_title"] == results["ranked"][0]["title"]


def test_user_edited_requirements_override_parsing(client, auth):
    parsed = client.post("/api/shopping/parse", json={"query": "laptop under 75000"}, headers=auth).json()
    requirements = {**parsed["requirements"], "budget_max": 50000}
    search = run_search(client, auth, "laptop under 75000", requirements=requirements)
    assert all(c["price"] <= 50000 for c in search["results"]["ranked"])
    assert search["results"]["plan"]["parser"] == "user-edited"


def test_clarification_and_no_results(client, auth):
    unclear = run_search(client, auth, "something nice please")
    assert unclear["status"] == "needs_clarification"
    status = client.get(f"/api/agents/status/{unclear['id']}", headers=auth).json()
    assert next(a for a in status["agents"] if a["agent"] == "research")["status"] == "skipped"
    none = run_search(client, auth, "laptop under 5000")
    assert none["status"] == "no_results" and none["results"]["rejected"]


def test_data_is_isolated_between_users(client, auth):
    search = run_search(client, auth)
    product = search["results"]["ranked"][0]["product_id"]
    watch = client.post("/api/watchlist", json={"product_id": product, "target_price": 100}, headers=auth).json()
    other = register(client, "other@example.com")
    assert client.get(f"/api/shopping/search/{search['id']}", headers=other).status_code == 404
    assert client.get(f"/api/agents/events/{search['id']}", headers=other).status_code == 404
    assert client.delete(f"/api/watchlist/{watch['id']}", headers=other).status_code == 404
    assert client.get("/api/watchlist", headers=other).json()["items"] == []
    assert client.get(f"/api/products/{product}", headers=other).json()["recommendation"] is None


def test_preferences_persist_affect_scores_and_can_be_deleted(client, auth):
    before = run_search(client, auth)["results"]["ranked"]
    assert before[0]["score"]["components"]["preference"]["weight"] == 0
    saved = client.put("/api/preferences", json={"preferred_brands": ["Vertex"]}, headers=auth)
    assert saved.status_code == 200
    assert client.get("/api/preferences", headers=auth).json()["preferred_brands"] == ["Vertex"]
    after = {c["brand"]: c for c in run_search(client, auth)["results"]["ranked"]}
    assert after["Vertex"]["score"]["components"]["preference"]["score"] == 100

    client.put("/api/preferences", json={"personalization_enabled": False}, headers=auth)
    off = run_search(client, auth)["results"]["ranked"]
    assert off[0]["score"]["components"]["preference"]["weight"] == 0

    product = before[0]["product_id"]
    liked = client.post("/api/preferences/feedback", json={"product_id": product, "sentiment": "like"}, headers=auth)
    assert liked.json()["liked_products"] == [product]
    assert client.delete("/api/preferences", headers=auth).status_code == 204
    assert client.get("/api/preferences", headers=auth).json()["preferred_brands"] == []


def test_alert_conditions():
    assert alert_reasons(90, 95, None, None) and not alert_reasons(96, 95, None, None)
    assert alert_reasons(90, None, 10, 100) and not alert_reasons(91, None, 10, 100)
    assert alert_reasons(91, None, None, 100) == []


def test_watchlist_price_history_and_alerts(client, auth, db):
    product = run_search(client, auth)["results"]["ranked"][0]["product_id"]
    history = client.get(f"/api/products/{product}/price-history", headers=auth).json()
    assert history["simulated"] and len(history["points"]) > 5
    assert all("simulated" in p["source"] for p in history["points"])

    created = client.post("/api/watchlist", json={"product_id": product, "percent_drop": 5}, headers=auth)
    assert created.status_code == 201
    watch = created.json()
    assert client.post("/api/watchlist", json={"product_id": product}, headers=auth).status_code == 409
    assert client.get("/api/notifications", headers=auth).json()["total"] == 0

    drop = client.post(f"/api/products/{product}/simulate-price-drop", json={"percent": 10}, headers=auth).json()
    notes = client.get("/api/notifications", headers=auth).json()
    assert notes["total"] == 1 and notes["items"][0]["message"].startswith("[DEMO]")
    # Checking again at the same price must not notify twice.
    client.post("/api/watchlist/check", headers=auth)
    assert client.get("/api/notifications", headers=auth).json()["total"] == 1
    read = client.patch(f"/api/notifications/{notes['items'][0]['id']}/read", headers=auth)
    assert read.json()["is_read"]

    # The simulated price must survive a later demo search.
    run_search(client, auth)
    current = client.get("/api/watchlist", headers=auth).json()["items"][0]
    assert current["current_price"] == drop["new_price"]
    assert db.scalar(select(PriceHistory).order_by(PriceHistory.id.desc())).observed_price > 0

    updated = client.put(f"/api/watchlist/{watch['id']}/alert", headers=auth,
                         json={"target_price": drop["new_price"] + 1, "alert_enabled": True})
    assert updated.json()["target_met"]
    assert client.get("/api/notifications", headers=auth).json()["total"] == 2
    assert client.delete(f"/api/watchlist/{watch['id']}", headers=auth).status_code == 204


def test_compare_detail_catalog_and_health(client, auth):
    ranked = run_search(client, auth)["results"]["ranked"]
    ids = ",".join(str(c["product_id"]) for c in ranked[:4])
    compare = client.get(f"/api/products/compare?ids={ids}", headers=auth).json()
    assert compare["comparable"] and compare["rows"][0]["label"] == "Price"
    assert compare["rows"][-1]["label"] == "Deal score"
    detail = client.get(f"/api/products/{ranked[0]['product_id']}", headers=auth).json()
    assert detail["recommendation"]["explanation"] and detail["trust"]["disclaimer"] and detail["review"]
    page = client.get("/api/products?category=laptop&limit=3", headers=auth).json()
    assert len(page["items"]) == 3 and page["total"] == 11
    health = client.get("/api/health").json()
    assert health["status"] == "ok" and health["demo_mode"] is True
