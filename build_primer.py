#!/usr/bin/env python3
"""Build the chaptered primer microsite for www.bepresearch.com.

Reads the canonical (edited) primer HTML in src/, splits the FREE part
(everything before <!-- PAYWALL -->) into per-chapter pages wrapped in the
BEP house style, swaps chart placeholders for the rendered PNGs, deep-links
each stack layer into the interactive map, and offers the full PDF for
download. The gated Part Three (basket + bears) is NOT published here; the
last chapter ends with a card pointing to the paid Substack post.

Usage:  python3 build_primer.py
Output: public/primer/  (index + one dir per chapter) and public/primer/assets/
"""
from __future__ import annotations
import re, shutil
from pathlib import Path
from bs4 import BeautifulSoup, Comment, Tag

HERE = Path(__file__).resolve().parent
SRC = HERE / "src" / "the-future-of-drug-discovery.html"
PDF = HERE / "src" / "the-future-of-drug-discovery.pdf"
SRC_ASSETS = HERE / "src" / "assets"
OUT = HERE / "public" / "primer"
OUT_ASSETS = OUT / "assets"

LAB = "https://tools.bepresearch.com/lab-05dbe33a/"
SUBSTACK_POST = "https://bepresearch.substack.com/"   # paid two-step post (fill final slug at publish)

# h2-keyword -> (slug, part, tool-layer-or-None)
MATCHERS = [
    ("how a drug",          "how-drugs-are-made", 1, None),
    ("lab is a loop",       "the-loop",           1, None),
    ("why now",             "why-now",            1, None),
    ("design layer",        "design",             2, "design"),
    ("make layer",          "make",               2, "make"),
    ("test layer",          "test",               2, "test"),
    ("readout layer",       "readout",            2, "readout"),
    ("the hands",           "hands",              2, "hands"),
    ("reagents layer",      "reagents",           2, "reagents"),
    ("learn layer",         "learn",              2, "learn"),
    ("cloud lab",           "cloudlab",           2, "cloudlab"),
    ("the discoverers",     "discoverers",        2, "discoverers"),
]
LAYER_LABEL = {"design":"Design","make":"Make","test":"Test","readout":"Readout",
               "hands":"Hands","reagents":"Reagents","learn":"Learn",
               "cloudlab":"Cloud Lab","discoverers":"Discoverers"}


def match_chapter(h2_text: str):
    t = h2_text.lower()
    for kw, slug, part, layer in MATCHERS:
        if kw in t:
            return slug, part, layer
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40], 2, None


