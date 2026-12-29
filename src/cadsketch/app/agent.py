import os

from dotenv import load_dotenv
from google import genai

from cadsketch.app.schemas import ToolCall, ToolRequest


load_dotenv()


SYSTEM_PROMPT = """
You are a 2D geometric drawing planner.

Convert the user's instructions into geometry tool calls.

Rules:
- Use millimetres for all measurements.
- Convert metres and centimetres to millimetres.
- Use a top-left origin, with positive Y pointing down.
- Use only the provided geometry tools.
- Generate all required entities in the same response.
- Respect dimensions explicitly given by the user.
- Avoid overlapping rooms unless explicitly requested.
- Use reasonable dimensions when none are supplied.
- Do not create overlapping text labels.
- Produce a conceptual drawing, not a construction-ready plan.
- Do not return SVG code or an image.
- Rectangle labels are automatically displayed at the
  centre of their rectangles.
- Never use create_text to duplicate a label already
  assigned to a rectangle.
- Use create_text only for additional standalone
  annotations.
- Adjacent rooms should share an edge unless the user
  explicitly requests a gap.
- Follow explicitly requested room dimensions exactly.
- Furniture must not intersect other furniture.
- When arranging chairs around a table, calculate the
  table boundaries using its position and dimensions.
- Place chair centres outside these boundaries, accounting
  for chair radius and clearance.
- Verify that circular chairs do not overlap each other.
- Prefer symmetrical arrangements when appropriate.
"""


def build_declaration(
    name: str,
    description: str,
    numeric_fields: list[str],
    text_fields: list[str] | None = None,
    optional_fields: list[str] | None = None
) -> dict:

    text_fields = text_fields or []
    optional_fields = optional_fields or []

    properties = {
        field: {"type": "number"}
        for field in numeric_fields
    }

    properties.update({
        field: {"type": "string"}
        for field in text_fields
    })

    required = [
        field
        for field in properties
        if field not in optional_fields
    ]

    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": required
        }
    }


TOOL_DECLARATIONS = [
    build_declaration(
        "create_rectangle",
        "Create a rectangular room or object.",
        ["x", "y", "width", "height"],
        ["label"],
        ["label"]
    ),

    build_declaration(
        "create_line",
        "Create a wall or straight line between two points.",
        ["x1", "y1", "x2", "y2"]
    ),

    build_declaration(
        "create_circle",
        "Create a circle using a centre and radius.",
        ["cx", "cy", "radius"]
    ),

    build_declaration(
        "create_text",
        "Create a text annotation.",
        ["x", "y"],
        ["content"]
    )
]

SCENE_GROUPS = {
    "rectangles": "create_rectangle",
    "lines": "create_line",
    "circles": "create_circle",
    "texts": "create_text"
}

SCENE_TOOL = {
    "type": "function",
    "name": "create_scene",
    "description": (
        "Generate the complete drawing containing "
        "all requested geometry entities."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            group: {
                "type": "array",
                "items": next(
                    declaration["parameters"]
                    for declaration in TOOL_DECLARATIONS
                    if declaration["name"] == tool_name
                )
            }
            for group, tool_name in SCENE_GROUPS.items()
        },
        "required": list(SCENE_GROUPS.keys())
    }
}

def plan_drawing(prompt: str) -> ToolRequest:

    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    )

    if not api_key:
        raise RuntimeError("Gemini API key is missing.")

    with genai.Client(api_key=api_key) as client:

        interaction = client.interactions.create(
            model=model,

            input=(
                f"{SYSTEM_PROMPT}\n\n"
                f"User request:\n{prompt}"
            ),

            tools=[SCENE_TOOL],

            generation_config={
                "tool_choice": "any"
            },

            store=False
        )

    calls = []

    for step in interaction.steps:

        if step.type != "function_call":
            continue

        if step.name != "create_scene":
            raise ValueError("Unexpected scene tool.")

        scene = dict(step.arguments or {})

        for group, tool_name in SCENE_GROUPS.items():

            if group not in scene:
                raise ValueError(
                    f"Missing geometry group: {group}"
                )

            for arguments in scene[group]:

                calls.append(
                    ToolCall(
                        name=tool_name,
                        arguments=arguments
                    )
                )

    if not calls:
        raise ValueError(
            "The model did not generate geometry tool calls."
        )

    return ToolRequest(
        title="AI Generated Drawing",
        calls=calls
    )