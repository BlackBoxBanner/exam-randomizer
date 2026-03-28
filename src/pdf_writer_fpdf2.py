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
    # Default body font size.
    font_size_pt: int = 12
    # Heading sizes.
    title_size_pt: int = 18
    subtitle_size_pt: int = 14
    page_format: str = "A4"
    # Page margins (A4, millimeters).
    margin_mm: float = 25.4
    image_max_width_mm: float = 160.0
    image_max_height_mm: float = 90.0
    question_image_max_width_mm: float = 160.0
    question_image_max_height_mm: float = 90.0
    option_image_max_width_mm: float = 80.0
    option_image_max_height_mm: float = 45.0
    options_layout: str = "single_col"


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

    _write_images(
        pdf,
        question.get("images", []),
        opts,
        max_width_mm=opts.question_image_max_width_mm,
        max_height_mm=opts.question_image_max_height_mm,
    )

    choices = question.get("choices", [])
    if opts.options_layout == "two_col":
        _write_choices_two_col(pdf, choices, opts)
    else:
        _write_choices_single_col(pdf, choices, opts)

    pdf.ln(1.5)


def _write_choices_single_col(pdf: "FPDF", choices: list[dict], opts: PdfRenderOptions) -> None:
    for choice_idx, choice in enumerate(choices):
        letter = chr(ord("A") + choice_idx)
        choice_text = str(choice.get("choice", "")).strip()
        pdf.set_x(opts.margin_mm + 6.0)
        pdf.multi_cell(0, 6, f"({letter}) {choice_text}", align="L")
        _write_images(
            pdf,
            choice.get("images", []),
            opts,
            indent_mm=8.0,
            max_width_mm=opts.option_image_max_width_mm,
            max_height_mm=opts.option_image_max_height_mm,
        )


def _estimate_choice_height(
    pdf: "FPDF",
    choice: dict,
    letter: str,
    opts: PdfRenderOptions,
    col_width_mm: float,
) -> float:
    _ = letter
    label_w_mm = 9.0
    line_h_mm = 6.0
    text_w = max(1.0, col_width_mm - label_w_mm)
    text = str(choice.get("choice", "")).strip()
    text_h = _count_wrapped_lines(pdf, text, text_w) * line_h_mm
    text_block_h = max(line_h_mm, text_h)

    images_h = 0.0
    for w_px, h_px in _iter_image_dimensions(choice.get("images", [])):
        aspect = h_px / w_px
        w_mm = min(opts.option_image_max_width_mm, text_w)
        h_mm = w_mm * aspect
        if h_mm > opts.option_image_max_height_mm:
            h_mm = opts.option_image_max_height_mm
            w_mm = h_mm / aspect
        images_h += h_mm + 2.0
    return text_block_h + images_h


def _write_choice_in_column(
    pdf: "FPDF",
    *,
    x_mm: float,
    y_mm: float,
    col_w_mm: float,
    letter: str,
    choice: dict,
    opts: PdfRenderOptions,
) -> None:
    label_w_mm = 9.0
    line_h_mm = 6.0
    text_x = x_mm + label_w_mm
    text_w = max(1.0, col_w_mm - label_w_mm)

    pdf.set_xy(x_mm, y_mm)
    pdf.cell(label_w_mm, line_h_mm, f"({letter})")
    pdf.set_xy(text_x, y_mm)
    pdf.multi_cell(
        text_w,
        line_h_mm,
        str(choice.get("choice", "")).strip(),
        align="L",
    )
    _write_images(
        pdf,
        choice.get("images", []),
        opts,
        base_x_mm=text_x,
        available_width_mm=text_w,
        allow_page_break=False,
        max_width_mm=opts.option_image_max_width_mm,
        max_height_mm=opts.option_image_max_height_mm,
    )


