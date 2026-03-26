from __future__ import annotations

from pathlib import Path

from compile_latex_pylatex import resolve_pdf_output_base


def test_resolve_pdf_mirrors_under_tex_root(tmp_path: Path) -> None:
    tex_root = tmp_path / "output" / "latex"
    pdf_dir = tmp_path / "output" / "pdf"
    tex = tex_root / "MyExam" / "variant_1.tex"
    tex.parent.mkdir(parents=True)
    tex.write_text("\\documentclass{article}\\begin{document}x\\end{document}")
    base = resolve_pdf_output_base(tex, tex_root=tex_root, pdf_dir=pdf_dir)
    assert base == pdf_dir / "MyExam" / "tex_variant_1"


def test_resolve_pdf_returns_none_when_tex_outside_root(tmp_path: Path) -> None:
    tex = tmp_path / "other" / "a.tex"
    tex.parent.mkdir(parents=True)
    tex.write_text("%")
    assert (
        resolve_pdf_output_base(
            tex,
            tex_root=tmp_path / "output" / "latex",
            pdf_dir=tmp_path / "output" / "pdf",
        )
        is None
    )
