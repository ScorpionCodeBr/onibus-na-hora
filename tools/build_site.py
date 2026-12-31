#!/usr/bin/env python3
"""Build the trilingual GitHub Pages site from the Markdown sources.

Reads docs/design.<lang>.md + MANIFESTO.<lang>.md and writes
pt/index.html, en/index.html, es/index.html with a shared stylesheet.
Minimal, dependency-free Markdown converter (headings, paragraphs, lists,
tables, code blocks, blockquotes, bold/italic/links) — sufficient for the
controlled sources in this repository.
"""

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

LANGS = {
    "pt": dict(
        folder="pt", html_lang="pt-BR", paper="docs/design.pt-BR.md",
        manifesto="MANIFESTO.pt-BR.md",
        title="Ônibus na Hora — Kit Municipal de GTFS",
        subtitle="Da planilha da prefeitura ao GTFS válido, com validador em linguagem simples e aplicativo de horários offline",
        open_note=("As ideias, a arquitetura e os métodos aqui publicados são abertos: "
                   "<strong>qualquer país, governo, órgão público ou regulador, instituição ou empresa pode "
                   "aplicá-los e implementá-los — no todo ou em parte, no que couber à sua competência e ao seu "
                   "ordenamento jurídico — adaptando-os à sua realidade, sem necessidade de autorização.</strong>"),
        paper_label="Nota Técnica — O Problema, a Lei 15.432/2026 e o Kit",
        footer="Ônibus na Hora · Código aberto sob AGPLv3 · Horário publicado é respeito ao passageiro.",
    ),
    "en": dict(
        folder="en", html_lang="en", paper="docs/design.md",
        manifesto="MANIFESTO.md",
        title="Ônibus na Hora — Municipal GTFS Kit",
        subtitle="From the city hall spreadsheet to a valid GTFS feed, with a plain-language validator and an offline timetable app",
        open_note=("The ideas, architecture and methods published here are open: "
                   "<strong>any country, government, public body or regulator, institution or company may apply "
                   "and implement them — in whole or in part, as applicable to its competence and legal order — "
                   "adapting them to its own reality, without any need for authorization.</strong>"),
        paper_label="Technical Note — The Problem, Law 15,432/2026 and the Kit",
        footer="Ônibus na Hora · Open source under AGPLv3 · A published timetable is respect for the passenger.",
    ),
    "es": dict(
        folder="es", html_lang="es", paper="docs/design.es.md",
        manifesto="MANIFESTO.es.md",
        title="Ônibus na Hora — Kit Municipal de GTFS",
        subtitle="De la planilla del municipio al GTFS válido, con validador en lenguaje simple y aplicación de horarios sin conexión",
        open_note=("Las ideas, la arquitectura y los métodos aquí publicados son abiertos: "
                   "<strong>cualquier país, gobierno, órgano público o regulador, institución o empresa puede "
                   "aplicarlos e implementarlos — en todo o en parte, en lo que corresponda a su competencia y a "
                   "su ordenamiento jurídico — adaptándolos a su realidad, sin necesidad de autorización.</strong>"),
        paper_label="Nota Técnica — El Problema, la Ley 15.432/2026 y el Kit",
        footer="Ônibus na Hora · Código abierto bajo AGPLv3 · Horario publicado es respeto al pasajero.",
    ),
}


def inline(text):
    text = html.escape(text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


def md_to_html(md):
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            block = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i]); i += 1
            i += 1
            out.append("<pre>" + html.escape("\n".join(block)) + "</pre>")
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            header = [c.strip() for c in line.strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            thead = "".join(f"<th>{inline(c)}</th>" for c in header)
            tbody = "".join(
                "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f"<table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table>")
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            level = len(m.group(1))
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            i += 1
            continue
        if line.strip() == "---":
            out.append("<hr>"); i += 1; continue
        if line.startswith("> "):
            out.append(f"<blockquote><p>{inline(line[2:])}</p></blockquote>"); i += 1; continue
        if re.match(r"^\s*([-*]|\d+\.)\s+", line):
            ordered = bool(re.match(r"^\s*\d+\.\s+", line))
            items = []
            while i < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i])); i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        if line.strip():
            para = [line]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(
                    r"^(#{1,4}\s|[-*]\s|\d+\.\s|>|\||```)", lines[i]):
                para.append(lines[i]); i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>")
            continue
        i += 1
    return "\n".join(out)


