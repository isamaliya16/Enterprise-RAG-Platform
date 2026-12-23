"""Redraw the README pictures in docs/assets/. Run: python docs/make_assets.py"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).parent / "assets"
OUT.mkdir(exist_ok=True)

FONT = "Segoe UI, Helvetica, Arial, sans-serif"
NAVY, BLUE, GREEN, PURPLE, AMBER = "#0F172A", "#4F8FD9", "#2E9E6B", "#8E75B2", "#D98E04"
INK, MUTED, CARD, LINE = "#E2E8F0", "#94A3B8", "#1E293B", "#334155"


def svg(w, h, body, defs=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'font-family="{FONT}"><defs>{defs}</defs>{body}</svg>'
    )


def text(x, y, s, size=14, fill=INK, weight="400", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{escape(s)}</text>')


def lines(x, y, rows, size=13, fill=MUTED, gap=18, anchor="start"):
    return "".join(text(x, y + i * gap, r, size, fill, anchor=anchor) for i, r in enumerate(rows))


def box(x, y, w, h, stroke=LINE, fill=CARD, r=12, sw=1.5):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>')


ARROW = ('<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
         'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#64748B"/></marker>')


def arrow(x1, y1, x2, y2):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#64748B" stroke-width="2" '
            f'marker-end="url(#a)"/>')


def title_bar():
    defs = (f'<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{NAVY}"/>'
            f'<stop offset="1" stop-color="#1E3A5F"/></linearGradient>'
            '<style>.p{animation:p 2.4s ease-in-out infinite}@keyframes p{0%,100%{opacity:.35}50%{opacity:1}}</style>')
    body = (
        '<rect width="1200" height="170" rx="16" fill="url(#g)"/>'
        f'<circle class="p" cx="60" cy="52" r="7" fill="{GREEN}"/>'
        + text(78, 58, "ENTERPRISE AI KNOWLEDGE INTELLIGENCE PLATFORM", 14, MUTED, "600")
        + text(50, 106, "Enterprise RAG Platform", 44, "#FFFFFF", "700")
        + text(50, 140, "Ask your documents. Get grounded answers. Stay inside your permissions.", 18, INK)
        + f'<rect x="900" y="40" width="250" height="90" rx="12" fill="none" stroke="{BLUE}" stroke-opacity=".5"/>'
        + text(1025, 78, "Upload  ·  Retrieve  ·  Answer", 15, INK, "600", "middle")
        + text(1025, 104, "FastAPI · Qdrant · LangGraph", 13, MUTED, anchor="middle")
    )
    return svg(1200, 170, body, defs)


def stat_cards():
    data = [("12", "roadmap phases", BLUE), ("5", "document formats", GREEN),
            ("8", "permissions across 3 roles", PURPLE), ("384", "embedding dimensions", AMBER)]
    body = ""
    for i, (num, label, colour) in enumerate(data):
        x = 20 + i * 290
        body += box(x, 10, 270, 110, colour, CARD, 14, 2)
        body += text(x + 135, 70, num, 42, colour, "700", "middle")
        body += text(x + 135, 98, label, 14, MUTED, anchor="middle")
    return svg(1200, 130, body)


def divider():
    defs = (f'<linearGradient id="d" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1200" y2="0"><stop offset="0" stop-color="{BLUE}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{BLUE}"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></linearGradient>'
            '<style>.dots{animation:m 3s linear infinite}@keyframes m{to{stroke-dashoffset:-24}}</style>')
    body = ('<line class="dots" x1="0" y1="6" x2="1200" y2="6" stroke="url(#d)" stroke-width="3" '
            'stroke-linecap="round" stroke-dasharray="0.1 12"/>')
    return svg(1200, 12, body, defs)


def architecture():
    b = ""
    b += box(20, 250, 170, 100, BLUE) + text(105, 290, "Browser", 17, "#FFF", "700", "middle")
    b += lines(105, 314, ["React 19 + Vite"], anchor="middle")
    b += box(225, 250, 170, 100, BLUE) + text(310, 290, "nginx", 17, "#FFF", "700", "middle")
    b += lines(310, 314, ["serves the UI,", "proxies /api"], 12, anchor="middle", gap=16)
    b += arrow(190, 300, 225, 300) + arrow(395, 300, 440, 300)
    b += box(440, 30, 340, 500, GREEN, "#14261F", 16, 2.5)
    b += text(610, 62, "FastAPI backend", 18, "#FFF", "700", "middle")
    inner = [("Auth and access control", "JWT · Argon2id · roles · permissions"),
             ("Documents API", "upload · list · delete (staged)"),
             ("Chat API (LangGraph)", "route · corrective RAG · memory"),
             ("Admin and audit", "users · departments · roles · logs")]
    for i, (t, s) in enumerate(inner):
        y = 85 + i * 108
        b += box(465, y, 290, 90, LINE) + text(610, y + 35, t, 15, "#FFF", "600", "middle")
        b += text(610, y + 60, s, 12, MUTED, anchor="middle")
    right = [("PostgreSQL", "users · roles · permissions · audit logs", PURPLE),
             ("Qdrant", "384-d vectors + department / access payload", AMBER),
             ("Ollama (local LLM)", "rewrite · classify · grade · answer", BLUE),
             ("Local storage", "original files · processed JSON · SQLite memory", GREEN)]
    for i, (t, s, c) in enumerate(right):
        y = 40 + i * 128
        b += box(900, y, 280, 100, c) + text(1040, y + 40, t, 16, "#FFF", "700", "middle")
        b += text(1040, y + 66, s, 11, MUTED, anchor="middle")
        b += arrow(780, y + 50, 900, y + 50)
    return svg(1200, 560, b, ARROW)


def query_flow():
    steps = [("1  Rewrite", ["Follow-up becomes a", "standalone question"], BLUE),
             ("2  Classify", ["document_search,", "general_query or unsupported"], PURPLE),
             ("3  Retrieve", ["Vector + BM25 fused by RRF,", "filtered by department"], GREEN),
             ("4  Grade", ["LLM marks each chunk", "RELEVANT or IRRELEVANT"], AMBER),
             ("5  Answer", ["Grounded answer, or retry", "once, then safe fallback"], BLUE)]
    b = ""
    for i, (t, rows, c) in enumerate(steps):
        x = 20 + i * 235
        b += box(x, 30, 200, 130, c, CARD, 14, 2) + text(x + 100, 68, t, 17, "#FFF", "700", "middle")
        b += lines(x + 100, 100, rows, 12, anchor="middle", gap=19)
        if i < 4:
            b += arrow(x + 200, 95, x + 235, 95)
    b += text(600, 200, "Grading finds nothing relevant on attempt 1 → the query is rewritten and retrieval runs once more", 13, MUTED, anchor="middle")
    return svg(1200, 220, b, ARROW)


def journey():
    phases = ["Environment and foundation", "Document ingestion", "Chunking and embeddings", "Vector database",
              "Basic RAG", "Advanced RAG", "Agentic RAG", "PostgreSQL and authentication",
              "Enterprise security", "React frontend", "Testing and evaluation", "Docker and deployment"]
    cols = [BLUE, GREEN, PURPLE, AMBER]
    b = ""
    for i, name in enumerate(phases):
        x, y = 20 + (i % 6) * 195, 20 + (i // 6) * 130
        c = cols[(i // 3) % 4]
        b += box(x, y, 175, 105, c, CARD, 14, 2)
        b += text(x + 87, y + 38, f"{i + 1:02d}", 24, c, "700", "middle")
        words, row1, row2 = name.split(), "", ""
        for w in words:
            if len(row1 + " " + w) <= 20 and not row2:
                row1 = (row1 + " " + w).strip()
            else:
                row2 = (row2 + " " + w).strip()
        b += lines(x + 87, y + 64, [r for r in (row1, row2) if r], 13, INK, 17, "middle")
    return svg(1200, 280, b)


for name, fn in [("title_bar", title_bar), ("stat_cards", stat_cards), ("divider", divider),
                 ("architecture", architecture), ("query_flow", query_flow), ("journey", journey)]:
    (OUT / f"{name}.svg").write_text(fn(), encoding="utf-8")
    print("wrote", f"{name}.svg")
