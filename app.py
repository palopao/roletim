from __future__ import annotations

import hashlib
import html
import io
import json
import math
import re
from pathlib import Path
from typing import Any

import pytesseract
import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps, PngImagePlugin, UnidentifiedImageError


APP_DATA_KEY = "roletim_data"
ITEM_LIMIT = 30
BACKGROUND_PRESETS = {
    "Azul meia-noite": "#101a35",
    "Luz de cinema": "#193653",
    "Azul petróleo": "#123b43",
    "Indigo": "#202d56",
    "Violeta": "#29213f",
    "Ameixa": "#45243f",
    "Vinho": "#4a2336",
    "Floresta": "#183b32",
    "Esmeralda": "#17423e",
    "Terracota": "#63362f",
    "Chocolate": "#493326",
    "Carvão": "#20242d",
    "Noite rosa": "#48233d",
}
POSTER_BASE_WIDTHS = {
    "Póster": 1000,
    "Recibo": 760,
    "Cassete": 1200,
    "Festival": 1100,
    "Capa de álbum": 1200,
    "Minimalista": 1000,
}
WHEEL_COLORS = ["#4c82bb", "#a9c5df", "#d9a85d", "#b56359", "#70988c", "#796c9c"]
FONT_PATHS = {
    "Sem serifa": (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ),
    "Lato": ("/usr/share/fonts/truetype/lato/Lato-Regular.ttf",),
    "Cabin": ("/usr/share/fonts/opentype/cabin/Cabin-Regular.otf",),
    "Arimo": ("/usr/share/fonts/truetype/croscore/Arimo-Regular.ttf",),
    "Carlito": ("/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf",),
    "Serifada": (
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf",
    ),
    "Caladea": ("/usr/share/fonts/truetype/crosextra/Caladea-Regular.ttf",),
    "Monoespaçada": (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
    ),
}


WHEEL_COMPONENT = st.components.v2.component(
    "roletim_wheel",
    html="""
        <section class="wheel-shell" aria-label="Roleta de sorteio">
          <div class="wheel-stage">
            <span class="wheel-pointer" aria-hidden="true"></span>
            <canvas class="wheel-canvas" width="640" height="560"></canvas>
          </div>
          <div class="wheel-legend" id="wheel-legend" aria-label="Legenda da roleta"></div>
          <button class="spin-button" type="button">Girar a roleta</button>
        </section>
    """,
    css="""
        .wheel-shell {
          color: var(--st-text-color, #eef3fb);
          display: grid;
          justify-items: center;
          gap: 1rem;
          font-family: var(--st-font, sans-serif);
        }
        .wheel-stage { position: relative; width: min(100%, 620px); }
        .wheel-canvas { display: block; width: 100%; height: auto; }
        .wheel-pointer {
          position: absolute;
          z-index: 1;
          top: 0;
          left: 50%;
          width: 0;
          height: 0;
          border-left: 15px solid transparent;
          border-right: 15px solid transparent;
          border-top: 28px solid var(--st-primary-color, #79aee5);
          filter: drop-shadow(0 2px 6px #0008);
          transform: translateX(-50%);
        }
        .spin-button {
          border: 0;
          border-radius: 999px;
          padding: .8rem 1.5rem;
          color: #081426;
          background: var(--st-primary-color, #79aee5);
          font: 600 1rem var(--st-font, sans-serif);
          cursor: pointer;
        }
        .spin-button:focus-visible { outline: 3px solid #fff; outline-offset: 3px; }
        .spin-button:disabled { cursor: wait; opacity: .7; }
    """,
    js="""
        export default function (component) {
          const { data, parentElement, setTriggerValue } = component;
          const canvas = parentElement.querySelector(".wheel-canvas");
          const button = parentElement.querySelector(".spin-button");
          if (!canvas || !button) return;

          const ctx = canvas.getContext("2d");
          const items = Array.isArray(data?.items) ? data.items.map(String) : [];
          const colors = Array.isArray(data?.colors) ? data.colors : [];
          const centerX = canvas.width / 2;
          const centerY = canvas.height / 2;
          const radius = Math.min(centerX, centerY) - 22;
          const slice = items.length ? (Math.PI * 2) / items.length : 0;
          let rotation = Number.isFinite(data?.rotation) ? data.rotation : 0;

          function draw() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            if (!items.length) return;
            items.forEach((item, index) => {
              const start = -Math.PI / 2 + rotation + index * slice;
              ctx.beginPath();
              ctx.moveTo(centerX, centerY);
              ctx.arc(centerX, centerY, radius, start, start + slice);
              ctx.closePath();
              ctx.fillStyle = colors[index % colors.length] || "#4c82bb";
              ctx.fill();
              ctx.strokeStyle = "rgba(10, 20, 40, .65)";
              ctx.lineWidth = 2;
              ctx.stroke();
              ctx.save();
              ctx.translate(centerX, centerY);
              ctx.rotate(start + slice / 2);
              ctx.textAlign = "right";
              ctx.textBaseline = "middle";
              ctx.fillStyle = "#101a2d";
              ctx.font = "600 16px system-ui, sans-serif";
              const label = item.length > 24 ? item.slice(0, 23) + "…" : item;
              ctx.fillText(label, radius - 18, 0, radius * .62);
              ctx.restore();
            });
            ctx.beginPath();
            ctx.arc(centerX, centerY, 29, 0, Math.PI * 2);
            ctx.fillStyle = "#101a35";
            ctx.fill();
            ctx.strokeStyle = "rgba(255,255,255,.75)";
            ctx.lineWidth = 3;
            ctx.stroke();
          }

          canvas.setAttribute(
            "aria-label",
            `Roleta com ${items.length} opções: ${items.join(", ")}`
          );
          draw();
          button.disabled = items.length < 1;
          const previousWinner = Number.isInteger(data?.winner) ? data.winner : -1;
          button.onclick = () => {
            if (items.length < 1 || button.disabled) return;
            button.disabled = true;
            const winner = Math.floor(Math.random() * items.length);
            const from = rotation;
            const fullTurn = Math.PI * 2;
            const currentAngle = ((from % fullTurn) + fullTurn) % fullTurn;
            const targetAngle = ((-(winner + .5) * slice % fullTurn) + fullTurn) % fullTurn;
            const alignment = (targetAngle - currentAngle + fullTurn) % fullTurn;
            const to = from + fullTurn * 8 + alignment;
            const startTime = performance.now();
            const duration = 5600;

            function animate(now) {
              const progress = Math.min(1, (now - startTime) / duration);
              const eased = 1 - Math.pow(1 - progress, 4);
              rotation = from + (to - from) * eased;
              draw();
              if (progress < 1) {
                requestAnimationFrame(animate);
              } else {
                rotation = to;
                button.disabled = false;
                setTriggerValue("winner", { index: winner, rotation });
              }
            }
            requestAnimationFrame(animate);
          };
        }
    """,
)


