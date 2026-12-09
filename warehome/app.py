from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from warehome import __version__
from warehome.api import items, misc, rooms, units
from warehome.config import AppSettings
from warehome.container import ServiceContainer
from warehome.domain.layout import LayoutError
from warehome.repositories.base import NotFoundError
from warehome.services.attachments import AttachmentTooLargeError

STATIC_DIR = Path(__file__).resolve().parent / "static"


def _register_error_handlers(app: FastAPI) -> None:
    # Domain errors stay free of HTTP concerns; the mapping to status codes lives only here.
    error_status_map = {NotFoundError: 404, LookupError: 404, LayoutError: 409, AttachmentTooLargeError: 413, ValueError: 400}
    for error_type, error_status in error_status_map.items():

        def handle_error(request: Request, error: Exception, error_status: int = error_status) -> JSONResponse:
            return JSONResponse({"detail": str(error)}, status_code=error_status)

        app.add_exception_handler(error_type, handle_error)


def create_app(settings: AppSettings | None = None, container: ServiceContainer | None = None) -> FastAPI:
    settings = settings or AppSettings.from_env()
    app = FastAPI(title="Warehome", version=__version__)
    app.state.container = container or ServiceContainer(settings)

    for api_router in (units.router, items.router, rooms.router, misc.router):
        app.include_router(api_router)
    _register_error_handlers(app)

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    return app
