from pathlib import Path
import logging

from cadsketch.app.agent import plan_drawing
from cadsketch.app.schemas import GenerateRequest
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from cadsketch.app.schemas import Drawing
from fastapi import HTTPException

from pydantic import ValidationError

from cadsketch.app.schemas import (
    ToolRequest,
    ToolResponse,
    ToolTrace
)

from cadsketch.app.tools import execute_tool

STATIC_DIR = (
    Path(__file__).resolve().parent.parent / "static"
)

app = FastAPI(
    title="CADSketch",
    version="0.1.0"
)

logger = logging.getLogger(__name__)


@app.post("/api/generate", response_model=ToolResponse)
def generate_drawing(request: GenerateRequest):

    try:
        tool_request = plan_drawing(request.prompt)

        return run_tools(tool_request)

    except RuntimeError as error:
        logger.exception("Generation configuration failed")

        raise HTTPException(
            status_code=503,
            detail="AI generation is unavailable."
        ) from error

    except Exception as error:
        logger.exception("Drawing generation failed")

        raise HTTPException(
            status_code=502,
            detail=(
                "AI drawing generation failed. "
                "Try a simpler prompt or render JSON manually."
            )
        ) from error

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "healthy"}


@app.post("/api/validate", response_model=Drawing)
def validate_drawing(drawing: Drawing):
    return drawing


@app.get("/api/sample", response_model=Drawing)
def sample_drawing():
    return Drawing(
        title="Sample Floor Plan",
        entities=[
            {
                "type": "rectangle",
                "x": 0,
                "y": 0,
                "width": 4000,
                "height": 3500,
                "label": "Bedroom"
            },
            {
                "type": "rectangle",
                "x": 4000,
                "y": 0,
                "width": 3000,
                "height": 3500,
                "label": "Kitchen"
            },
            {
                "type": "rectangle",
                "x": 0,
                "y": 3500,
                "width": 7000,
                "height": 3000,
                "label": "Living Room"
            },
            {
                "type": "circle",
                "cx": 3500,
                "cy": 5000,
                "radius": 500
            }
        ]
    )

@app.post("/api/tools/execute", response_model=ToolResponse)
def run_tools(request: ToolRequest):

    entities = []
    trace = []

    for call in request.calls:

        try:
            output = execute_tool(
                call.name,
                call.arguments
            )

            entities.append(output)

            trace.append(
                ToolTrace(
                    name=call.name,
                    arguments=call.arguments,
                    output=output
                )
            )

        except (TypeError, ValueError, ValidationError) as error:
            raise HTTPException(
                status_code=422,
                detail=f"Tool {call.name} failed: {error}"
            ) from error

    drawing = Drawing(
        title=request.title,
        entities=entities
    )

    return ToolResponse(
        drawing=drawing,
        trace=trace
    )