"""PDF export service — render proposal Markdown to a professional PDF."""

import io
import re
from datetime import date

from markdown import markdown
from xhtml2pdf import pisa


def _normalize_markdown(md: str) -> str:
    """Expand AI-generated markdown where list items are on the same line as headings.

    Converts: '## Objectives - item1 - item2 - item3'
    Into:     '## Objectives\n\n- item1\n- item2\n- item3'
    """
    result: list[str] = []
    for line in md.splitlines():
        heading_match = re.match(r'^(#{1,4})\s+(.+)$', line.strip())
        if heading_match:
            hashes = heading_match.group(1)
            after = heading_match.group(2)
            # Split on ' - ' (space-dash-space) to detect inline list items
            parts = after.split(" - ")
            # Only expand when there are 2+ list items after the heading title
            if len(parts) >= 3:
                heading_text = parts[0].strip()
                items = [p.strip() for p in parts[1:] if p.strip()]
                result.append(f"{hashes} {heading_text}")
                result.append("")
                for item in items:
                    result.append(f"- {item}")
                result.append("")
                continue
        result.append(line)
    return "\n".join(result)


def proposal_to_pdf(title: str, content_markdown: str) -> bytes:
    """Convert a Markdown proposal into a professional, selectable PDF."""
    # Normalize any inline-list formatting from the AI before parsing
    normalized = _normalize_markdown(content_markdown)

    # Strip the leading h1 — rendered as part of the cover page instead
    body_md = "\n".join(
        line for line in normalized.splitlines()
        if not line.strip().startswith("# ")
    ).strip()

    # Only use extensions that xhtml2pdf handles well; nl2br breaks list items
    html_body = markdown(body_md, extensions=["tables", "fenced_code"])

    today = date.today().strftime("%B %d, %Y")
    year  = date.today().year

    full_html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>

  /* ── Page margins ── */
  @page {{
    margin-top: 2cm;
    margin-bottom: 2.8cm;
    margin-left: 2.5cm;
    margin-right: 2.5cm;
  }}

  /* ── Base ── */
  body {{
    font-family: Arial, sans-serif;
    font-size: 11pt;
    line-height: 1.7;
    color: #1f2937;
    margin: 0;
    padding: 0;
  }}

  /* ─────────────── COVER PAGE ─────────────── */
  .cover {{
    page-break-after: always;
    text-align: center;
    padding-top: 100pt;
  }}
  .accent-bar {{
    width: 56pt;
    height: 5pt;
    background-color: #1e3a5f;
    margin: 0 auto 22pt auto;
  }}
  .cover-title {{
    font-size: 24pt;
    font-weight: bold;
    color: #1e3a5f;
    margin: 0 0 10pt 0;
    line-height: 1.3;
  }}
  .cover-subtitle {{
    font-size: 13pt;
    color: #6b7280;
    margin: 0 0 44pt 0;
  }}
  .cover-meta {{
    width: 68%;
    margin: 0 auto;
    border-collapse: collapse;
    font-size: 10.5pt;
  }}
  .cover-meta td {{
    padding: 5pt 10pt;
    color: #374151;
    border: none;
  }}
  .cover-meta .label {{
    font-weight: bold;
    color: #1e3a5f;
    text-align: right;
    width: 42%;
  }}
  .cover-meta .value {{
    text-align: left;
  }}
  .cover-divider {{
    width: 80%;
    margin: 36pt auto 0 auto;
    border: none;
    border-top: 1pt solid #d1d5db;
  }}
  .cover-conf {{
    font-size: 9pt;
    color: #9ca3af;
    margin-top: 10pt;
  }}

  /* ─────────────── BODY HEADINGS ─────────────── */
  h2 {{
    font-size: 14pt;
    font-weight: bold;
    color: #1e3a5f;
    border-bottom: 2pt solid #1e3a5f;
    padding-bottom: 3pt;
    margin-top: 26pt;
    margin-bottom: 8pt;
  }}
  h3 {{
    font-size: 12pt;
    font-weight: bold;
    color: #2c5282;
    margin-top: 16pt;
    margin-bottom: 5pt;
  }}
  h4 {{
    font-size: 11pt;
    font-weight: bold;
    color: #374151;
    margin-top: 10pt;
    margin-bottom: 4pt;
  }}

  /* ─────────────── BODY ELEMENTS ─────────────── */
  p {{
    margin: 0 0 9pt 0;
  }}
  ul {{
    margin: 4pt 0 10pt 0;
    padding-left: 18pt;
  }}
  ol {{
    margin: 4pt 0 10pt 0;
    padding-left: 18pt;
  }}
  li {{
    margin-bottom: 4pt;
    line-height: 1.65;
  }}
  strong {{
    font-weight: bold;
    color: #111827;
  }}
  em {{
    font-style: italic;
  }}
  a {{
    color: #1d4ed8;
    text-decoration: underline;
  }}
  hr {{
    border: none;
    border-top: 1pt solid #e5e7eb;
    margin: 18pt 0;
  }}

  /* ─────────────── CODE ─────────────── */
  code {{
    font-family: "Courier New", monospace;
    font-size: 9.5pt;
    background-color: #f3f4f6;
    padding: 1pt 3pt;
    color: #1f2937;
  }}
  pre {{
    background-color: #f3f4f6;
    padding: 10pt 14pt;
    margin: 8pt 0 14pt 0;
    font-size: 9.5pt;
  }}
  pre code {{
    background-color: transparent;
    padding: 0;
  }}

  /* ─────────────── TABLES ─────────────── */
  table {{
    border-collapse: collapse;
    width: 100%;
    margin: 10pt 0 16pt 0;
    font-size: 10.5pt;
  }}
  th {{
    background-color: #1e3a5f;
    color: #ffffff;
    font-weight: bold;
    text-align: left;
    padding: 7pt 10pt;
    border: 1pt solid #1e3a5f;
  }}
  td {{
    padding: 6pt 10pt;
    border: 1pt solid #d1d5db;
    vertical-align: top;
    color: #1f2937;
  }}

  /* ─────────────── BLOCKQUOTE ─────────────── */
  blockquote {{
    margin: 8pt 0 12pt 0;
    padding: 8pt 14pt;
    background-color: #eff6ff;
    border: 1pt solid #bfdbfe;
    color: #1e40af;
  }}

  /* ─────────────── PAGE FOOTER ─────────────── */
  .page-footer {{
    margin-top: 36pt;
    padding-top: 10pt;
    border-top: 1pt solid #e5e7eb;
    font-size: 9pt;
    color: #9ca3af;
    text-align: center;
  }}

