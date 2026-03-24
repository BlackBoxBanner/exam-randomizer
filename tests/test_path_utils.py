from __future__ import annotations

from src.path_utils import safe_path_component


def test_safe_path_component_keeps_alnum_dash_underscore() -> None:
    assert safe_path_component("Exam-Set_01") == "Exam-Set_01"


def test_safe_path_component_replaces_invalid_chars() -> None:
    assert safe_path_component("IVAO Tower Control/TH") == "IVAO_Tower_Control_TH"


def test_safe_path_component_falls_back_to_default() -> None:
    assert safe_path_component("   ", default="fallback") == "fallback"
