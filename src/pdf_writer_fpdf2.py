from __future__ import annotations

import base64
import tempfile
from dataclasses import dataclass
from pathlib import Path
from io import BytesIO

from src.path_utils import safe_path_component


@dataclass(frozen=True)
class PdfRenderOptions:
    font_dir: Path
    font_family: str = "THSarabun"
    # LaTeX template uses 12pt article.
    font_size_pt: int = 12
    # Approximate LaTeX \\section* / \\subsection* sizing.
    title_size_pt: int = 18
    subtitle_size_pt: int = 14
    page_format: str = "A4"
    # LaTeX template uses geometry margin=1in.
    margin_mm: float = 25.4
    image_max_width_mm: float = 160.0
    image_max_height_mm: float = 90.0


def output_dir_for_exam_pdf(exam_name: str, base_output_dir: str = "output") -> Path:
    safe_exam_name = safe_path_component(exam_name, default="exam")
    return Path(base_output_dir) / "pdf" / safe_exam_name


def _register_thsarabun_fonts(pdf: "FPDF", *, font_dir: Path, family: str) -> None:
    regular = font_dir / "THSarabun.ttf"
    bold = font_dir / "THSarabun Bold.ttf"
    italic = font_dir / "THSarabun Italic.ttf"
    bold_italic = font_dir / "THSarabun BoldItalic.ttf"

    if not regular.exists():
        raise FileNotFoundError(f"Missing font file: {regular}")

    pdf.add_font(family, style="", fname=str(regular))
    if bold.exists():
        pdf.add_font(family, style="B", fname=str(bold))
    if italic.exists():
        pdf.add_font(family, style="I", fname=str(italic))
    if bold_italic.exists():
        pdf.add_font(family, style="BI", fname=str(bold_italic))


def _correct_choice_letter(question: dict) -> str:
    choices = question.get("choices", [])
    for idx, choice in enumerate(choices):
        if choice.get("correct") is True:
            return chr(ord("A") + idx)
    return "N/A"


def _maybe_add_page_break(pdf: "FPDF", height_mm: float) -> None:
    if hasattr(pdf, "will_page_break") and pdf.will_page_break(height_mm):  # fpdf2
        pdf.add_page()
        return

    # Fallback (older fpdf2): compare with page break trigger.
    if hasattr(pdf, "page_break_trigger"):
        if pdf.get_y() + height_mm > float(pdf.page_break_trigger):
            pdf.add_page()


def _write_heading(pdf: "FPDF", exam_name: str, variant_name: str, opts: PdfRenderOptions) -> None:
    pdf.set_font(opts.font_family, "B", opts.title_size_pt)
    pdf.set_x(opts.margin_mm)
    pdf.multi_cell(0, 8, exam_name)
    pdf.ln(0.5)
    pdf.set_font(opts.font_family, "", opts.subtitle_size_pt)
    pdf.set_x(opts.margin_mm)
    pdf.multi_cell(0, 7, variant_name)
    pdf.ln(1.5)


def _write_question(pdf: "FPDF", question: dict, index: int, opts: PdfRenderOptions) -> None:
    question_text = str(question.get("question", "")).strip()
    pdf.set_font(opts.font_family, "B", opts.font_size_pt)
    pdf.set_x(opts.margin_mm)
    pdf.multi_cell(0, 6, f"{index}. {question_text}")
    pdf.set_font(opts.font_family, "", opts.font_size_pt)

    _write_images(pdf, question.get("images", []), opts)

    choices = question.get("choices", [])
    for choice_idx, choice in enumerate(choices):
        letter = chr(ord("A") + choice_idx)
        choice_text = str(choice.get("choice", "")).strip()
        pdf.set_x(opts.margin_mm + 6.0)
        pdf.multi_cell(0, 6, f"({letter}) {choice_text}")
        _write_images(pdf, choice.get("images", []), opts, indent_mm=8.0)

    pdf.ln(1.5)


