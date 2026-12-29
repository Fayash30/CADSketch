import pytest

from pydantic import ValidationError

from src.cadsketch.app.schemas import Drawing, Rectangle


def test_valid_rectangle():
    rectangle = Rectangle(
        x=0,
        y=0,
        width=5000,
        height=4000
    )

    assert rectangle.width == 5000
    assert rectangle.type == "rectangle"


def test_negative_width():
    with pytest.raises(ValidationError):
        Rectangle(
            x=0,
            y=0,
            width=-5000,
            height=4000
        )


def test_mixed_geometry():
    drawing = Drawing(
        title="Test Drawing",
        entities=[
            {
                "type": "rectangle",
                "x": 0,
                "y": 0,
                "width": 5000,
                "height": 4000
            },
            {
                "type": "circle",
                "cx": 200,
                "cy": 300,
                "radius": 50
            }
        ]
    )

    assert len(drawing.entities) == 2

    assert drawing.entities[0].type == "rectangle"
    assert drawing.entities[1].type == "circle"


def test_unknown_entity_type():
    with pytest.raises(ValidationError):
        Drawing(
            entities=[
                {
                    "type": "unknown"
                }
            ]
        )