TEMPLATE = """<!DOCTYPE html>
<html lang="{html_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{subtitle}">
<link rel="stylesheet" href="../assets/style.css">
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <div class="brand">ÔNIBUS NA HORA</div>
    <nav class="lang-switch" aria-label="Language">
      <a href="../pt/"{a_pt}>Português</a>
      <a href="../en/"{a_en}>English</a>
      <a href="../es/"{a_es}>Español</a>
    </nav>
  </div>
</header>
<section class="hero">
  <div class="hero-inner">
    <h1>{title}</h1>
    <p class="subtitle">{subtitle}</p>
    <div class="open-note"><p>{open_note}</p></div>
  </div>
</section>
<main>
{body}
</main>
<footer><div class="footer-inner"><span>{footer}</span><span>AGPLv3</span></div></footer>
</body>
</html>
"""


def build():
    import sys, tempfile
    sys.path.insert(0, str(ROOT / "src"))
    from onibus_na_hora.convert import convert
    from onibus_na_hora.timetable import generate_app
    feed = Path(tempfile.mkdtemp()) / "gtfs.zip"
    convert(ROOT / "examples" / "cidade-ficticia", feed,
            publisher_name="Vale do Rio Claro (cidade ficticia)")
    demo_labels = {"pt": "Demonstração ao vivo — horários da cidade fictícia de Vale do Rio Claro",
                   "en": "Live demo — timetables of the fictional city of Vale do Rio Claro",
                   "es": "Demostración en vivo — horarios de la ciudad ficticia de Vale do Rio Claro"}
    for key, cfg in LANGS.items():
        generate_app(feed, ROOT / cfg["folder"] / "demo.html", lang=key)
        paper = (ROOT / cfg["paper"]).read_text(encoding="utf-8")
        manifesto = (ROOT / cfg["manifesto"]).read_text(encoding="utf-8")
        # Drop the paper's own H1 block (the hero carries the title) and the
        # trailing "Part II" pointer section, then append the full manifesto.
        paper_body = paper.split("\n", 6)[-1] if paper.startswith("# ") else paper
        marker = "\n---\n\n# Part"
        if marker in paper_body:
            paper_body = paper_body.split(marker)[0]
        marker_pt = "\n---\n\n# Parte"
        if marker_pt in paper_body:
            paper_body = paper_body.split(marker_pt)[0]
        body = f"<p><strong>{demo_labels[key]}</strong>: <a href=\"demo.html\">demo.html</a></p>\n"
        body += f"<p><strong>{cfg['paper_label']}</strong></p>\n" + md_to_html(paper_body)
        body += "\n<hr>\n" + md_to_html(manifesto)
        page = TEMPLATE.format(
            html_lang=cfg["html_lang"], title=cfg["title"], subtitle=cfg["subtitle"],
            open_note=cfg["open_note"], body=body, footer=cfg["footer"],
            a_pt=' class="active"' if key == "pt" else "",
            a_en=' class="active"' if key == "en" else "",
            a_es=' class="active"' if key == "es" else "",
        )
        dest = ROOT / cfg["folder"] / "index.html"
        dest.write_text(page, encoding="utf-8")
        print(f"built {dest.relative_to(ROOT)} ({len(page)} bytes)")
    root_index = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>ÔNIBUS NA HORA</title>
<meta http-equiv="refresh" content="0; url=pt/">
<link rel="canonical" href="pt/">
</head>
<body>
<p><a href="pt/">Português</a> &middot; <a href="en/">English</a> &middot; <a href="es/">Español</a></p>
</body>
</html>
"""
    (ROOT / "index.html").write_text(root_index, encoding="utf-8")
    print("built index.html (redirect to pt/)")


if __name__ == "__main__":
    build()
