from concurrent.futures import ThreadPoolExecutor

from fastapi import Request

from ..config import Settings
from ..workflows.shopping_graph import ShoppingWorkflow


def settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def workflow_dep(request: Request) -> ShoppingWorkflow:
    return request.app.state.workflow


def executor_dep(request: Request) -> ThreadPoolExecutor | None:
    return request.app.state.executor
