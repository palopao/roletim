import json
import random
import base64
import io
import os

import streamlit as st
from streamlit_extras.let_it_rain import rain
from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

st.set_page_config(page_title="Roletim", page_icon="\U0001F3B6", layout="centered")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
APP_NAME = "Roletim"
MAX_CHARS = 30
WHEEL_HEIGHT = 520

BACKGROUNDS = {
    "Cinema escuro": "#0b0c10",
    "Azul profundo": "#121826",
    "Noite azul": "#0f172a",
    "Preto azulado": "#0a0a12",
    "Azul neon": "#0a192f",
}

STYLES = {
    "P\u00f3ster": "poster",
    "Recibo": "receipt",
    "Cassete": "cassette",
}

FONTS = [
    ("Padr\u00e3o", None),
    ("DejaVu Sans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ("DejaVu Sans Bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("Liberation Sans", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
]
FONTS = [(name, path) for name, path in FONTS if path is None or os.path.exists(path)]

# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .block-container {padding-top: 1rem; padding-bottom: 2rem; max-width: 720px;}
    h1, h2, h3, .stMarkdown, p, label, span {color: #e8eaf6 !important;}
    .stApp {background: #0b0c10;}
    .roletim-title {
        font-size: 2.5rem; font-weight: 800; letter-spacing: 2px;
        text-align: center; margin: 0.25rem 0 0.5rem 0;
        background: linear-gradient(90deg, #64b5f6, #bb86fc);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .roletim-sub {text-align: center; color: #90a4ae; margin-bottom: 1.5rem; font-size: 0.95rem;}
    .chip-row {display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; margin: 0.4rem 0;}
    .chip {
        display: inline-flex; align-items: center; gap: 0.35rem;
        background: #1f2937; border: 1px solid #374151; border-radius: 999px;
        padding: 0.18rem 0.7rem; color: #e5e7eb; font-size: 0.9rem;
    }
    .chip b {color: #64b5f6;}
    .chip-btn {
        background: transparent; border: none; color: #ef4444; cursor: pointer;
        font-size: 1.1rem; line-height: 1; padding: 0 0.25rem;
    }
    .chip-btn:hover {color: #b91c1c;}
    .order-btn {
        background: transparent; border: none; color: #64b5f6; cursor: pointer;
        font-size: 1rem; padding: 0 0.35rem;
    }
    .order-btn:hover {color: #90caf9;}
    .stButton > button {
        background: #1f2937; color: #e5e7eb; border: 1px solid #374151;
        border-radius: 8px; padding: 0.5rem 1rem; font-weight: 600;
    }
    .stButton > button:hover {background: #374151; border-color: #64b5f6; color: #64b5f6;}
    .stButton > button[kind="primary"] {
        background: #64b5f6; color: #0b0c10; border-color: #64b5f6;
    }
    .stButton > button[kind="primary"]:hover {background: #90caf9;}
    .stTextInput > div > div > input {
        background: #111827; color: #e5e7eb; border: 1px solid #374151; border-radius: 8px;
    }
    .stFileUploader {color: #e5e7eb;}
    .warn {background: #7f1d1d; color: #fecaca; border: 1px dashed #991b1b;
           border-radius: 8px; padding: 0.75rem 1rem; margin: 0.75rem 0; font-size: 0.9rem;}
    .warn b {color: #fecaca;}
    .ok {background: #14532d; color: #bbf7d0; border: 1px solid #16a34a;
         border-radius: 8px; padding: 0.75rem 1rem; margin: 0.75rem 0; font-size: 0.9rem;}
    .winner {
        text-align: center; padding: 2rem 1rem; border-radius: 16px;
        background: #111827; border: 2px solid #64b5f6; margin: 1rem 0;
    }
    .winner b {font-size: 2.2rem; color: #64b5f6; display: block; margin-top: 0.5rem;}
    .result-big {text-align: center; font-size: 2.6rem; font-weight: 800;
                 color: #64b5f6; margin: 1rem 0; letter-spacing: 2px;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
def init_state():
    ss = st.session_state
    ss.setdefault("items", [])
    ss.setdefault("mode", "list")  # list | wheel | image
    ss.setdefault("winner", None)
    ss.setdefault("winner_idx", None)
    ss.setdefault("img_warning", None)
    ss.setdefault("img_warning_acked", False)
    ss.setdefault("gen_img", None)      # PIL Image
    ss.setdefault("gen_img_bytes", None)
    ss.setdefault("edit_bg", "Cinema escuro")
    ss.setdefault("edit_style", "P\u00f3ster")
    ss.setdefault("edit_font", "Padr\u00e3o")
    ss.setdefault("edit_fg", "#e8eaf6")
    ss.setdefault("edit_size", 40)
    ss.setdefault("embed_data", True)

init_state()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def add_item(text):
    text = text.strip()
    if not text:
        return False
    if len(text) > MAX_CHARS:
        st.error(f"Item demasiado longo (m\u00e1ximo {MAX_CHARS} caracteres).")
        return False
    if text in st.session_state["items"]:
        st.warning("Item j\u00e1 existe na lista.")
        return False
    st.session_state["items"].append(text)
    return True

def remove_item(idx):
    items = st.session_state["items"]
    if 0 <= idx < len(items):
        items.pop(idx)

def move_item(idx, direction):
    items = st.session_state["items"]
    if direction == "up" and idx > 0:
        items[idx], items[idx - 1] = items[idx - 1], items[idx]
    elif direction == "down" and idx < len(items) - 1:
        items[idx], items[idx + 1] = items[idx + 1], items[idx]

def clear_items():
    st.session_state["items"] = []
    st.session_state["winner"] = None
    st.session_state["winner_idx"] = None
    st.session_state["mode"] = "list"
    st.session_state["img_warning"] = None
    st.session_state["img_warning_acked"] = False

# ---------------------------------------------------------------------------
# Image decode / OCR
# ---------------------------------------------------------------------------
def _try_ocr(pil_img):
    try:
        import pytesseract  # type: ignore
        txt = pytesseract.image_to_string(pil_img, lang="por+eng")
        return txt
    except Exception:
        return None

def decode_uploaded_image(uploaded):
    """Returns (items, source_kind, warning).
    source_kind: 'site' | 'ocr' | 'none'
    """
    pil_img = Image.open(uploaded).convert("RGB")

    # 1) Site-encoded data (PNG metadata)
    meta = pil_img.info
    raw = None
    for key in ("roletim", "Roletim", "items", "description", "Comment"):
        if key in meta and isinstance(meta[key], str):
            raw = meta[key]
            break
    if raw is None:
        # try textual chunks generically
        for key, val in meta.items():
            if isinstance(val, str) and ("roletim" in key.lower() or val.startswith("[")):
                raw = val
                break

    if raw:
        try:
            data = json.loads(raw)
            if isinstance(data, list) and all(isinstance(x, str) for x in data):
                return data, "site", None
        except Exception:
            pass

    # 2) OCR fallback
    ocr_txt = _try_ocr(pil_img)
    if ocr_txt:
        lines = [ln.strip() for ln in ocr_txt.splitlines() if ln.strip()]
        looks_list = len(lines) >= 2 or any(ch in ocr_txt for ch in [",", "-", "\u2022", "\n"])
        if looks_list:
            items = [ln for ln in lines if len(ln) <= MAX_CHARS]
            warn = ("Texto extra\u00eddo por OCR. Pode conter erros \u2014 confira a lista antes de gerar.")
            return items, "ocr", warn

    return [], "none", None

# ---------------------------------------------------------------------------
# Image generation
# ---------------------------------------------------------------------------
def _load_font(size, font_path):
    if font_path and os.path.exists(font_path):
        try:
            return ImageFont.truetype(font_path, size)
        except Exception:
            pass
    return ImageFont.load_default()

def generate_image(items, bg, style, fg, size, embed):
    bg_hex = BACKGROUNDS[bg]
    bg_rgb = tuple(int(bg_hex.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    fg_rgb = tuple(int(fg.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))

    W, H = 900, 1200
    img = Image.new("RGB", (W, H), bg_rgb)
    draw = ImageDraw.Draw(img)

    font_path = None
    for name, path in FONTS:
        if name == st.session_state["edit_font"]:
            font_path = path
            break
    font_title = _load_font(max(44, size + 14), font_path)
    font_item = _load_font(size, font_path)

    style_key = STYLES[style]

    if style_key == "poster":
        # decorative rings
        for r in (300, 220, 140):
            draw.ellipse([W // 2 - r, H // 2 - 300 - r, W // 2 + r, H // 2 - 300 + r],
                         outline=tuple(min(255, c + 40) for c in bg_rgb), width=3)
        draw.text((W // 2, 150), APP_NAME, font=font_title, fill=fg_rgb, anchor="mm")
        draw.text((W // 2, 260), "Sorteio", font=font_item, fill=(100, 181, 246), anchor="mm")
        y = 420
        gap = size + 18
        for it in items:
            draw.text((W // 2, y), it, font=font_item, fill=fg_rgb, anchor="mm")
            y += gap
    elif style_key == "receipt":
        draw.rectangle([60, 100, W - 60, H - 100], outline=(60, 60, 80), width=2)
        draw.text((W // 2, 140), APP_NAME, font=font_title, fill=fg_rgb, anchor="mm")
        draw.line([100, 210, W - 100, 210], fill=(60, 60, 80), width=2)
        y = 250
        for it in items:
            draw.text((100, y), "> " + it, font=font_item, fill=fg_rgb)
            y += size + 14
    else:  # cassette
        draw.rectangle([80, 400, W - 80, 800], fill=(25, 25, 40), outline=(70, 70, 100), width=3)
        draw.ellipse([140, 460, 260, 580], outline=(70, 70, 100), width=4)
        draw.ellipse([640, 460, 760, 580], outline=(70, 70, 100), width=4)
        draw.text((W // 2, 300), APP_NAME, font=font_title, fill=fg_rgb, anchor="mm")
        draw.text((W // 2, 920), "MIX: " + "  |  ".join(items[:6]), font=font_item, fill=fg_rgb, anchor="mm")

    # Hidden data embed in PNG metadata
    if embed and items:
        meta = PngInfo()
        meta.add_text("roletim", json.dumps(items, ensure_ascii=False))
    else:
        meta = None

    buf = io.BytesIO()
    img.save(buf, format="PNG", pnginfo=meta)
    buf.seek(0)
    return Image.open(buf), buf.getvalue()

# ---------------------------------------------------------------------------
# Wheel HTML/JS
# ---------------------------------------------------------------------------
def wheel_html(items, winner_idx):
    items_json = json.dumps(items, ensure_ascii=False)
    n = len(items)
    winner = winner_idx if winner_idx is not None else -1
    tmpl = r'''
    <div style="background:#0b0c10;padding:1rem;border-radius:12px;text-align:center;">
      <canvas id="wheel" width="{WHEEL_HEIGHT}" height="{WHEEL_HEIGHT}" style="background:#111827;border:2px solid #64b5f6;border-radius:50%;box-shadow:0 0 40px rgba(100,181,246,0.35);max-width:100%;"></canvas>
      <div id="result" style="margin-top:1rem;font-weight:800;color:#64b5f6;font-size:1.5rem;display:none;"></div>
    </div>
    <script>
    (function(){{
      const cvs = document.getElementById('wheel');
      const ctx = cvs.getContext('2d');
      const res = document.getElementById('result');
      const cx = cvs.width / 2, cy = cvs.height / 2, R = cvs.width / 2 - 20;
      const items = {ITEMS_JSON};
      const winner = {WINNER};
      const n = items.length;
      const colors = ['#64b5f6','#bb86fc','#4fc3f7','#9575cd','#4db6ac','#ff8a65','#aed581','#ffd54f'];
      let angle = -Math.PI / 2;
      let spinning = false;

      function draw(a){{
        ctx.clearRect(0,0,cvs.width,cvs.height);
        const slice = 2 * Math.PI / n;
        for (let i = 0; i < n; i++){{
          const sa = a + i * slice;
          ctx.beginPath();
          ctx.moveTo(cx, cy);
          ctx.arc(cx, cy, R, sa, sa + slice);
          ctx.closePath();
          ctx.fillStyle = colors[i % colors.length];
          ctx.fill();
          ctx.lineWidth = 2; ctx.strokeStyle = '#0b0c10'; ctx.stroke();
          const ma = sa + slice / 2;
          const tx = cx + Math.cos(ma) * (R * 0.62);
          const ty = cy + Math.sin(ma) * (R * 0.62);
          ctx.save();
          ctx.translate(tx, ty);
          ctx.rotate(ma + (ma > Math.PI / 2 && ma < 3 * Math.PI / 2 ? Math.PI : 0));
          ctx.fillStyle = '#0b0c10'; ctx.font = 'bold 17px sans-serif'; ctx.textAlign = 'center';
          ctx.fillText(items[i], 0, 0);
          ctx.restore();
        }}
        ctx.beginPath();
        ctx.moveTo(cx, 16);
        ctx.lineTo(cx - 14, 46);
        ctx.lineTo(cx + 14, 46);
        ctx.closePath();
        ctx.fillStyle = '#ff4d4d'; ctx.fill();
        ctx.strokeStyle = '#0b0c10'; ctx.lineWidth = 2; ctx.stroke();
      }}

      function spin(){{
        if (spinning) return;
        spinning = true;
        res.style.display = 'none';
        const targetAngle = (-Math.PI / 2) - ((winner + 0.5) * (2 * Math.PI / n));
        const extraRotations = 5 * 2 * Math.PI;
        const dir = Math.random() > 0.5 ? 1 : -1;
        const total = dir * extraRotations + (targetAngle - angle);
        const duration = 3600;
        const start = performance.now();
        const startAngle = angle;
        function ease(t){ return t < 0.5 ? 8 * t * t * t * t : 1 - Math.pow(-2 * t + 2, 4) / 2; }
        function frame(now){{
          const t = Math.min((now - start) / duration, 1);
          angle = startAngle + total * ease(t);
          draw(angle);
          if (t < 1){{ requestAnimationFrame(frame); }}
          else{{
            spinning = false;
            res.textContent = items[winner];
            res.style.display = 'block';
          }}
        }}
        requestAnimationFrame(frame);
      }}
      draw(angle);
      window.spinWheel = spin;
    }})();
    </script>
    '''
    return tmpl.replace("{WHEEL_HEIGHT}", str(WHEEL_HEIGHT)).replace("{ITEMS_JSON}", items_json).replace("{WINNER}", str(winner))

# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
st.markdown(f'<div class="roletim-title">{APP_NAME}</div>', unsafe_allow_html=True)
st.markdown('<div class="roletim-sub">Roleta de sorteios \u2014 sem base de dados, apenas na mem\u00f3ria da sess\u00e3o.</div>', unsafe_allow_html=True)

# --- Add item row ---
col_txt, col_btn = st.columns([4, 1])
with col_txt:
    new_item = st.text_input("Adicionar item (m\u00e1x. 30 car.)", key="new_item",
                             placeholder="Digite um nome/t\u00edtulo...")
with col_btn:
    st.write("")
    upload = st.file_uploader("Inserir imagem", type=["png", "jpg", "jpeg", "webp"], key="uploader",
                              label_visibility="collapsed")

# progress indicator while decoding
if upload is not None and st.session_state.get("_decoding") is not True:
    st.session_state["_decoding"] = True
    st.rerun()

if st.session_state.get("_decoding"):
    up = st.session_state.get("_pending_upload")
    if up is None:
        up = upload
    with st.spinner("A descodificar a imagem..."):
        items, kind, warn = decode_uploaded_image(up)
    st.session_state["_decoding"] = False
    st.session_state["_pending_upload"] = None
    st.session_state["uploader"] = None
    if kind == "site":
        st.session_state["items"] = items
        st.session_state["mode"] = "list"
        st.session_state["img_warning"] = None
        st.session_state["img_warning_acked"] = False
        st.success("Lista carregada da imagem (fonte de verdade).")
    elif kind == "ocr":
        st.session_state["items"] = items
        st.session_state["mode"] = "list"
        st.session_state["img_warning"] = warn
        st.session_state["img_warning_acked"] = False
        st.warning("Lista extra\u00edda por OCR \u2014 confira antes de gerar.")
    else:
        st.error("N\u00e3o foi poss\u00edvel extrair itens \u00fateis da imagem. Tente outra imagem.")
    st.rerun()

# add from text input
if new_item:
    if add_item(new_item):
        st.session_state["new_item"] = ""
        st.rerun()

# --- OCR warning banner ---
if st.session_state["img_warning"] and not st.session_state["img_warning_acked"]:
    st.markdown('<div class="warn">\u26a0 ' + st.session_state["img_warning"] +
                " Pode confirmar/editando a lista abaixo. Clique para fechar.</div>",
                unsafe_allow_html=True)
    if st.button("Fechar aviso", key="ack_warn"):
        st.session_state["img_warning_acked"] = True
        st.rerun()

# --- Chips list ---
if st.session_state["items"]:
    st.markdown("**Itens:**")
    for i, it in enumerate(st.session_state["items"]):
        c1, c2, c3, c4 = st.columns([4, 0.5, 0.5, 0.5])
        with c1:
            st.markdown(f'<div class="chip" style="padding:0.2rem 0.8rem;"><b>{i + 1}.</b> {it}</div>', unsafe_allow_html=True)
        with c2:
            if st.button("\u00d7", key=f"del_{i}", help="Apagar"):
                remove_item(i)
                st.rerun()
        with c3:
            if st.button("\u2191", key=f"up_{i}"):
                move_item(i, "up"); st.rerun()
        with c4:
            if st.button("\u2193", key=f"down_{i}"):
                move_item(i, "down"); st.rerun()

    st.divider()
    b1, b2 = st.columns(2)
    with b1:
        if st.button("Gerar roleta", key="btn_wheel", use_container_width=True, type="primary"):
            st.session_state["mode"] = "wheel"
            st.session_state["winner_idx"] = random.randrange(len(st.session_state["items"]))
            st.session_state["winner"] = st.session_state["items"][st.session_state["winner_idx"]]
            st.rerun()
    with b2:
        if st.button("Gerar imagem", key="btn_img", use_container_width=True):
            st.session_state["mode"] = "image"
            st.rerun()
else:
    st.info("Adicione pelo menos um item para desbloquear a roleta e a gera\u00e7\u00e3o de imagem.")

# ============================ WHEEL ============================
if st.session_state["mode"] == "wheel" and st.session_state["items"]:
    st.markdown("### Roleta")
    st.components.v1.html(wheel_html(st.session_state["items"], st.session_state["winner_idx"]),
                          height=WHEEL_HEIGHT + 80, width=WHEEL_HEIGHT)
    col_r, col_rem = st.columns(2)
    with col_r:
        if st.button("Rodar outra vez", key="btn_spin_again"):
            st.session_state["winner_idx"] = random.randrange(len(st.session_state["items"]))
            st.session_state["winner"] = st.session_state["items"][st.session_state["winner_idx"]]
            rain(emoji="\U0001F3B6", font_size=30, falling_speed=5, animation_length=1)
            st.rerun()
    with col_rem:
        if st.button("Remover item", key="btn_remove_winner"):
            remove_item(st.session_state["winner_idx"])
            st.session_state["winner"] = None
            st.session_state["winner_idx"] = None
            st.session_state["mode"] = "list"
            st.rerun()
    st.markdown(f'<div class="result-big">Vencedor: {st.session_state["winner"]}</div>', unsafe_allow_html=True)

# ============================ IMAGE ============================
if st.session_state["mode"] == "image" and st.session_state["items"]:
    st.markdown("### Pr\u00e9-visualiza\u00e7\u00e3o da imagem")
    ec1, ec2, ec3, ec4 = st.columns(4)
    with ec1:
        st.session_state["edit_bg"] = st.selectbox("Fundo", list(BACKGROUNDS.keys()),
                                                   index=list(BACKGROUNDS.keys()).index(st.session_state["edit_bg"]))
    with ec2:
        st.session_state["edit_style"] = st.selectbox("Estilo", list(STYLES.keys()),
                                                      index=list(STYLES.keys()).index(st.session_state["edit_style"]))
    with ec3:
        font_names = [n for n, _ in FONTS]
        st.session_state["edit_font"] = st.selectbox("Tipo de letra", font_names,
                                                     index=font_names.index(st.session_state["edit_font"]))
    with ec4:
        st.session_state["edit_size"] = st.slider("Tamanho", 24, 80, st.session_state["edit_size"])

    fc1, fc2 = st.columns(2)
    with fc1:
        st.session_state["edit_fg"] = st.color_picker("Cor do texto", st.session_state["edit_fg"])
    with fc2:
        st.session_state["embed_data"] = st.checkbox("Embutir dados da lista", value=st.session_state["embed_data"],
                                                     help="Metadados discreto na PNG. Compress\u00e3o forte pode afetar a leitura.")

    if st.button("Gerar/atualizar pr\u00e9-visualiza\u00e7\u00e3o", key="btn_gen_img"):
        img, bts = generate_image(st.session_state["items"], st.session_state["edit_bg"],
                                  st.session_state["edit_style"], st.session_state["edit_fg"],
                                  st.session_state["edit_size"], st.session_state["embed_data"])
        st.session_state["gen_img"] = img
        st.session_state["gen_img_bytes"] = bts
        st.rerun()

    if st.session_state["gen_img_bytes"] is not None:
        st.image(st.session_state["gen_img_bytes"], caption="Pr\u00e9-visualiza\u00e7\u00e3o", use_container_width=True)
        st.download_button("Transferir imagem", data=st.session_state["gen_img_bytes"],
                           file_name="roletim.png", mime="image/png", key="btn_download")

    st.divider()
    if st.button("Voltar \u00e0 lista", key="btn_back_list"):
        st.session_state["mode"] = "list"
        st.rerun()

st.markdown('<div class="roletim-sub">Estado apenas em st.session_state. Ao recarregar, a lista \u00e9 resetada.</div>', unsafe_allow_html=True)