def _write_choices_two_col(pdf: "FPDF", choices: list[dict], opts: PdfRenderOptions) -> None:
    content_x = opts.margin_mm + 6.0
    content_w = pdf.w - (opts.margin_mm * 2) - 6.0
    gap_mm = 6.0
    col_w = (content_w - gap_mm) / 2
    left_x = content_x
    right_x = left_x + col_w + gap_mm

    i = 0
    while i < len(choices):
        left_idx = i
        right_idx = i + 1
        left_letter = chr(ord("A") + left_idx)
        left_h = _estimate_choice_height(pdf, choices[left_idx], left_letter, opts, col_w)

        right_h = 0.0
        if right_idx < len(choices):
            right_letter = chr(ord("A") + right_idx)
            right_h = _estimate_choice_height(pdf, choices[right_idx], right_letter, opts, col_w)

        row_h = max(left_h, right_h)
        _maybe_add_page_break(pdf, row_h + 1.0)
        row_top = pdf.get_y()

        # Left column
        _write_choice_in_column(
            pdf,
            x_mm=left_x,
            y_mm=row_top,
            col_w_mm=col_w,
            letter=left_letter,
            choice=choices[left_idx],
            opts=opts,
        )

        # Right column
        if right_idx < len(choices):
            right_letter = chr(ord("A") + right_idx)
            _write_choice_in_column(
                pdf,
                x_mm=right_x,
                y_mm=row_top,
                col_w_mm=col_w,
                letter=right_letter,
                choice=choices[right_idx],
                opts=opts,
            )

        pdf.set_y(row_top + row_h + 1.0)
        pdf.set_x(opts.margin_mm)
        i += 2


def _iter_image_dimensions(images_b64: list[str] | None):
    if not images_b64:
        return
    try:
        from PIL import Image
    except ImportError:
        return

    for image_b64 in images_b64:
        if not isinstance(image_b64, str) or not image_b64.strip():
            continue
        try:
            raw = base64.b64decode(image_b64, validate=True)
        except Exception:
            continue
        try:
            with Image.open(BytesIO(raw)) as img:
                w_px, h_px = img.size
        except Exception:
            continue
        if w_px > 0 and h_px > 0:
            yield w_px, h_px


def _count_wrapped_lines(pdf: "FPDF", text: str, width_mm: float) -> int:
    if width_mm <= 0:
        return 1
    if not text:
        return 1

    # fpdf2 can return the exact wrapped lines used by multi_cell.
    # Prefer this for accurate 2-column row-height calculation.
    try:
        split_lines = pdf.multi_cell(
            w=width_mm,
            h=6.0,
            text=text,
            dry_run=True,
            output="LINES",
            align="L",
        )
        if isinstance(split_lines, list) and split_lines:
            return len(split_lines)
    except Exception:
        pass

    # Fallback: character-based wrapping that works for languages
    # without spaces (e.g., Thai) and mixed content.
    lines = 0
    for paragraph in str(text).splitlines() or [""]:
        if not paragraph:
            lines += 1
            continue
        current = ""
        for ch in paragraph:
            candidate = f"{current}{ch}"
            if current and pdf.get_string_width(candidate) > width_mm:
                lines += 1
                current = ch
            else:
                current = candidate
        if current:
            lines += 1
    return max(1, lines)


def _write_images(
    pdf: "FPDF",
    images_b64: list[str] | None,
    opts: PdfRenderOptions,
    *,
    indent_mm: float = 0.0,
    base_x_mm: float | None = None,
    available_width_mm: float | None = None,
    allow_page_break: bool = True,
    max_width_mm: float | None = None,
    max_height_mm: float | None = None,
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

            x_base = base_x_mm if base_x_mm is not None else opts.margin_mm + indent_mm
            max_available_w = (
                available_width_mm
                if available_width_mm is not None
                else (pdf.w - opts.margin_mm * 2 - indent_mm)
            )
            effective_max_w = opts.image_max_width_mm if max_width_mm is None else max_width_mm
            effective_max_h = opts.image_max_height_mm if max_height_mm is None else max_height_mm
            w_mm = min(effective_max_w, max_available_w)
            h_mm = w_mm * aspect
            if h_mm > effective_max_h:
                h_mm = effective_max_h
                w_mm = h_mm / aspect

            if allow_page_break:
                _maybe_add_page_break(pdf, h_mm + 4)
            x = x_base + ((max_available_w - w_mm) / 2.0)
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