def convert_figures(node: Tag, soup: BeautifulSoup) -> None:
    """Replace cyan placeholder <div>s with <figure><img> for rendered PNGs."""
    pat = re.compile(r"border:\s*2px\s+solid\s+#00d4ff", re.I)
    for div in node.find_all("div", style=pat):   # only the placeholder containers
        block = div.get_text("\n")
        fn = div.find("code")
        filename = fn.get_text(strip=True) if fn else ""
        alt = ""
        cap = ""
        for line in block.split("\n"):
            ls = line.strip()
            if ls.lower().startswith("alt text:"):
                alt = ls.split(":", 1)[1].strip()
            elif ls.lower().startswith("caption:"):
                cap = ls.split(":", 1)[1].strip()
        avail = (SRC_ASSETS / filename).exists() if filename else False
        if not avail:
            div.decompose()          # e.g. hero — no rendered PNG, drop silently
            continue
        fig = soup.new_tag("figure", **{"class": "fig"})
        img = soup.new_tag("img", src=f"/primer/assets/{filename}", alt=alt, loading="lazy")
        fig.append(img)
        if cap:
            fc = soup.new_tag("figcaption")
            fc.string = cap
            fig.append(fc)
        div.replace_with(fig)


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<meta name="robots" content="noindex, nofollow" />
<title>{title} — The Future of Drug Discovery Is AI-Assisted — BEP Research</title>
<meta name="description" content="{meta}" />
<link rel="canonical" href="https://www.bepresearch.com/primer/{canon}" />
<style>
  :root{--bg:#09090b;--ink:#e6e6e6;--mut:#8a8a92;--hair:#1f1f23;--cy:#22d3ee;--am:#ffb800;--card:#0a0a0a}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
    font-family:Charter,"Iowan Old Style","Palatino Linotype",Georgia,serif;
    font-size:1.15rem;line-height:1.65;-webkit-font-smoothing:antialiased}
  .mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
  a{color:var(--cy);text-decoration:none} a:hover{text-decoration:underline}
  .topbar{border-bottom:1px solid var(--hair);position:sticky;top:0;background:rgba(9,9,11,.92);
    backdrop-filter:blur(6px);z-index:5}
  .topbar .in{max-width:720px;margin:0 auto;padding:12px 22px;display:flex;justify-content:space-between;
    align-items:center;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.74rem;letter-spacing:.04em}
  .topbar .mark{color:var(--cy);font-weight:700;letter-spacing:.12em}
  .topbar .doc{color:var(--mut)}
  main{max-width:720px;margin:0 auto;padding:44px 22px 90px}
  .eyebrow{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;text-transform:uppercase;
    letter-spacing:.16em;font-size:.68rem;color:var(--mut);margin:0 0 12px}
  .eyebrow b{color:var(--cy);font-weight:600}
  h1{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,sans-serif;
    font-weight:800;font-size:2.15rem;line-height:1.12;letter-spacing:-.02em;margin:0 0 .5rem;text-wrap:balance}
  h2{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,sans-serif;
    font-weight:700;font-size:1.4rem;line-height:1.2;margin:2.2rem 0 .3rem;text-wrap:balance}
  h3{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,sans-serif;
    font-weight:700;font-size:1.12rem;margin:1.7rem 0 .2rem;color:#d8d8dd}
  p{margin:1rem 0} strong{color:#fff;font-weight:700} em{font-style:italic}
  ul,ol{padding-left:1.2rem} li{margin:.4rem 0}
  figure.fig{margin:2rem 0;border:1px solid var(--hair);border-radius:10px;overflow:hidden;background:var(--card)}
  figure.fig img{display:block;width:100%;height:auto}
  figure.fig figcaption{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.74rem;
    color:var(--mut);padding:10px 14px;border-top:1px solid var(--hair);line-height:1.45}
  .maplink{display:block;margin:2rem 0;padding:16px 18px;border:1px solid rgba(34,211,238,.3);
    border-radius:10px;background:linear-gradient(120deg,#07171b,#0a0a0a);
    font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.82rem;color:var(--cy)}
  .maplink b{color:#fff}
  .gate{margin:2.6rem 0 0;padding:20px;border:1px solid #3a2f14;border-radius:12px;background:#14100a}
  .gate .lbl{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;text-transform:uppercase;
    letter-spacing:.14em;font-size:.7rem;font-weight:700;color:var(--am)}
  .gate p{margin:.5rem 0 0;color:#cbb98f}
  .nav{display:flex;justify-content:space-between;gap:12px;margin-top:3rem;
    border-top:1px solid var(--hair);padding-top:1.4rem;
    font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.8rem}
  .nav a{max-width:46%} .nav .nx{text-align:right;margin-left:auto}
  .tools{display:flex;flex-wrap:wrap;gap:10px;margin-top:1.6rem;
    font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.76rem}
  .tools a{padding:8px 12px;border:1px solid var(--hair);border-radius:8px;color:var(--ink)}
  .tools a:hover{border-color:var(--cy);text-decoration:none}
  .disc{color:var(--mut);font-size:.85rem;border-top:1px solid var(--hair);margin-top:2.4rem;padding-top:1rem}
  @media(max-width:520px){body{font-size:1.06rem} h1{font-size:1.7rem}}
</style>
</head>
<body>
<div class="topbar"><div class="in"><span class="mark">BEP RESEARCH</span>
<a class="doc" href="/primer/">The Future of Drug Discovery ↑</a></div></div>
<main>
{eyebrow}
<h1>{h1}</h1>
{body}
{maplink}
{gate}
<div class="nav">{prev}{next}</div>
<div class="tools">
  <a href="/primer/the-future-of-drug-discovery.pdf">↓ Download the full primer (PDF)</a>
  <a href="{lab}">↗ The interactive biolab map</a>
  <a href="/primer/">≡ All chapters</a>
</div>
<p class="disc">© BEP Holdings · Ben Pouladian. Research and commentary, not investment or medical advice.</p>
</main>
</body>
</html>
"""


def render_page(*, title, meta, canon, eyebrow, h1, body, maplink="", gate="",
                prev="", nxt="", lab=LAB) -> str:
    return (PAGE
        .replace("{title}", title).replace("{meta}", meta).replace("{canon}", canon)
        .replace("{eyebrow}", eyebrow).replace("{h1}", h1).replace("{body}", body)
        .replace("{maplink}", maplink).replace("{gate}", gate)
        .replace("{prev}", prev).replace("{next}", nxt).replace("{lab}", lab))


def main():
    raw = SRC.read_text(encoding="utf-8")
    raw = re.sub(r"^\s*<!--.*?-->\s*", "", raw, count=1, flags=re.S)   # drop SEO comment
    free = raw.split("<!-- PAYWALL -->")[0]                            # FREE part only
    soup = BeautifulSoup(free, "html.parser")

    h1 = soup.find("h1")
    title_text = h1.get_text(strip=True) if h1 else "The Future of Drug Discovery Is AI-Assisted"
    dek_el = h1.find_next("h2") if h1 else None
    dek = dek_el.get_text(" ", strip=True) if dek_el else ""

    # Walk siblings; group into intro (pre first content-h2) + chapters (per h2).
    body_root = soup.body if soup.body else soup
    nodes = [n for n in body_root.children if isinstance(n, Tag)]
    # drop <hr>, the h1, and the dek h2 from the flow we chapter on
    chapters = []          # list of dict(slug, part, layer, title, nodes[])
    intro_nodes = []
    started = False
    cur = None
    for n in nodes:
        if n is h1 or n is dek_el or n.name == "hr":
            continue
        if n.name == "h2":
            slug, part, layer = match_chapter(n.get_text(" ", strip=True))
            cur = {"slug": slug, "part": part, "layer": layer,
                   "title": n.get_text(" ", strip=True), "nodes": []}
            chapters.append(cur)
            started = True
            continue
        # skip the "Part One/Two" divider <p>s (monospace eyebrow paragraphs)
        if n.name == "p" and "letter-spacing:2px" in (n.get("style") or ""):
            continue
        (cur["nodes"] if started else intro_nodes).append(n)

    OUT_ASSETS.mkdir(parents=True, exist_ok=True)
    for p in SRC_ASSETS.glob("*.png"):
        shutil.copy2(p, OUT_ASSETS / p.name)
    if PDF.exists():
        shutil.copy2(PDF, OUT / "the-future-of-drug-discovery.pdf")

    part2 = [c for c in chapters if c["part"] == 2]
    total_layers = len(part2)

    # ---- chapter pages ----
    for i, c in enumerate(chapters):
        frag = BeautifulSoup("<div></div>", "html.parser")
        holder = frag.div
        for nd in c["nodes"]:
            holder.append(nd)
        convert_figures(holder, frag)
        body_html = holder.decode_contents()

        if c["part"] == 1:
            eyebrow = '<p class="eyebrow">Part One · <b>How the Lab Works</b></p>'
        else:
            idx = part2.index(c) + 1
            eyebrow = f'<p class="eyebrow">Part Two · The Stack · <b>Layer {idx} of {total_layers}</b></p>'

        maplink = ""
        if c["layer"]:
            maplink = (f'<a class="maplink" href="{LAB}?layer={c["layer"]}">'
                       f'↗ Explore the <b>{LAYER_LABEL[c["layer"]]}</b> layer in the interactive map — '
                       f'every company in this layer, public and private, in one view.</a>')

        gate = ""
        if i == len(chapters) - 1:
            gate = ('<div class="gate"><span class="lbl">The investment case is behind the paywall</span>'
                    '<p>Part Three — the framework, the twenty-name AI-Science Basket with tiers and weights, '
                    'and the ranked bear case — is the paid trade. '
                    f'<a href="{SUBSTACK_POST}">Read it on Substack →</a></p></div>')

        prev_html = next_html = ""
        if i > 0:
            p = chapters[i-1]
            prev_html = f'<a href="/primer/{p["slug"]}/">← {p["title"].split("—")[0].split(":")[0].strip()}</a>'
        if i < len(chapters) - 1:
            nx = chapters[i+1]
            next_html = f'<a class="nx" href="/primer/{nx["slug"]}/">{nx["title"].split("—")[0].split(":")[0].strip()} →</a>'
        else:
            next_html = '<a class="nx" href="/primer/">All chapters ≡</a>'

        page = render_page(
            title=c["title"].split("—")[0].split(":")[0].strip(),
            meta=f'{c["title"]} — from Ben Pouladian\'s primer on the AI biolab stack.',
            canon=f'{c["slug"]}/', eyebrow=eyebrow, h1=c["title"], body=body_html,
            maplink=maplink, gate=gate, prev=prev_html, nxt=next_html,
            lab=(f'{LAB}?layer={c["layer"]}' if c["layer"] else LAB))
        d = OUT / c["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page, encoding="utf-8")

    # ---- table-of-contents landing ----
    intro_frag = BeautifulSoup("<div></div>", "html.parser")
    for nd in intro_nodes:
        intro_frag.div.append(nd)
    convert_figures(intro_frag.div, intro_frag)
    intro_html = intro_frag.div.decode_contents()

    toc_rows = []
    part = None
    for c in chapters:
        if c["part"] != part:
            part = c["part"]
            label = "Part One · How the Lab Works" if part == 1 else "Part Two · The Stack, Layer by Layer"
            toc_rows.append(f'<li class="pl">{label}</li>')
        layer_tag = f' <span class="lyr">map ↗</span>' if c["layer"] else ""
        toc_rows.append(f'<li><a href="/primer/{c["slug"]}/">{c["title"]}</a>{layer_tag}</li>')

    toc = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<meta name="robots" content="noindex, nofollow"/>
<title>The Future of Drug Discovery Is AI-Assisted — the primer — BEP Research</title>
<meta name="description" content="Ben Pouladian's full-stack primer on the AI biolab: how a drug gets made, the nine-layer stack, and where the durable value sits. Free to read."/>
<link rel="canonical" href="https://www.bepresearch.com/primer/"/>
<style>
  :root{--bg:#09090b;--ink:#e6e6e6;--mut:#8a8a92;--hair:#1f1f23;--cy:#22d3ee;--am:#ffb800}
  *{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--ink);
    font-family:Charter,"Iowan Old Style",Georgia,serif;font-size:1.16rem;line-height:1.65}
  a{color:var(--cy);text-decoration:none} a:hover{text-decoration:underline}
  .mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
  main{max-width:720px;margin:0 auto;padding:56px 22px 90px}
  .eyebrow{font-family:ui-monospace,Menlo,monospace;text-transform:uppercase;letter-spacing:.16em;
    font-size:.68rem;color:var(--mut);margin:0 0 14px}
  h1{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,sans-serif;font-weight:800;
    font-size:2.5rem;line-height:1.08;letter-spacing:-.02em;margin:0 0 .4rem;text-wrap:balance}
  .dek{font-style:italic;color:#b7b7bd;font-size:1.28rem;margin:0 0 1.6rem;text-wrap:balance}
  .intro{color:#cfcfd4} .intro p{margin:1rem 0} .intro strong{color:#fff}
  .actions{display:flex;flex-wrap:wrap;gap:10px;margin:1.8rem 0 2.4rem;
    font-family:ui-monospace,Menlo,monospace;font-size:.8rem}
  .actions a{padding:10px 14px;border:1px solid var(--hair);border-radius:8px;color:var(--ink)}
  .actions a.primary{border-color:var(--cy);color:var(--cy)}
  .actions a:hover{border-color:var(--cy);text-decoration:none}
  ul.toc{list-style:none;padding:0;margin:0;border-top:1px solid var(--hair)}
  ul.toc li{padding:13px 2px;border-bottom:1px solid var(--hair)}
  ul.toc li a{font-size:1.06rem}
  ul.toc li.pl{font-family:ui-monospace,Menlo,monospace;text-transform:uppercase;letter-spacing:.13em;
    font-size:.68rem;color:var(--mut);border-bottom:none;padding:22px 0 4px}
  .lyr{font-family:ui-monospace,Menlo,monospace;font-size:.64rem;color:var(--mut);
    border:1px solid var(--hair);border-radius:5px;padding:1px 6px;margin-left:8px}
  .gate{margin:2.4rem 0 0;padding:18px;border:1px solid #3a2f14;border-radius:12px;background:#14100a}
  .gate .lbl{font-family:ui-monospace,Menlo,monospace;text-transform:uppercase;letter-spacing:.14em;
    font-size:.7rem;font-weight:700;color:var(--am)} .gate p{margin:.4rem 0 0;color:#cbb98f}
  footer{color:#444;font-size:.8rem;margin-top:56px}
</style></head>
<body><main>
  <p class="eyebrow">BEP Research · Free primer</p>
  <h1>{title_text}</h1>
  <p class="dek">{dek}</p>
  <div class="actions">
    <a class="primary mono" href="/primer/how-drugs-are-made/">Start reading →</a>
    <a class="mono" href="/primer/the-future-of-drug-discovery.pdf">↓ Download PDF</a>
    <a class="mono" href="{LAB}">↗ Interactive map</a>
  </div>
  <div class="intro">{intro_html}</div>
  <ul class="toc">
    {rows}
  </ul>
  <div class="gate"><span class="lbl">The trade is on Substack</span>
    <p>This primer is free. The investment case — the twenty-name AI-Science Basket and the ranked bears —
    is the paid Part Three. <a href="{SUBSTACK_POST}">Read it on Substack →</a></p></div>
  <footer>© BEP Holdings · Ben Pouladian</footer>
</main></body></html>""".replace("{title_text}", title_text).replace("{dek}", dek)\
     .replace("{intro_html}", intro_html).replace("{rows}", "\n    ".join(toc_rows))\
     .replace("{LAB}", LAB).replace("{SUBSTACK_POST}", SUBSTACK_POST)

    (OUT / "index.html").write_text(toc, encoding="utf-8")
    print(f"built /primer/ : {len(chapters)} chapters + index")
    print("  chapters:", ", ".join(c["slug"] for c in chapters))


if __name__ == "__main__":
    main()
