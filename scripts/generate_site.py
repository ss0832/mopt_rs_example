#!/usr/bin/env python3
"""Build a static, browsable directory index for GitHub Pages.

Run from a checked-out repository. The repository contents are copied to
./dist, and every directory in dist receives an index.html file. No browser-side
JavaScript or GitHub API calls are required at runtime.
"""

from __future__ import annotations

import html
import shutil
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist"
EXCLUDED_DIRS = {".git", ".github", "dist", "node_modules", "__pycache__"}
EXCLUDED_FILES = {".DS_Store", "Thumbs.db"}


def copy_repository() -> None:
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir(parents=True)

    for source in ROOT.iterdir():
        if source.name in EXCLUDED_DIRS or source.name == "scripts":
            continue
        if source.name == "index.html":
            # Replace the previous browser-side/API-based index with the
            # generated static directory listing.
            continue
        destination = OUTPUT / source.name
        if source.is_symlink():
            continue
        if source.is_dir():
            shutil.copytree(
                source,
                destination,
                ignore=shutil.ignore_patterns(*EXCLUDED_DIRS, *EXCLUDED_FILES),
                symlinks=False,
            )
        elif source.is_file() and source.name not in EXCLUDED_FILES:
            shutil.copy2(source, destination)

    # Prevent Jekyll from treating repository files as a site to be built.
    (OUTPUT / ".nojekyll").write_text("", encoding="utf-8")


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{int(value)} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def rel_url(name: str) -> str:
    return quote(name, safe="")


def make_index(directory: Path) -> str:
    relative = directory.relative_to(OUTPUT)
    display_path = "/" if str(relative) == "." else f"/{relative.as_posix()}/"
    title = f"Index of {display_path}"

    directories = sorted(
        (p for p in directory.iterdir() if p.is_dir() and not p.is_symlink()),
        key=lambda p: (p.name.casefold(), p.name),
    )
    files = sorted(
        (p for p in directory.iterdir() if p.is_file() and p.name != "index.html" and p.name != ".nojekyll"),
        key=lambda p: (p.name.casefold(), p.name),
    )

    rows: list[str] = []
    if relative.parts:
        rows.append(
            '<tr class="parent"><td><span class="icon">↰</span>'
            '<a href="../">Parent directory</a></td><td>Directory</td><td>—</td></tr>'
        )

    for item in directories:
        name = html.escape(item.name)
        href = f"{rel_url(item.name)}/"
        rows.append(
            f'<tr><td><span class="icon folder">▸</span><a href="{href}">{name}/</a></td>'
            '<td>Directory</td><td>—</td></tr>'
        )

    for item in files:
        name = html.escape(item.name)
        href = rel_url(item.name)
        try:
            size = human_size(item.stat().st_size)
        except OSError:
            size = "—"
        rows.append(
            f'<tr><td><span class="icon file">·</span><a href="{href}">{name}</a></td>'
            f'<td>File</td><td class="size">{size}</td></tr>'
        )

    body_rows = "\n".join(rows) if rows else '<tr><td colspan="3" class="empty">This directory is empty.</td></tr>'
    escaped_title = html.escape(title)
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <meta name="description" content="Static directory listing for mopt_rs_example.">
  <title>{escaped_title} — mopt_rs_example</title>
  <style>
    :root {{ color-scheme: light dark; --bg:#fff; --panel:#f6f8fa; --text:#1f2328; --muted:#656d76; --border:#d1d9e0; --link:#0969da; }}
    @media (prefers-color-scheme: dark) {{ :root {{ --bg:#0d1117; --panel:#161b22; --text:#e6edf3; --muted:#9198a1; --border:#30363d; --link:#4493f8; }} }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--bg); color:var(--text); font:15px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
    main {{ width:min(1040px,calc(100% - 32px)); margin:0 auto; padding:42px 0 56px; }}
    header {{ margin-bottom:22px; }}
    h1 {{ margin:0; font-size:clamp(24px,4vw,34px); letter-spacing:-.03em; overflow-wrap:anywhere; }}
    .repo {{ margin:8px 0 0; color:var(--muted); }}
    .links {{ display:flex; gap:14px; margin-top:14px; flex-wrap:wrap; }}
    a {{ color:var(--link); text-decoration:none; }} a:hover {{ text-decoration:underline; }}
    .panel {{ border:1px solid var(--border); border-radius:10px; overflow:hidden; }}
    .path {{ padding:12px 16px; background:var(--panel); border-bottom:1px solid var(--border); color:var(--muted); overflow-wrap:anywhere; }}
    table {{ width:100%; border-collapse:collapse; }}
    th,td {{ padding:11px 16px; text-align:left; border-bottom:1px solid var(--border); }}
    th {{ color:var(--muted); font-size:12px; background:var(--bg); }}
    tr:last-child td {{ border-bottom:0; }}
    tbody tr:hover {{ background:var(--panel); }}
    td:first-child {{ overflow-wrap:anywhere; }}
    td:nth-child(2) {{ width:140px; color:var(--muted); font-size:12px; }}
    td:nth-child(3) {{ width:120px; text-align:right; color:var(--muted); font-size:12px; white-space:nowrap; }}
    .icon {{ display:inline-block; width:22px; color:var(--muted); }}
    .folder {{ color:#c58b20; }} .file {{ color:var(--muted); }}
    .empty {{ padding:28px 16px; text-align:center; color:var(--muted); }}
    footer {{ margin-top:14px; color:var(--muted); font-size:12px; }}
    @media(max-width:600px) {{ main {{ width:calc(100% - 20px); padding-top:26px; }} th:nth-child(2),td:nth-child(2) {{ display:none; }} th,td {{ padding:10px 12px; }} }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>{escaped_title}</h1>
      <p class="repo">mopt_rs_example · Computational examples and results generated with mopt-rs.</p>
      <nav class="links" aria-label="Repository links">
        <a href="https://github.com/ss0832/mopt_rs_example">View repository on GitHub ↗</a>
        <a href="https://github.com/ss0832/mopt_rs_example/blob/main/README.md">README ↗</a>
      </nav>
    </header>
    <section class="panel" aria-label="Directory contents">
      <div class="path">{html.escape(display_path)}</div>
      <table>
        <thead><tr><th>Name</th><th>Type</th><th>Size</th></tr></thead>
        <tbody>{body_rows}</tbody>
      </table>
    </section>
    <footer>Static directory index generated during GitHub Pages deployment. No client-side API requests are required.</footer>
  </main>
</body>
</html>
'''


def generate_indexes() -> int:
    count = 0
    for directory in sorted((p for p in OUTPUT.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        (directory / "index.html").write_text(make_index(directory), encoding="utf-8")
        count += 1
    (OUTPUT / "index.html").write_text(make_index(OUTPUT), encoding="utf-8")
    return count + 1


def main() -> None:
    copy_repository()
    count = generate_indexes()
    print(f"Generated {count} directory index page(s) in {OUTPUT}")


if __name__ == "__main__":
    main()
