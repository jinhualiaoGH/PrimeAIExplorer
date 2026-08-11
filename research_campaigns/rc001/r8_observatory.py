from __future__ import annotations

from hashlib import sha256
import html
import json
from pathlib import Path
from typing import Any


def _json_bytes(value: Any) -> bytes:
    return (
        json.dumps(
            value,
            sort_keys=True,
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    ).encode("utf-8")


def _sha256_bytes(data: bytes) -> str:
    return sha256(data).hexdigest()


def render_observatory_html(publication: dict) -> str:
    campaign = html.escape(
        str(publication.get("campaign_id", "RC001"))
    )
    state = html.escape(
        str(publication.get("reveal_state", "unknown"))
    )

    ranking = publication.get("ranking", [])

    rows = []

    for row in ranking:
        blind_id = html.escape(
            str(row.get("blind_id", ""))
        )
        rank = html.escape(
            str(row.get("rank", ""))
        )
        score = html.escape(
            str(
                row.get(
                    "mean_score",
                    row.get("score", ""),
                )
            )
        )

        identity = ""

        if publication.get("reveal_state") == "revealed":
            provider = html.escape(
                str(row.get("provider", ""))
            )
            model = html.escape(
                str(row.get("model", ""))
            )

            identity = (
                f"<td>{provider}</td>"
                f"<td>{model}</td>"
            )

        rows.append(
            "<tr>"
            f"<td>{rank}</td>"
            f"<td>{blind_id}</td>"
            f"<td>{score}</td>"
            f"{identity}"
            "</tr>"
        )

    identity_headers = ""

    if publication.get("reveal_state") == "revealed":
        identity_headers = (
            "<th>Provider</th>"
            "<th>Model</th>"
        )

    body = "\n".join(rows)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1">
<title>PrimeAIExplorer RC001 Observatory</title>
<style>
body {{
    font-family: system-ui, sans-serif;
    max-width: 1100px;
    margin: 40px auto;
    padding: 0 20px;
}}
table {{
    border-collapse: collapse;
    width: 100%;
}}
th, td {{
    border-bottom: 1px solid #ddd;
    padding: 10px;
    text-align: left;
}}
.badge {{
    display: inline-block;
    padding: 4px 10px;
    border: 1px solid #888;
    border-radius: 999px;
}}
code {{
    overflow-wrap: anywhere;
}}
</style>
</head>
<body>

<h1>PrimeAIExplorer RC001 Observatory</h1>

<p>
Campaign:
<strong>{campaign}</strong>
</p>

<p>
Reveal state:
<span class="badge">{state}</span>
</p>

<p>
Scientific fingerprint:
<code>{html.escape(
    str(
        publication.get(
            "scientific_fingerprint_sha256",
            "",
        )
    )
)}</code>
</p>

<h2>Comparative ranking</h2>

<table>
<thead>
<tr>
<th>Rank</th>
<th>Blind ID</th>
<th>Score</th>
{identity_headers}
</tr>
</thead>
<tbody>
{body}
</tbody>
</table>

</body>
</html>
"""


def write_observatory_bundle(
    *,
    output_root: str | Path,
    publication: dict,
) -> dict:
    root = Path(output_root)
    root.mkdir(parents=True, exist_ok=True)

    publication_bytes = _json_bytes(publication)

    html_text = render_observatory_html(publication)
    html_bytes = html_text.encode("utf-8")

    publication_path = root / "publication.json"
    index_path = root / "index.html"

    publication_path.write_bytes(publication_bytes)
    index_path.write_bytes(html_bytes)

    manifest = {
        "schema": "primeaiexplorer.rc001.r8.web-manifest.v1",
        "reveal_state": publication.get("reveal_state"),
        "files": {
            "publication.json": {
                "sha256": _sha256_bytes(publication_bytes),
                "bytes": len(publication_bytes),
            },
            "index.html": {
                "sha256": _sha256_bytes(html_bytes),
                "bytes": len(html_bytes),
            },
        },
    }

    manifest_bytes = _json_bytes(manifest)
    manifest_path = root / "manifest.json"
    manifest_path.write_bytes(manifest_bytes)

    return manifest