</style>
</head>
<body>

<!-- ═══════════ COVER PAGE ═══════════ -->
<div class="cover">
  <div class="accent-bar"></div>
  <p class="cover-title">{title}</p>
  <p class="cover-subtitle">Project Proposal</p>
  <table class="cover-meta">
    <tr>
      <td class="label">Prepared by</td>
      <td class="value">AI Proposal Generator</td>
    </tr>
    <tr>
      <td class="label">Date</td>
      <td class="value">{today}</td>
    </tr>
    <tr>
      <td class="label">Document Status</td>
      <td class="value">Confidential Draft</td>
    </tr>
  </table>
  <hr class="cover-divider"/>
  <p class="cover-conf">Confidential — prepared exclusively for the intended recipient</p>
</div>

<!-- ═══════════ BODY ═══════════ -->
{html_body}

<!-- ═══════════ FOOTER ═══════════ -->
<div class="page-footer">
  This document is confidential and prepared exclusively for the intended recipient.
  &copy; {year} AI Proposal Generator. All rights reserved.
  &nbsp;&nbsp;|&nbsp;&nbsp;Page <pdf:pagenumber/> of <pdf:pagecount/>
</div>

</body>
</html>"""

    buf = io.BytesIO()
    pisa.CreatePDF(full_html, dest=buf, encoding="utf-8")
    return buf.getvalue()
