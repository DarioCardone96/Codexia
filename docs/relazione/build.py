"""Builds the report: relazione-bozza.md -> relazione-bozza.html (cover, table of contents, figures).

Usage:  pip install markdown
        python docs/relazione/build.py
Then print the HTML to PDF from the browser, or with Edge/Chrome:
        msedge --headless --no-pdf-header-footer --print-to-pdf=relazione-bozza.pdf relazione-bozza.html

Markers in the Markdown file:
  {{FIGURA:name|caption}}        a diagram drawn by this script (see FIGURES)
  {{CODICE:path:first-last}}     lines of a source file, so code excerpts never go out of date
"""

import html
import re
from pathlib import Path

import markdown

HERE = Path(__file__).parent
ROOT = HERE.parent.parent

INK, LINE = "#1f2433", "#5b6478"
BLUE, GREEN, YELLOW, RED, GREY, VIOLET = "#dbe7fb", "#dff3e1", "#fdf1c7", "#fde0de", "#eef0f4", "#e9e1fa"


# ---------------------------------------------------------------- drawing helpers

def box(x, y, w, h, title, sub="", fill=GREY, dashed=False, bold=True):
    dash = ' stroke-dasharray="6 4"' if dashed else ""
    lines = [title] + ([sub] if isinstance(sub, str) and sub else list(sub or []))
    start = y + h / 2 - (len(lines) - 1) * 8
    text = ""
    for index, line in enumerate(lines):
        weight = "600" if index == 0 and bold else "400"
        size = 13 if index == 0 else 11
        text += f'<text x="{x + w / 2}" y="{start + index * 16 + 4}" text-anchor="middle" font-size="{size}" font-weight="{weight}">{html.escape(line)}</text>'
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{LINE}" stroke-width="1.4"{dash}/>{text}'


def arrow(x1, y1, x2, y2, label="", dashed=False, dy=-6):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    out = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="1.4" marker-end="url(#tip)"{dash}/>'
    if label:
        out += f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 + dy}" text-anchor="middle" font-size="10.5" fill="{LINE}">{html.escape(label)}</text>'
    return out


def curve(x1, y1, x2, y2, bend, label):
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + bend
    return (
        f'<path d="M {x1} {y1} Q {mx} {my + bend} {x2} {y2}" fill="none" stroke="{LINE}" stroke-width="1.4" marker-end="url(#tip)"/>'
        f'<text x="{mx}" y="{my + (14 if bend > 0 else -6)}" text-anchor="middle" font-size="10.5" fill="{LINE}">{html.escape(label)}</text>'
    )


def svg(width, height, body):
    return (
        f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, Arial, sans-serif" fill="{INK}">'
        f'<defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{LINE}"/></marker></defs>{body}</svg>'
    )


# ---------------------------------------------------------------- figures

def figure_containers():
    body = (
        box(20, 60, 130, 54, "Studente", "impara a programmare")
        + box(20, 170, 130, 54, "Docente", "segue i progressi")
        + box(220, 105, 170, 74, "Frontend", ["React + TypeScript", "servito da nginx"], BLUE)
        + box(470, 105, 190, 74, "Backend", ["FastAPI", "monolite modulare"], BLUE)
        + box(740, 20, 150, 60, "PostgreSQL", "sessioni, sfide, registro", GREY)
        + box(740, 112, 150, 62, "Sandbox", ["container effimero", "senza rete"], RED, dashed=True)
        + box(740, 206, 150, 60, "Modello LLM", "Ollama (locale)", YELLOW)
        + arrow(150, 87, 220, 128, "browser")
        + arrow(150, 197, 220, 158, "browser", dy=14)
        + arrow(390, 142, 470, 142, "HTTP / JSON")
        + arrow(660, 125, 740, 55, "SQL")
        + arrow(660, 142, 740, 142, "codice + test")
        + arrow(660, 160, 740, 232, "prompt", dy=14)
        + f'<text x="20" y="290" font-size="10.5" fill="{LINE}">Tutti i container sono avviati con Docker Compose. La sandbox è l\'unico senza accesso alla rete.</text>'
    )
    return svg(910, 300, body)


