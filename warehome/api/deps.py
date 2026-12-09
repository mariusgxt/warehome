from fastapi import Request

from warehome.container import ServiceContainer


def get_container(request: Request) -> ServiceContainer:
    return request.app.state.container
