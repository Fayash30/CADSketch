import pytest

from pydantic import ValidationError

from cadsketch.app.tools import execute_tool


def test_create_rectangle():

    result = execute_tool(
        "create_rectangle",
        {
            "x": 0,
            "y": 0,
            "width": 5000,
            "height": 4000,
            "label": "Bedroom"
        }
    )

    assert result.type == "rectangle"
    assert result.width == 5000


def test_unknown_tool():

    with pytest.raises(ValueError):
        execute_tool("invalid_tool", {})


def test_invalid_dimensions():

    with pytest.raises(ValidationError):
        execute_tool(
            "create_circle",
            {
                "cx": 100,
                "cy": 100,
                "radius": -50
            }
        )


def test_missing_argument():

    with pytest.raises(TypeError):
        execute_tool(
            "create_circle",
            {"cx": 100}
        )