def _write_images(
    pdf: "FPDF",
    images_b64: list[str] | None,
    opts: PdfRenderOptions,
    *,
    indent_mm: float = 0.0,
) -> None:
    if not images_b64:
        return

    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Pillow is required for image rendering. Install: python -m pip install pillow") from exc

    temp_paths: list[Path] = []
    try:
        for image_b64 in images_b64:
            if not isinstance(image_b64, str) or not image_b64.strip():
                continue
            try:
                raw = base64.b64decode(image_b64, validate=True)
            except Exception:
                continue

            try:
                with Image.open(BytesIO(raw)) as img:
                    img_converted = img.convert("RGBA")
                    w_px, h_px = img_converted.size

                    # Write to a real temp file; fpdf2 image() is most reliable with paths.
                    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                    tmp_path = Path(tmp.name)
                    tmp.close()
                    img_converted.save(tmp_path, format="PNG")
                    temp_paths.append(tmp_path)
            except Exception:
                continue

            if w_px <= 0 or h_px <= 0:
                continue
            aspect = h_px / w_px

            w_mm = min(opts.image_max_width_mm, pdf.w - opts.margin_mm * 2 - indent_mm)
            h_mm = w_mm * aspect
            if h_mm > opts.image_max_height_mm:
                h_mm = opts.image_max_height_mm
                w_mm = h_mm / aspect

            _maybe_add_page_break(pdf, h_mm + 4)
            x = opts.margin_mm + indent_mm
            y = pdf.get_y()
            pdf.image(str(tmp_path), x=x, y=y, w=w_mm, h=h_mm)
            pdf.set_y(y + h_mm + 2)
            pdf.set_x(opts.margin_mm)
    finally:
        for p in temp_paths:
            try:
                p.unlink(missing_ok=True)
            except Exception:
                pass


def _write_answer_key(pdf: "FPDF", questions: list[dict], opts: PdfRenderOptions) -> None:
    pdf.add_page()
    pdf.set_font(opts.font_family, "B", opts.subtitle_size_pt)
    pdf.set_x(opts.margin_mm)
    pdf.multi_cell(0, 8, "Answer Key")
    pdf.ln(2)
    pdf.set_font(opts.font_family, "", opts.font_size_pt)

    for idx, q in enumerate(questions, start=1):
        pdf.set_x(opts.margin_mm)
        pdf.multi_cell(0, 6, f"{idx}. {_correct_choice_letter(q)}")


def write_variant_pdf(
    *,
    exam_name: str,
    variant_name: str,
    questions: list[dict],
    output_path: Path,
    opts: PdfRenderOptions,
) -> Path:
    try:
        from fpdf import FPDF
    except ImportError as exc:
        raise RuntimeError("fpdf2 is not installed. Install it with: python -m pip install fpdf2") from exc

    # fpdf2 uses fontTools to subset embedded fonts; it can emit noisy informational logs
    # like "feat NOT subset; ..." for some TTF tables on macOS fonts. Silence those.
    try:  # pragma: no cover
        import logging

        for name in ("fontTools", "fontTools.subset", "fontTools.ttLib"):
            logging.getLogger(name).setLevel(logging.ERROR)
    except Exception:
        pass

    pdf = FPDF(format=opts.page_format)
    pdf.set_auto_page_break(auto=True, margin=opts.margin_mm)
    pdf.set_margins(opts.margin_mm, opts.margin_mm, opts.margin_mm)
    pdf.add_page()

    _register_thsarabun_fonts(pdf, font_dir=opts.font_dir, family=opts.font_family)
    pdf.set_font(opts.font_family, "", opts.font_size_pt)

    _write_heading(pdf, exam_name, variant_name, opts)
    for idx, q in enumerate(questions, start=1):
        _write_question(pdf, q, idx, opts)

    _write_answer_key(pdf, questions, opts)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(output_path))
    return output_path

