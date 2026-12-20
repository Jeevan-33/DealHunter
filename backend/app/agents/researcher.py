"""Agent 2: query every active provider with bounded retries."""
import json
import time
from collections.abc import Callable

from ..providers.base import ProductProvider, ProviderError, RawListing
from ..schemas.requirements import Requirements
from ..services.cache import Cache

Report = Callable[..., None]


def research(
    providers: list[ProductProvider],
    requirements: Requirements,
    *,
    cache: Cache | None,
    max_retries: int,
    report: Report,
    backoff_seconds: float = 0.5,
) -> tuple[list[RawListing], list[str]]:
    listings: list[RawListing] = []
    errors: list[str] = []
    if not providers:
        return [], ["No product provider is configured. Enable DEMO_MODE or add a provider API key."]

    for provider in providers:
        key = f"search:{provider.name}:{requirements.model_dump_json()}"
        # Demo data is local and its timestamps are relative to now, so never cache it.
        cacheable = cache is not None and provider.data_mode == "live"
        if cacheable and (hit := cache.get(key)):
            found = [RawListing.model_validate(item) for item in json.loads(hit)]
            report("progress", f"{provider.name}: {len(found)} listings from cache")
            listings.extend(found)
            continue
        for attempt in range(1, max_retries + 2):
            try:
                found = provider.search(requirements)
            except ProviderError as exc:
                if exc.transient and attempt <= max_retries:
                    report("retry", f"{provider.name}: {exc} (retrying)", attempt=attempt)
                    time.sleep(backoff_seconds * attempt)
                    continue
                errors.append(f"{provider.name}: {exc}")
                report("warning", f"{provider.name} failed: {exc}", attempt=attempt)
                break
            report("progress", f"{provider.name}: {len(found)} listings ({provider.data_mode} data)", attempt=attempt)
            if cacheable and found:
                cache.set(key, json.dumps([item.model_dump(mode="json") for item in found]))
            listings.extend(found)
            break
    return listings, errors