def figure_components():
    right = [
        (box(450, 20, 200, 44, "Game Master", fill=VIOLET), 42),
        (box(450, 70, 200, 44, "Challenge Designer", fill=VIOLET), 92),
        (box(450, 120, 200, 44, "Evaluator", fill=VIOLET), 142),
        (box(450, 180, 200, 66, "Catena di guardrail", ["schema → curriculum →", "sicurezza → didattica"], GREEN), 213),
        (box(450, 256, 200, 44, "Contenuti di riserva", "scritti a mano"), 278),
        (box(450, 316, 200, 44, "Client della sandbox"), 338),
        (box(450, 376, 200, 44, "Repository + Unit of Work"), 398),
    ]
    body = (
        f'<rect x="10" y="6" width="655" height="500" rx="10" fill="none" stroke="{LINE}" stroke-dasharray="6 4"/>'
        f'<text x="22" y="24" font-size="11" fill="{LINE}">Backend (monolite modulare)</text>'
        + box(30, 190, 120, 60, "Livello API", "REST + Pydantic")
        + box(210, 180, 170, 80, "Orchestratore", ["unico proprietario", "dello stato"], BLUE)
        + box(210, 330, 170, 46, "Publisher di eventi")
        + box(210, 420, 170, 60, "Osservatori", ["audit · metriche · progressi"])
        + box(720, 62, 170, 60, "Adapter LLM", ["Ollama · finto · resilienza"], YELLOW)
        + box(720, 316, 170, 44, "Sandbox", "container isolato", RED, dashed=True)
        + box(720, 376, 170, 44, "PostgreSQL")
        + arrow(150, 220, 210, 220)
        + "".join(text for text, _ in right)
        + "".join(arrow(380, 220, 450, y) for _, y in right)
        + arrow(650, 42, 720, 80) + arrow(650, 92, 720, 92) + arrow(650, 142, 720, 104)
        + arrow(650, 338, 720, 338) + arrow(650, 398, 720, 398)
        + arrow(295, 260, 295, 330, "pubblica dopo ogni transizione", dy=0)
        + arrow(295, 376, 295, 420, dashed=True)
    )
    return svg(910, 515, body)


def figure_states():
    y, w, h = 110, 150, 46
    xs = [20, 200, 380, 560, 740]
    names = ["AwaitingChallenge", "AwaitingSubmission", "EvaluationInProgress", "ShowingFeedback", "Completed"]
    labels = ["challenge_ready", "submit", "evaluated", "finish"]
    body = "".join(box(x, y, w, h, name, fill=BLUE if index < 4 else GREEN, bold=False) for index, (x, name) in enumerate(zip(xs, names)))
    body += "".join(arrow(xs[i] + w, y + h / 2, xs[i + 1], y + h / 2) for i in range(4))
    body += "".join(
        f'<text x="{xs[i] + w + 15}" y="{y - 8}" text-anchor="middle" font-size="10.5" fill="{LINE}">{labels[i]}</text>' for i in range(4)
    )
    body += curve(xs[2] + w / 2, y + h, xs[1] + w / 2 + 20, y + h, 30, "evaluation_failed")
    body += curve(xs[3] + w / 2, y + h, xs[1] + w / 2 - 20, y + h, 62, "retry")
    body += curve(xs[3] + w / 2, y, xs[0] + w / 2, y, -52, "new_challenge")
    return svg(910, 290, body)


FIGURES = {"container": figure_containers, "componenti": figure_components, "stati": figure_states}


# ---------------------------------------------------------------- build

