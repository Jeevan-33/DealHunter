import httpx

from app.providers.relevance import is_relevant, match_score
from app.providers.search_provider import SerperProductProvider
from app.schemas.requirements import Requirements


def test_relevance_drops_accessories_used_and_cheap_hits():
    assert is_relevant("HP Victus 15 RTX 4050 16GB", 72990, "laptop")
    assert not is_relevant("Laptop bag for HP Victus", 20000, "laptop")
    assert not is_relevant("Dell Latitude refurbished", 20000, "laptop")
    assert not is_relevant("HP 15 laptop", 900, "laptop")
    assert is_relevant("Sony earbuds with charging case", 5000, "headphones")


def test_model_numbers_must_match():
    assert match_score("iphone 15 128 gb", "Apple iPhone 15 (128GB) Black") == (1.0, True)
    assert match_score("iphone 15", "Apple iPhone 14 128GB")[1] is False


def test_serper_maps_offers():
    def handler(request):
        assert request.method == "POST" and request.headers["x-api-key"] == "k"
        return httpx.Response(200, json={"shopping": [
            {"title": "Asus TUF 16GB RAM RTX 4050", "source": "Store", "price": "₹74,990.00", "link": "https://s.test/1"},
            {"title": "Laptop sleeve", "source": "Store", "price": "₹499"},
        ]})

    provider = SerperProductProvider("k", "in", 5, httpx.Client(transport=httpx.MockTransport(handler)))
    listings = provider.search(Requirements(category="laptop", budget_max=75000))
    assert [(x.brand, x.price, x.currency) for x in listings] == [("Asus", 74990, "INR")]


def test_compare_without_key_says_what_to_do(client, auth):
    response = client.post("/api/compare/prices", json={"query": "rc car"}, headers=auth)
    assert response.status_code == 503 and "SERPER_API_KEY" in response.json()["detail"]
