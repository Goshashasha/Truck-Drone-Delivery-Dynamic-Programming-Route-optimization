"""Check local Markdown targets and verify publication-critical inputs are not ignored."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    documents = [root / "README.md", root / "THIRD_PARTY_NOTICES.md"]
    documents += list((root / "docs").rglob("*.md"))
    errors = []
    targets = []
    for document in documents:
        source = re.sub(r"```.*?```", "", document.read_text(encoding="utf-8-sig"), flags=re.S)
        for raw in re.findall(r"\]\(([^)]+)\)", source):
            url = urlsplit(raw.strip("<>"))
            if url.scheme or not url.path:
                continue
            target = (document.parent / unquote(url.path)).resolve()
            if not target.is_relative_to(root) or not target.exists():
                errors.append(f"{document.relative_to(root)}: missing local target {raw}")
                continue
            targets.append(target)
            if url.fragment and target.suffix == ".md":
                text = target.read_text(encoding="utf-8-sig")
                # Explicit navigation anchors avoid language-specific slug differences.
                if f'id="{url.fragment}"' not in text:
                    errors.append(f"{document.relative_to(root)}: missing explicit anchor {raw}")
    critical = targets + [root / "results/experiment_03/map.json", root / "docs/assignment/project-guide.pdf"]
    if (root / ".git").exists():
        paths = sorted({str(p.relative_to(root)).replace("\\", "/") for p in critical})
        result = subprocess.run(["git", "check-ignore", "--stdin", "-z"], input="\0".join(paths) + "\0",
                                text=True, capture_output=True, cwd=root)
        if result.returncode not in (0, 1):
            errors.append(result.stderr)
        errors.extend(f"Publication target is ignored: {path}" for path in result.stdout.split("\0") if path)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked {len(documents)} Markdown documents: local targets and explicit anchors exist; publication inputs are not ignored.")


if __name__ == "__main__":
    main()
