"""Live adapters against a mocked HTTP transport, plus workflow failure paths."""
import httpx
import pytest

from app.agents.researcher import research
from app.config import get_settings
from app.database import SessionLocal
from app.models import AgentEvent, ShoppingSearch, User
from app.providers import (
    DemoProductProvider,
    OfficialMarketplaceAPIProvider,
    ProviderError,
    SearchAPIProductProvider,
    active_providers,
)
from app.providers.base import ProductProvider
from app.schemas.requirements import Requirements
from app.workflows.shopping_graph import ShoppingWorkflow

REQ = Requirements(category="laptop", budget_max=75000)


def mock_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def serp(handler):
    return SearchAPIProductProvider("secret-key", "https://serpapi.test/search.json", "in", 5, mock_client(handler))


def test_serpapi_adapter_maps_fields_without_inventing():
    def handler(request):
        assert request.url.params["engine"] == "google_shopping"
        return httpx.Response(200, json={"shopping_results": [
            {"title": "Lenovo LOQ 16GB RAM 512GB SSD RTX 4060", "source": "Shop", "extracted_price": 72990,
             "product_link": "https://example.com/p"},
            {"title": "no seller"},
        ]})

    listings = serp(handler).search(REQ)
    assert len(listings) == 1
    item = listings[0]
    assert item.brand == "Lenovo" and item.data_mode == "live" and item.price == 72990
    assert item.rating is None and item.review_count is None and item.warranty_months is None


@pytest.mark.parametrize("status,transient", [(500, True), (429, False), (401, False)])
def test_provider_http_errors(status, transient):
    with pytest.raises(ProviderError) as error:
        serp(lambda r: httpx.Response(status)).search(REQ)
    assert error.value.transient is transient
    assert "secret-key" not in str(error.value)


def test_marketplace_feed_adapter():
    def handler(request):
        assert request.headers["authorization"] == "Bearer k"
        return httpx.Response(200, json={"products": [
            {"title": "Feed Laptop", "category": "laptop", "seller": "Partner", "price": 50000},
            {"title": "Broken"},
        ]})

    provider = OfficialMarketplaceAPIProvider("https://feed.test", "k", "partner", 5, mock_client(handler))
    listings = provider.search(REQ)
    assert [(x.title, x.provider, x.data_mode) for x in listings] == [("Feed Laptop", "partner", "live")]


def test_demo_mode_uses_only_demo_data():
    assert [p.name for p in active_providers(get_settings())] == ["demo"]


class Flaky(ProductProvider):
    name, data_mode = "flaky", "demo"

    def __init__(self, failures):
        self.failures, self.calls = failures, 0

    def is_configured(self):
        return True

    def search(self, requirements):
        self.calls += 1
        if self.calls <= self.failures:
            raise ProviderError("temporary", transient=True)
        return DemoProductProvider(get_settings().demo_data_path).search(requirements)


def test_transient_errors_are_retried_with_a_limit():
    events = []
    report = lambda status, message, attempt=1: events.append(status)  # noqa: E731
    ok = Flaky(1)
    listings, errors = research([ok], REQ, cache=None, max_retries=2, report=report, backoff_seconds=0)
    assert listings and not errors and "retry" in events and ok.calls == 2
    dead = Flaky(99)
    listings, errors = research([dead], REQ, cache=None, max_retries=2, report=report, backoff_seconds=0)
    assert not listings and errors and dead.calls == 3


def _start_search(workflow):
    with SessionLocal() as db:
        user = User(email="w@example.com", hashed_password="x")
        db.add(user)
        db.flush()
        search = ShoppingSearch(user_id=user.id, query="laptop under 75000")
        db.add(search)
        db.commit()
        return search.id, user.id


def test_workflow_reports_provider_failure():
    settings = get_settings().model_copy(update={"provider_max_retries": 0})
    workflow = ShoppingWorkflow(SessionLocal, settings, providers=[Flaky(99)])
    search_id, user_id = _start_search(workflow)
    assert workflow.run(search_id, user_id, "laptop under 75000") == "failed"
    with SessionLocal() as db:
        assert "temporary" in db.get(ShoppingSearch, search_id).error


def test_workflow_handles_unexpected_crash():
    class Broken(Flaky):
        def search(self, requirements):
            raise KeyError("boom")

    workflow = ShoppingWorkflow(SessionLocal, get_settings(), providers=[Broken(0)])
    search_id, user_id = _start_search(workflow)
    assert workflow.run(search_id, user_id, "laptop under 75000") == "failed"
    with SessionLocal() as db:
        search = db.get(ShoppingSearch, search_id)
        assert search.status == "failed" and "boom" not in search.error
        assert any(e.status == "failed" for e in db.query(AgentEvent).all())