def _initialize_state() -> None:
    defaults: dict[str, Any] = {
        "items": [],
        "mode": None,
        "winner_index": None,
        "wheel_rotation": 0.0,
        "animated_indices": [],
        "ocr_warning": False,
        "processed_upload_hash": None,
        "upload_widget_version": 0,
        "upload_error": None,
        "poster_background": "Azul meia-noite",
        "poster_font": "Sem serifa",
        "poster_size": 38,
        "poster_title_size": 56,
        "poster_text_color": "#f2eadc",
        "poster_custom_background": "#101a35",
        "poster_accent_color": "#d9a85d",
        "poster_title": "A LISTA",
        "poster_subtitle": "ESCOLHE O DESTINO",
        "poster_alignment": "Esquerda",
        "poster_density": "Confortável",
        "poster_columns": 1,
        "poster_bold": False,
        "poster_numbering": True,
        "poster_footer": True,
        "poster_style": "Póster",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    default_width = POSTER_BASE_WIDTHS.get(st.session_state["poster_style"], 1000)
    if "poster_width" not in st.session_state:
        st.session_state["poster_width"] = default_width
    elif type(st.session_state["poster_width"]) is not int or not 600 <= st.session_state["poster_width"] <= 1600:
        st.session_state["poster_width"] = default_width

    if st.session_state["poster_alignment"] not in {"Esquerda", "Centro", "Direita"}:
        st.session_state["poster_alignment"] = "Esquerda"
    if st.session_state["poster_density"] not in {"Compacto", "Confortável", "Espaçado"}:
        st.session_state["poster_density"] = "Confortável"
    if st.session_state["poster_columns"] not in {1, 2, 3}:
        st.session_state["poster_columns"] = 1


def _mark_list_changed() -> None:
    st.session_state["winner_index"] = None
    st.session_state["wheel_rotation"] = 0.0
    st.session_state["ocr_warning"] = False


def _reset_poster_width() -> None:
    style = st.session_state["poster_style"]
    st.session_state["poster_width"] = POSTER_BASE_WIDTHS.get(style, 1000)


def _add_item() -> None:
    value = str(st.session_state.get("new_item", "")).strip()
    if value:
        st.session_state["items"].append(value[:ITEM_LIMIT])
        _mark_list_changed()
    st.session_state["new_item"] = ""


def _move_item(index: int, offset: int) -> None:
    items = st.session_state["items"]
    target = index + offset
    if 0 <= index < len(items) and 0 <= target < len(items):
        items[index], items[target] = items[target], items[index]
        _mark_list_changed()
        st.session_state["animated_indices"] = [index, target]


def _remove_item(index: int) -> None:
    items = st.session_state["items"]
    if 0 <= index < len(items):
        del items[index]
        _mark_list_changed()
        if not items:
            _reset_image_upload()


def _reset_image_upload() -> None:
    st.session_state["processed_upload_hash"] = None
    st.session_state["upload_widget_version"] += 1
    st.session_state["upload_error"] = None


def _clear_items() -> None:
    st.session_state["items"] = []
    st.session_state["mode"] = None
    st.session_state["animated_indices"] = []
    _reset_image_upload()
    st.session_state["ocr_warning"] = False
    _mark_list_changed()


def _dismiss_ocr_warning() -> None:
    st.session_state["ocr_warning"] = False


def _get_font(family: str, size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    paths = FONT_PATHS[family]
    for path in paths:
        candidate = Path(path)
        if candidate.is_file():
            if bold:
                bold_stems = []
                if "Regular" in candidate.stem:
                    bold_stems.append(candidate.stem.replace("Regular", "Bold"))
                else:
                    bold_stems.append(f"{candidate.stem}-Bold")
                for stem in bold_stems:
                    bold_path = candidate.with_name(stem + candidate.suffix)
                    if bold_path.is_file():
                        candidate = bold_path
                        break
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default(size=size)


def _draw_wrapped(
    draw: ImageDraw.ImageDraw,
    text: str,
    position: tuple[int, int],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: str,
    max_width: int,
    *,
    anchor: str = "la",
    line_spacing: int = 8,
) -> int:
    x, y = position
    lines = text.splitlines() or [""]
    for line in lines:
        if draw.textbbox((0, 0), line, font=font)[2] > max_width:
            raise ValueError("O texto não cabe no cartaz com o tamanho de letra escolhido.")
        draw.text((x, y), line, font=font, fill=fill, anchor=anchor)
        y += font.size + line_spacing
    return y


def _wrap_to_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    def text_width(value: str) -> int:
        bounds = draw.textbbox((0, 0), value, font=font)
        return bounds[2] - bounds[0]

    lines: list[str] = []
    for paragraph in text.splitlines() or [text]:
        line = ""
        for word in paragraph.split():
            chunks: list[str] = []
            chunk = ""
            for character in word:
                if chunk and text_width(chunk + character) > max_width:
                    chunks.append(chunk)
                    chunk = character
                else:
                    chunk += character
            if chunk:
                chunks.append(chunk)

            for part in chunks:
                candidate = f"{line} {part}".strip()
                if line and text_width(candidate) > max_width:
                    lines.append(line)
                    line = part
                else:
                    line = candidate
        lines.append(line)
    return lines or [""]


def create_poster(
    items: list[str],
    *,
    background: str,
    font_family: str,
    font_size: int,
    title_size: int = 56,
    image_width: int | None = None,
    text_color: str,
    style: str,
    accent_color: str = "#d9a85d",
    title: str = "A LISTA",
    subtitle: str = "ESCOLHE O DESTINO",
    alignment: str = "Esquerda",
    density: str = "Confortável",
    columns: int = 1,
    bold_text: bool = False,
    show_numbers: bool = True,
    show_footer: bool = True,
) -> bytes:
    if not items:
        raise ValueError("Adiciona pelo menos uma opção para criar o cartaz.")
    if not all(item and len(item) <= ITEM_LIMIT for item in items):
        raise ValueError("Cada opção tem de ter entre 1 e 30 caracteres.")
    if columns not in {1, 2, 3}:
        raise ValueError("O cartaz pode ter entre 1 e 3 colunas.")
    if image_width is not None and not 600 <= image_width <= 1600:
        raise ValueError("A largura da imagem tem de estar entre 600 e 1600 píxeis.")

    safe_size = max(18, min(int(font_size), 76))
    safe_title_size = max(18, min(int(title_size), 120))
    small_size = 18
    subtitle_size = max(14, round(safe_title_size * 0.38))
    safe_title = title.strip()[:40] or "A LISTA"
    safe_subtitle = subtitle.strip()[:64]
    row_spacing_options = {
        "Compacto": 12,
        "Confortável": 25,
        "Espaçado": 42,
    }
    if density not in row_spacing_options:
        raise ValueError("Escolhe um espaçamento válido para o cartaz.")
    row_spacing = row_spacing_options[density]
    width = image_width or POSTER_BASE_WIDTHS.get(style, 1000)
    if style == "Recibo":
        margin = 56
        base_label_top = 220
        min_height = 720
    elif style == "Cassete":
        margin = 80
        base_label_top = 350
        min_height = 1000
    elif style == "Festival":
        margin = 78
        base_label_top = 365
        min_height = 1400
    elif style == "Capa de álbum":
        margin = 100
        base_label_top = 355
        min_height = 1200
    else:
        margin = 86 if style == "Minimalista" else 72
        base_label_top = 340 if style == "Minimalista" else 330
        min_height = 1200

    content_width = width - 2 * margin
    image = Image.new("RGB", (width, 1), background)
    draw = ImageDraw.Draw(image)
    title_font = _get_font(
        font_family,
        safe_title_size,
        bold=True,
    )
    body_font = _get_font(font_family, safe_size, bold=bold_text)
    small_font = _get_font(font_family, small_size)
    subtitle_font = _get_font(font_family, subtitle_size)
    line_spacing = max(5, round(safe_size * 0.2))
    header_gap = max(8, round(safe_title_size * 0.16))
    footer_line_spacing = 5
    centered_x = width // 2
    header_alignment = "Centro" if style in {"Recibo", "Cassete", "Festival", "Capa de álbum", "Minimalista"} else alignment
    header_x, header_anchor = {
        "Centro": (centered_x, "ma"),
        "Direita": (width - margin, "ra"),
        "Esquerda": (margin, "la"),
    }[header_alignment]

    def layout_header(
        entries: list[tuple[str, ImageFont.FreeTypeFont | ImageFont.ImageFont, str]],
        start_y: int,
    ) -> tuple[list[tuple[str, ImageFont.FreeTypeFont | ImageFont.ImageFont, str, int]], int]:
        positions: list[tuple[str, ImageFont.FreeTypeFont | ImageFont.ImageFont, str, int]] = []
        cursor = start_y
        for text, font, fill in entries:
            bounds = draw.textbbox((header_x, cursor), text, font=font, anchor=header_anchor)
            positions.append((text, font, fill, cursor))
            cursor = bounds[3] + header_gap
        return positions, cursor - header_gap

    def draw_header(
        positions: list[tuple[str, ImageFont.FreeTypeFont | ImageFont.ImageFont, str, int]],
    ) -> None:
        for text, font, fill, y in positions:
            draw.text((header_x, y), text, font=font, fill=fill, anchor=header_anchor)

    def header_lines(
        text: str,
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
        fill: str,
    ) -> list[tuple[str, ImageFont.FreeTypeFont | ImageFont.ImageFont, str]]:
        return [
            (line, font, fill)
            for line in _wrap_to_width(draw, text, font, content_width)
        ]

    option_count = f"{len(items):02d} OPÇÕES"
    if style == "Cassete":
        header_entries = header_lines("ROLETIM MIX", small_font, accent_color)
        header_entries.extend(header_lines(safe_title, title_font, text_color))
        if safe_subtitle:
            header_entries.extend(header_lines(safe_subtitle, subtitle_font, text_color))
        header_positions, header_bottom = layout_header(header_entries, 125)
        cassette_bottom = header_bottom + 24
        label_top = max(base_label_top, cassette_bottom + 78)
    elif style == "Recibo":
        header_entries = header_lines("ROLETIM", small_font, accent_color)
        header_entries.extend(header_lines(safe_title, title_font, text_color))
        if safe_subtitle:
            header_entries.extend(header_lines(safe_subtitle, subtitle_font, text_color))
        header_positions, header_bottom = layout_header(header_entries, 40)
        separator_y = header_bottom + 18
        label_top = max(base_label_top, separator_y + 28)
    elif style == "Festival":
        header_entries = header_lines("ROLETIM APRESENTA", small_font, accent_color)
        header_entries.extend(header_lines(safe_title, title_font, text_color))
        if safe_subtitle:
            header_entries.extend(header_lines(safe_subtitle, subtitle_font, text_color))
        header_entries.extend(header_lines(option_count, small_font, accent_color))
        header_positions, header_bottom = layout_header(header_entries, 92)
        label_top = max(base_label_top, header_bottom + 48)
    elif style == "Capa de álbum":
        header_entries = header_lines("ROLETIM  •  LADO A", small_font, accent_color)
        header_entries.extend(header_lines(safe_title, title_font, text_color))
        if safe_subtitle:
            header_entries.extend(header_lines(safe_subtitle, subtitle_font, text_color))
        header_entries.extend(header_lines(f"{len(items):02d} FAIXAS", small_font, accent_color))
        header_positions, header_bottom = layout_header(header_entries, 105)
        label_top = max(base_label_top, header_bottom + 42)
    else:
        header_entries = header_lines("ROLETIM", small_font, accent_color)
        header_entries.extend(header_lines(safe_title, title_font, text_color))
        if safe_subtitle:
            header_entries.extend(header_lines(safe_subtitle, subtitle_font, text_color))
        header_entries.extend(header_lines(option_count, small_font, accent_color))
        header_positions, header_bottom = layout_header(header_entries, 105)
        label_top = max(base_label_top, header_bottom + 42)

    column_gap = max(24, round(safe_size * 0.45))
    column_width = (content_width - column_gap * (columns - 1)) // columns
    labels = [
        f"{index:02d}. {item}" if show_numbers else item
        for index, item in enumerate(items, start=1)
    ]
    wrapped_labels = [
        _wrap_to_width(draw, label, body_font, column_width)
        for label in labels
    ]
    row_count = (len(items) + columns - 1) // columns
    row_heights = [
        max(
            len(wrapped_labels[index]) * (safe_size + line_spacing)
            for index in range(row * columns, min((row + 1) * columns, len(items)))
        )
        + row_spacing
        for row in range(row_count)
    ]
    footer_text = "FEITO COM ROLETIM  •  GUARDA A TUA LISTA"
    footer_lines = _wrap_to_width(draw, footer_text, small_font, content_width)
    footer_block_height = len(footer_lines) * (small_size + footer_line_spacing)
    footer_bottom_padding = 100 if style == "Capa de álbum" else 40
    footer_space = (
        max(175, footer_block_height + footer_bottom_padding + 40)
        if show_footer
        else 100
    )
    height = max(min_height, label_top + sum(row_heights) + footer_space)
    image = Image.new("RGB", (width, height), background)
    draw = ImageDraw.Draw(image)

    if style == "Cassete":
        draw.rounded_rectangle(
            (34, 34, width - 34, height - 34),
            radius=44,
            outline=accent_color,
            width=5,
        )
        draw.rounded_rectangle(
            (margin, 100, width - margin, cassette_bottom),
            radius=24,
            fill="#0b1428",
            outline=accent_color,
            width=3,
        )
    elif style == "Recibo":
        draw.line((margin, separator_y, width - margin, separator_y), fill=accent_color, width=2)
    elif style == "Festival":
        draw.rounded_rectangle(
            (34, 34, width - 34, height - 34),
            radius=32,
            outline=accent_color,
            width=4,
        )
        draw.ellipse((width - 210, 65, width - 70, 205), fill=accent_color)
        draw.ellipse((82, 245, 106, 269), fill=accent_color)
        draw.ellipse((width - 142, 270, width - 118, 294), fill=text_color)
    elif style == "Capa de álbum":
        draw.rectangle((38, 38, width - 38, height - 38), outline=accent_color, width=4)
        draw.rectangle((56, 56, width - 56, height - 56), outline=accent_color, width=1)
    draw_header(header_positions)

    y = label_top
    for row, row_height in enumerate(row_heights):
        for column in range(columns):
            index = row * columns + column
            if index >= len(items):
                break
            cell_left = margin + column * (column_width + column_gap)
            if alignment == "Centro":
                list_x, list_anchor = cell_left + column_width // 2, "ma"
            elif alignment == "Direita":
                list_x, list_anchor = cell_left + column_width, "ra"
            else:
                list_x, list_anchor = cell_left, "la"
            _draw_wrapped(
                draw,
                "\n".join(wrapped_labels[index]),
                (list_x, y),
                body_font,
                text_color,
                column_width,
                anchor=list_anchor,
                line_spacing=line_spacing,
            )
            if style in {"Póster", "Recibo", "Festival", "Capa de álbum"}:
                separator_y = y + row_height - row_spacing // 2
                draw.line(
                    (cell_left, separator_y, cell_left + column_width, separator_y),
                    fill=accent_color,
                    width=2 if style == "Festival" else 1,
                )
            elif style == "Cassete":
                marker_y = y + safe_size // 2
                draw.ellipse(
                    (cell_left - 22, marker_y - 4, cell_left - 14, marker_y + 4),
                    fill=accent_color,
                )
        y += row_height

    if show_footer:
        _draw_wrapped(
            draw,
            "\n".join(footer_lines),
            (centered_x, height - footer_bottom_padding - footer_block_height),
            small_font,
            accent_color,
            content_width,
            anchor="ma",
            line_spacing=footer_line_spacing,
        )
    metadata = PngImagePlugin.PngInfo()
    metadata.add_itxt(APP_DATA_KEY, json.dumps({"version": 1, "items": items}, ensure_ascii=False))
    output = io.BytesIO()
    image.save(output, format="PNG", pnginfo=metadata, optimize=True)
    return output.getvalue()


def _read_uploaded_image(raw: bytes) -> tuple[Image.Image | None, list[str] | None]:
    try:
        source = Image.open(io.BytesIO(raw))
        source.load()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError("O ficheiro não parece ser uma imagem válida. Escolhe outra imagem e tenta novamente.") from exc

    metadata = source.info.get(APP_DATA_KEY)
    if metadata is not None:
        try:
            payload = json.loads(metadata)
            if payload.get("version") != 1 or not isinstance(payload.get("items"), list):
                raise ValueError
            decoded = [
                value.strip()[:ITEM_LIMIT]
                for value in payload["items"]
                if isinstance(value, str) and value.strip()
            ]
        except (AttributeError, json.JSONDecodeError, TypeError, ValueError) as exc:
            source.close()
            raise ValueError("A imagem contém dados Roletim inválidos ou incompletos. Tenta novamente com outra imagem.") from exc
        source.close()
        if not decoded:
            raise ValueError("A imagem Roletim não contém opções para recuperar.")
        return None, decoded

    try:
        image = ImageOps.exif_transpose(source).convert("RGB")
    except (OSError, ValueError) as exc:
        source.close()
        raise ValueError("Não foi possível descodificar esta imagem. Tenta novamente com outro ficheiro.") from exc
    finally:
        source.close()
    return image, None


def _items_from_ocr(text: str) -> list[str]:
    candidates: list[str] = []
    for line in text.splitlines():
        cleaned = re.sub(r"^\s*(?:[-*•▪]\s*|\d{1,3}[.)]\s*)", "", line).strip()
        if not cleaned:
            continue
        parts = re.split(r"\s*(?:[,;|•])\s*", cleaned)
        candidates.extend(part.strip() for part in parts if part.strip())
    return [item[:ITEM_LIMIT] for item in candidates if item.strip()]


def _import_image(uploaded: Any) -> None:
    raw = uploaded.getvalue()
    fingerprint = hashlib.sha256(raw).hexdigest()
    if fingerprint == st.session_state["processed_upload_hash"]:
        return
    st.session_state["processed_upload_hash"] = fingerprint
    st.session_state["upload_error"] = None

    status_container = None
    try:
        with st.status("A descodificar a imagem…", expanded=False) as status:
            status_container = status
            progress = st.progress(0, text="A abrir a imagem…")
            image, embedded_items = _read_uploaded_image(raw)
            progress.progress(45, text="A verificar os dados da lista…")
            if embedded_items is not None:
                items = embedded_items
                imported_by_ocr = False
            else:
                progress.progress(60, text="A tentar reconhecer texto…")
                if image is None:
                    raise ValueError("Não foi possível preparar a imagem para OCR.")
                try:
                    text = pytesseract.image_to_string(
                        image,
                        lang="por+eng",
                        config="--psm 6",
                    )
                except pytesseract.TesseractNotFoundError as exc:
                    raise RuntimeError(
                        "O Tesseract OCR não está instalado neste sistema. Em Linux, instala "
                        "`tesseract-ocr`, `tesseract-ocr-eng` e `tesseract-ocr-por` e tenta novamente."
                    ) from exc
                except pytesseract.TesseractError as exc:
                    error_text = str(exc).lower()
                    if "failed loading language" in error_text or "error opening data file" in error_text:
                        raise RuntimeError(
                            "O Tesseract está instalado, mas faltam os dados de idioma português/inglês. "
                            "Instala `tesseract-ocr-eng` e `tesseract-ocr-por`."
                        ) from exc
                    raise RuntimeError(
                        "O OCR não conseguiu ler esta imagem. Tenta uma imagem mais nítida e com texto bem separado."
                    ) from exc
                finally:
                    image.close()
                items = _items_from_ocr(text)
                imported_by_ocr = True
                if not items:
                    raise ValueError(
                        "Não foi encontrado texto útil para formar uma lista. Tenta uma imagem mais nítida com nomes ou títulos separados."
                    )

            st.session_state["items"] = items
            st.session_state["winner_index"] = None
            st.session_state["ocr_warning"] = imported_by_ocr
            progress.progress(100, text="Lista recuperada.")
            status.update(label="Lista recuperada", state="complete")
    except (ValueError, RuntimeError) as exc:
        if status_container is not None:
            status_container.update(label="Não foi possível descodificar a imagem", state="error")
        st.session_state["upload_error"] = str(exc)


def _retry_upload() -> None:
    st.session_state["processed_upload_hash"] = None
    st.session_state["upload_error"] = None


def _draw_item_editor(items: list[str]) -> None:
    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
        wrap=False,
    ):
        st.subheader("As tuas opções")
        st.button(
            "Apagar todas",
            icon=":material/delete_sweep:",
            help="Apagar todas as opções da lista",
            key="clear_items",
            on_click=_clear_items,
            size="small",
        )
    st.caption(f"{len(items)} {'opção' if len(items) == 1 else 'opções'} · máximo de {ITEM_LIMIT} caracteres por opção")
    animated_indices = [
        index
        for index in st.session_state["animated_indices"]
        if 0 <= index < len(items)
    ]
    if animated_indices:
        selectors = ", ".join(f".st-key-item-row-{index}" for index in animated_indices)
        st.html(
            f"""
            <style>
            @keyframes roletim-row-swap {{
              0% {{ transform: translateY(0); outline: 1px solid transparent; }}
              45% {{ transform: translateY(-5px); outline: 1px solid var(--st-primary-color); }}
              100% {{ transform: translateY(0); outline: 1px solid transparent; }}
            }}
            {selectors} {{ animation: roletim-row-swap 460ms ease-out; }}
            @media (prefers-reduced-motion: reduce) {{
              {selectors} {{ animation: none; }}
            }}
            </style>
            """
        )
    for index, item in enumerate(items):
        with st.container(border=True, key=f"item-row-{index}"):
            name_col, actions_col = st.columns([4, 1], vertical_alignment="center")
            name_col.markdown(f"**{index + 1:02d}**　{html.escape(item)}")
            with actions_col.container(
                horizontal=True,
                vertical_alignment="center",
                wrap=False,
                gap="xsmall",
            ):
                st.button(
                    "",
                    icon=":material/arrow_upward:",
                    key=f"move_up_{index}",
                    help="Mover para cima",
                    disabled=index == 0,
                    on_click=_move_item,
                    args=(index, -1),
                    size="small",
                )
                st.button(
                    "",
                    icon=":material/arrow_downward:",
                    key=f"move_down_{index}",
                    help="Mover para baixo",
                    disabled=index == len(items) - 1,
                    on_click=_move_item,
                    args=(index, 1),
                    size="small",
                )
                st.button(
                    "",
                    icon=":material/delete:",
                    key=f"delete_{index}",
                    help="Apagar opção",
                    on_click=_remove_item,
                    args=(index,),
                    size="small",
                )
    if animated_indices:
        st.session_state["animated_indices"] = []


def _render_wheel(items: list[str]) -> None:
    st.subheader("Deixa o acaso escolher")
    result = WHEEL_COMPONENT(
        key="roletim-wheel",
        data={
            "items": items,
            "colors": WHEEL_COLORS,
            "rotation": st.session_state["wheel_rotation"],
            "winner": st.session_state["winner_index"],
        },
        on_winner_change=lambda: None,
    )
    spin_result = result.winner
    if isinstance(spin_result, dict):
        winner_index = spin_result.get("index")
        rotation = spin_result.get("rotation")
        if (
            isinstance(winner_index, int)
            and 0 <= winner_index < len(items)
            and isinstance(rotation, (int, float))
            and math.isfinite(rotation)
        ):
            st.session_state["winner_index"] = winner_index
            st.session_state["wheel_rotation"] = float(rotation)
            st.rerun()

    winner_index = st.session_state["winner_index"]
    if winner_index is not None and 0 <= winner_index < len(items):
        _, center_col, _ = st.columns([1, 2, 1])
        with center_col:
            st.success(f"A escolha é: **{items[winner_index]}**", icon=":material/celebration:")
            if st.button("Remover o vencedor da lista", icon=":material/delete:", width="stretch"):
                _remove_item(winner_index)
                st.rerun()


def _render_poster(items: list[str]) -> None:
    st.subheader("O teu cartaz")
    with st.expander("Personalizar cartaz", expanded=False):
        with st.expander("Texto e letras", expanded=False):
            title_col, subtitle_col = st.columns(2)
            title_col.text_input("Título principal", key="poster_title", max_chars=40)
            subtitle_col.text_input("Linha complementar", key="poster_subtitle", max_chars=64)

            st.selectbox("Tipo de letra", list(FONT_PATHS), key="poster_font")
            size_col, title_size_col = st.columns(2, vertical_alignment="bottom")
            size_col.slider("Tamanho do texto", 20, 60, key="poster_size")
            title_size_col.slider("Tamanho do título", 24, 120, key="poster_title_size")
            st.toggle("Texto a negrito", key="poster_bold")

        with st.expander("Cores", expanded=False):
            background_choice = st.selectbox(
                "Fundo",
                [*BACKGROUND_PRESETS, "Personalizada"],
                key="poster_background",
            )
            background = (
                st.color_picker("Cor de fundo personalizada", key="poster_custom_background")
                if background_choice == "Personalizada"
                else BACKGROUND_PRESETS[background_choice]
            )
            text_col, accent_col = st.columns(2, vertical_alignment="bottom")
            text_col.color_picker("Cor do texto", key="poster_text_color")
            accent_col.color_picker("Cor de destaque", key="poster_accent_color")

        with st.expander("Estilo e disposição", expanded=False):
            st.selectbox(
                "Estilo",
                ["Póster", "Recibo", "Cassete", "Festival", "Capa de álbum", "Minimalista"],
                key="poster_style",
                on_change=_reset_poster_width,
                help="Ao mudar de estilo, a largura volta ao valor predefinido desse estilo.",
            )
            st.slider("Largura da imagem (px)", 600, 1600, step=20, key="poster_width")
            alignment_col, density_col = st.columns(2)
            alignment_col.segmented_control(
                "Alinhamento da lista",
                ["Esquerda", "Centro", "Direita"],
                key="poster_alignment",
                required=True,
            )
            density_col.segmented_control(
                "Espaçamento",
                ["Compacto", "Confortável", "Espaçado"],
                key="poster_density",
                required=True,
            )
            st.segmented_control(
                "Nº de colunas",
                [1, 2, 3],
                key="poster_columns",
                required=True,
            )

        with st.expander("Elementos do cartaz", expanded=False):
            st.toggle("Mostrar numeração", key="poster_numbering")
            st.toggle("Mostrar assinatura", key="poster_footer")

    poster = create_poster(
        items,
        background=background,
        font_family=st.session_state["poster_font"],
        font_size=st.session_state["poster_size"],
        title_size=st.session_state["poster_title_size"],
        image_width=st.session_state["poster_width"],
        text_color=st.session_state["poster_text_color"],
        style=st.session_state["poster_style"],
        accent_color=st.session_state["poster_accent_color"],
        title=st.session_state["poster_title"],
        subtitle=st.session_state["poster_subtitle"],
        alignment=st.session_state["poster_alignment"],
        density=st.session_state["poster_density"],
        columns=st.session_state["poster_columns"],
        bold_text=st.session_state["poster_bold"],
        show_numbers=st.session_state["poster_numbering"],
        show_footer=st.session_state["poster_footer"],
    )
    st.image(
        poster,
        caption="Pré-visualização do cartaz com os dados Roletim embutidos no PNG.",
        width="stretch",
        alt=f"Cartaz {st.session_state['poster_style'].lower()} com {len(items)} opções da lista.",
    )
    st.download_button(
        "Transferir imagem",
        data=poster,
        file_name="roletim-lista.png",
        mime="image/png",
        icon=":material/download:",
        type="primary",
    )
    st.caption(
        "A lista fica guardada nos metadados do PNG. Compressões fortes ou conversões em redes sociais podem remover estes dados."
    )


def main() -> None:
    st.set_page_config(
        page_title="Roletim",
        page_icon=":material/casino:",
        layout="centered",
    )
    _initialize_state()

    st.title("Roletim", icon=":material/casino:")
    st.caption("Cria uma lista, gira a roleta ou guarda-a.")

    input_col, or_col, upload_col = st.columns(
        [3, 0.15, 1.5],
        gap="xsmall",
        vertical_alignment="bottom",
        wrap=True,
    )
    input_col.text_input(
        "Adicionar uma opção",
        key="new_item",
        max_chars=ITEM_LIMIT,
        placeholder="Ex.: Ir à praia",
        on_change=_add_item,
    )
    or_col.caption("ou")
    with upload_col:
        with st.popover("Inserir imagem", icon=":material/add_photo_alternate:", width="stretch"):
            st.file_uploader(
                "Escolher uma imagem",
                type=["png", "jpg", "jpeg", "webp"],
                key=f"list_image_upload_{st.session_state['upload_widget_version']}",
                help="Recupera os dados de um PNG Roletim ou tenta ler uma lista por OCR.",
            )

    upload_key = f"list_image_upload_{st.session_state['upload_widget_version']}"
    uploaded = st.session_state.get(upload_key)
    if uploaded is not None:
        _import_image(uploaded)

    if st.session_state["upload_error"]:
        st.error(st.session_state["upload_error"], title="Não foi possível ler a imagem")
        st.button(
            "Tentar novamente",
            icon=":material/replay:",
            on_click=_retry_upload,
            key="retry_upload",
        )

    if st.session_state["ocr_warning"]:
        with st.container(key="ocr_warning_panel"):
            st.warning(
                "A leitura por OCR pode conter erros. Revê os nomes e a ordem da lista.",
                title="Confirma a leitura da imagem",
            )
            st.button(
                "",
                icon=":material/close:",
                help="Fechar aviso",
                key="dismiss_ocr",
                on_click=_dismiss_ocr_warning,
            )
        st.html(
            """
            <style>
            .st-key-ocr_warning_panel { position: relative; }
            .st-key-dismiss_ocr {
              position: absolute;
              top: 0.25rem;
              right: 0.25rem;
              z-index: 1;
            }
            </style>
            """
        )

    items = st.session_state["items"]
    if items:
        _draw_item_editor(items)
        wheel_col, poster_col = st.columns(2)
        if wheel_col.button(
            "Gerar roleta",
            icon=":material/casino:",
            type="primary",
            key="choose_wheel",
            width="stretch",
        ):
            st.session_state["mode"] = "wheel"
            st.session_state["winner_index"] = None
        if poster_col.button(
            "Gerar imagem",
            icon=":material/image:",
            key="choose_poster",
            width="stretch",
        ):
            st.session_state["mode"] = "poster"

        if st.session_state["mode"] == "wheel":
            _render_wheel(items)
        elif st.session_state["mode"] == "poster":
            _render_poster(items)
    else:
        st.info("Adiciona a primeira opção acima para começar a tua lista.", icon=":material/lightbulb:")


if __name__ == "__main__":
    main()
