from cadsketch.app.schemas import (
    Rectangle,
    Line,
    Circle,
    Text,
    GeometryEntity
)


def create_rectangle(
    x: float,
    y: float,
    width: float,
    height: float,
    label: str = ""
) -> Rectangle:
    """Create a rectangular room or object in millimetres."""

    return Rectangle(
        x=x,
        y=y,
        width=width,
        height=height,
        label=label
    )


def create_line(
    x1: float,
    y1: float,
    x2: float,
    y2: float
) -> Line:
    """Create a straight line between two coordinates."""

    return Line(
        x1=x1,
        y1=y1,
        x2=x2,
        y2=y2
    )


def create_circle(
    cx: float,
    cy: float,
    radius: float
) -> Circle:
    """Create a circle using a centre and radius."""

    return Circle(
        cx=cx,
        cy=cy,
        radius=radius
    )


def create_text(
    x: float,
    y: float,
    content: str
) -> Text:
    """Create a text annotation at a given position."""

    return Text(
        x=x,
        y=y,
        content=content
    )


TOOL_REGISTRY = {
    "create_rectangle": create_rectangle,
    "create_line": create_line,
    "create_circle": create_circle,
    "create_text": create_text
}


def execute_tool(
    name: str,
    arguments: dict
) -> GeometryEntity:

    if name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown tool: {name}")

    tool = TOOL_REGISTRY[name]

    return tool(**arguments)