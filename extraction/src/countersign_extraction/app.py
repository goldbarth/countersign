from functools import cache
from threading import Lock
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from countersign_extraction.fact_check import check_all
from countersign_extraction.models import ExtractionError, ModelUnavailableError, Suggestion
from countersign_extraction.ollama import OllamaExtractor, create_client

# Chosen in docs/modellauswahl.md.
MODEL = "qwen3.8:27b"


class Health(BaseModel):
    status: Literal["ok"] = "ok"


class ExtractionRequest(BaseModel):
    # At least one visible character. The text is not trimmed, because the positions of the
    # evidence refer to the dictation exactly as it was sent.
    text: str = Field(pattern=r"\S")


class ExtractionResponse(BaseModel):
    model: str
    suggestions: list[Suggestion]


@cache
def get_extractor() -> OllamaExtractor:
    return OllamaExtractor(MODEL, create_client())


# The API only sends one dictation at a time. But if it restarts, its old request keeps running
# here, and a second extraction would compete with it for the model.
_extraction_running = Lock()

ExtractorDependency = Annotated[OllamaExtractor, Depends(get_extractor)]

app = FastAPI(title="Countersign extraction")


@app.exception_handler(ExtractionError)
def report_extraction_error(_request: Request, error: ExtractionError) -> JSONResponse:
    """503 means that the same request can work later, 502 that it probably will not."""
    unavailable = isinstance(error, ModelUnavailableError)
    return JSONResponse(
        {"detail": str(error)},
        status.HTTP_503_SERVICE_UNAVAILABLE if unavailable else status.HTTP_502_BAD_GATEWAY,
    )


@app.get("/health")
def health() -> Health:
    return Health()


@app.post("/extractions")
def extract(request: ExtractionRequest, extractor: ExtractorDependency) -> ExtractionResponse:
    # Turned away instead of waiting here: the API tries again, and its timeout stays valid.
    if not _extraction_running.acquire(blocking=False):
        raise ModelUnavailableError("Another extraction is still running.")
    try:
        drafts = extractor.extract(request.text)
    finally:
        _extraction_running.release()
    return ExtractionResponse(model=extractor.name, suggestions=check_all(request.text, drafts))


@app.post("/model/load", status_code=status.HTTP_204_NO_CONTENT)
def load_model(extractor: ExtractorDependency) -> None:
    extractor.load()
