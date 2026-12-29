from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat
)


PositiveDimension = Annotated[
    FiniteFloat,
    Field(gt=0)
]


class GeometryBase(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Rectangle(GeometryBase):
    type: Literal["rectangle"] = "rectangle"

    x: FiniteFloat
    y: FiniteFloat

    width: PositiveDimension
    height: PositiveDimension

    label: str = ""


class Line(GeometryBase):
    type: Literal["line"] = "line"

    x1: FiniteFloat
    y1: FiniteFloat

    x2: FiniteFloat
    y2: FiniteFloat


class Circle(GeometryBase):
    type: Literal["circle"] = "circle"

    cx: FiniteFloat
    cy: FiniteFloat

    radius: PositiveDimension


class Text(GeometryBase):
    type: Literal["text"] = "text"

    x: FiniteFloat
    y: FiniteFloat

    content: str = Field(min_length=1, max_length=200)


GeometryEntity = Annotated[
    Rectangle | Line | Circle | Text,
    Field(discriminator="type")
]


class Drawing(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = "Untitled Drawing"

    unit: Literal["mm"] = "mm"

    entities: list[GeometryEntity] = Field(
        min_length=1,
        max_length=500
    )

class ToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    arguments: dict


class ToolRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = "Generated Drawing"

    calls: list[ToolCall] = Field(
        min_length=1,
        max_length=500
    )


class ToolTrace(BaseModel):
    name: str
    arguments: dict
    output: GeometryEntity


class ToolResponse(BaseModel):
    drawing: Drawing
    trace: list[ToolTrace]

class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(
        min_length=3,
        max_length=3000
    )