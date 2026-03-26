from __future__ import annotations

import argparse
from pathlib import Path
import sys


def resolve_pdf_output_base(
    tex_path: Path,
    *,
    tex_root: Path,
    pdf_dir: Path,
) -> Path | None:
    """
    If tex_path is under tex_root, return the PDF output path without extension under pdf_dir
    (mirroring the relative path under tex_root). Otherwise return None (caller uses next to .tex).
    """
    try:
        tex_resolved = tex_path.resolve()
        root_resolved = tex_root.resolve()
        rel = tex_resolved.relative_to(root_resolved)
    except ValueError:
        return None
    out_dir = pdf_dir.resolve() / rel.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / f"tex_{rel.stem}"


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compile .tex files to PDF using PyLaTeX (with XeLaTeX by default)."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to a .tex file or a directory containing .tex files.",
    )
    parser.add_argument(
        "--compiler",
        default="xelatex",
        help="LaTeX compiler command (default: xelatex).",
    )
    parser.add_argument(
        "--pattern",
        default="*.tex",
        help="Glob pattern when --input is a directory (default: *.tex).",
    )
    parser.add_argument(
        "--keep-tex",
        action="store_true",
        help="Keep generated .tex helper file from PyLaTeX.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show compiler output.",
    )
    parser.add_argument(
        "--pdf-dir",
        default="output/pdf",
        help="When --input is under --tex-root, write PDFs here mirroring the tex tree (default: output/pdf).",
    )
    parser.add_argument(
        "--tex-root",
        default="output/latex",
        help="Root directory for .tex layout; used with --pdf-dir (default: output/latex).",
    )
    return parser.parse_args(argv)


def _collect_tex_files(input_path: Path, pattern: str) -> list[Path]:
    if input_path.is_file():
        if input_path.suffix.lower() != ".tex":
            raise ValueError(f"Input file is not a .tex file: {input_path}")
        return [input_path]
    if input_path.is_dir():
        return sorted(p for p in input_path.glob(pattern) if p.is_file())
    raise ValueError(f"Input path not found: {input_path}")


def _compile_one(
    tex_path: Path,
    *,
    compiler: str,
    keep_tex: bool,
    verbose: bool,
    pdf_output_base: Path | None,
) -> Path:
    try:
        from pylatex import Document
    except ImportError as exc:
        raise RuntimeError(
            "PyLaTeX is not installed. Install it with: python -m pip install pylatex"
        ) from exc

    tex_content = tex_path.read_text(encoding="utf-8")

    # Use PyLaTeX's compile flow, but feed an existing full LaTeX document.
    doc = Document()
    doc.dumps = lambda: tex_content  # type: ignore[method-assign]

    output_without_ext = (
        pdf_output_base
        if pdf_output_base is not None
        else tex_path.with_name(f"tex_{tex_path.stem}").with_suffix("")
    )
    doc.generate_pdf(
        filepath=str(output_without_ext),
        clean=True,
        clean_tex=not keep_tex,
        compiler=compiler,
        silent=not verbose,
    )
    return output_without_ext.with_suffix(".pdf")


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    input_path = Path(args.input)
    tex_root = Path(args.tex_root)
    pdf_dir = Path(args.pdf_dir)

    try:
        tex_files = _collect_tex_files(input_path, args.pattern)
    except ValueError as exc:
        print(f"Error: {exc}")
        return 1

    if not tex_files:
        print(f"No .tex files found in: {input_path}")
        return 1

    failed = False
    for tex_file in tex_files:
        try:
            pdf_base = resolve_pdf_output_base(tex_file, tex_root=tex_root, pdf_dir=pdf_dir)
            pdf_path = _compile_one(
                tex_file,
                compiler=args.compiler,
                keep_tex=args.keep_tex,
                verbose=args.verbose,
                pdf_output_base=pdf_base,
            )
            print(f"Compiled: {tex_file} -> {pdf_path}")
        except Exception as exc:  # noqa: BLE001
            failed = True
            print(f"Failed: {tex_file}")
            print(f"  Reason: {exc}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