CSS = """
@page { size: A4; margin: 22mm 20mm 20mm; @bottom-center { content: counter(page); font: 9pt 'Segoe UI', Arial, sans-serif; color: #5b6478; } }
@page :first { @bottom-center { content: none; } }
* { box-sizing: border-box; }
body { font: 10.5pt/1.5 'Segoe UI', Arial, sans-serif; color: #1f2433; max-width: 170mm; margin: 0 auto; }
h1, h2, h3 { color: #1c3f8f; line-height: 1.25; break-after: avoid; }
h2 { font-size: 17pt; margin-top: 0; padding-bottom: 3pt; border-bottom: 2px solid #1c3f8f; break-before: page; }
h3 { font-size: 12.5pt; margin: 14pt 0 4pt; }
p { margin: 0 0 7pt; text-align: justify; }
ul, ol { margin: 0 0 7pt; padding-left: 16pt; }
table { width: 100%; border-collapse: collapse; margin: 6pt 0 10pt; font-size: 9.5pt; }
tr { break-inside: avoid; }
th, td { border: 1px solid #c5cad6; padding: 4pt 6pt; text-align: left; vertical-align: top; }
th { background: #e8ecf6; }
code { font: 9pt Consolas, monospace; background: #eef0f4; padding: 0 2pt; border-radius: 2pt; }
pre { background: #f4f5f8; border: 1px solid #d5d9e2; border-radius: 4pt; padding: 7pt 9pt; break-inside: avoid; white-space: pre; overflow: hidden; }
pre code { background: none; padding: 0; font-size: 7pt; }
blockquote { margin: 8pt 0; padding: 7pt 11pt; background: #eef4fd; border-left: 4px solid #1c3f8f; border-radius: 0 4pt 4pt 0; }
blockquote p { margin: 0; text-align: left; }
mark { background: #fff0a8; padding: 0 2pt; }
figure { margin: 10pt 0 12pt; break-inside: avoid; text-align: center; }
figure svg { width: 100%; height: auto; }
figcaption { font-size: 9.5pt; font-style: italic; color: #444b5c; margin-top: 4pt; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: center; text-align: center; break-after: page; }
.cover h1 { font-size: 34pt; margin: 0; }
.cover .subtitle { font-size: 15pt; color: #444b5c; margin: 6pt 0 30pt; }
.cover p { text-align: center; margin: 2pt 0; }
.cover .draft { display: inline-block; margin: 26pt auto 0; padding: 4pt 12pt; border: 1.5px solid #b3261e; color: #b3261e; font-weight: 600; border-radius: 4pt; }
.toc { break-after: page; }
.toc h2 { break-before: auto; }
.toc ul { list-style: none; padding-left: 0; }
.toc ul ul { padding-left: 14pt; font-size: 9.8pt; }
.toc a { color: inherit; text-decoration: none; }
.toc li { margin: 2.5pt 0; }
.refs p { text-align: left; margin: 0 0 4pt; padding-left: 20pt; text-indent: -20pt; font-size: 9.8pt; }
"""

COVER = """
<section class="cover">
  <h1>Codexia</h1>
  <p class="subtitle">Un serious game guidato da agenti AI per imparare a programmare</p>
  <p><strong>Relazione finale</strong></p>
  <p>Proposta 6 – Agentic Game Master for Adaptive Serious Games</p>
  <p>Software Architecture and Pattern Design – A.A. 2026/2027</p>
  <p>Politecnico di Bari, DEI – Prof.ssa Marina Mongiello</p>
  <p style="margin-top:18pt"><strong>Gruppo Extra</strong></p>
  <p>Dario Cardone (portavoce) · Gabriele De Luca · Angelo Giovinazzo · Tomas Colacicco</p>
  <p style="margin-top:18pt">Repository: https://github.com/DarioCardone96/Codexia</p>
  <p><span class="draft">BOZZA in italiano – la versione da consegnare sarà in inglese</span></p>
</section>
"""


def build() -> Path:
    text = (HERE / "relazione-bozza.md").read_text(encoding="utf-8")
    text = text.split("\n---\n", 1)[1]  # the header block of the Markdown file becomes the cover page

    counter = iter(range(1, 100))

    def figure(match: re.Match) -> str:
        name, caption = match.group(1), match.group(2)
        return f'\n<figure>{FIGURES[name]()}<figcaption>Figura {next(counter)} – {html.escape(caption)}</figcaption></figure>\n'

    def code(match: re.Match) -> str:
        path, first, last = match.group(1), int(match.group(2)), int(match.group(3))
        lines = (ROOT / path).read_text(encoding="utf-8").splitlines()[first - 1:last]
        return f'\n<pre><code>{html.escape(chr(10).join(lines))}</code></pre>\n'

    text = re.sub(r"\{\{FIGURA:(\w+)\|([^}]+)\}\}", figure, text)
    text = re.sub(r"\{\{CODICE:([^:}]+):(\d+)-(\d+)\}\}", code, text)

    converter = markdown.Markdown(extensions=["tables", "toc", "md_in_html"], extension_configs={"toc": {"toc_depth": "2-3"}})
    body = converter.convert(text)
    body = re.sub(r"\[DA COMPLETARE[^\]]*\]", lambda m: f"<mark>{m.group(0)}</mark>", body)

    page = (
        '<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><title>Codexia – Relazione finale (bozza)</title>'
        f"<style>{CSS}</style></head><body>{COVER}"
        f'<nav class="toc"><h2>Indice</h2>{converter.toc}</nav>{body}</body></html>'
    )
    out = HERE / "relazione-bozza.html"
    out.write_text(page, encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    print(build())
