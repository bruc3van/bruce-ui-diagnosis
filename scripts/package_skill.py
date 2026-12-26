#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys
import zipfile


RUNTIME_FILES = [
    "SKILL.md",
    "skill.json",
    "LICENSE",
    "README.md",
    "README_EN.md",
    "references/core-framework-4x12.md",
    "references/art-direction-and-grids.md",
    "references/typography-craft.md",
    "references/anti-patterns.md",
    "references/patterns-forms-data.md",
    "references/calibration-benchmarks.md",
    "references/workflows-and-templates.md",
    "references/award-evaluation.md",
    "scripts/contrast.py",
    "scripts/dom_audit.js",
    "evals/evals.json",
]


def validate_skill_tree(repo_root: pathlib.Path) -> tuple[str, str]:
    missing = [rel for rel in RUNTIME_FILES if not (repo_root / rel).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing required files: {missing}")

    skill_md = (repo_root / "SKILL.md").read_text(encoding="utf-8")
    fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n", skill_md, re.S)
    if not fm_match:
        raise ValueError("SKILL.md missing YAML frontmatter")

    meta = json.loads((repo_root / "skill.json").read_text(encoding="utf-8"))
    skill_name = meta["name"]
    version = meta["version"]

    if f"name: {skill_name}" not in fm_match.group(1):
        raise ValueError(f"SKILL.md frontmatter name does not match skill.json ({skill_name})")

    broken_links: list[str] = []
    for md_path in repo_root.rglob("*.md"):
        if "dist" in md_path.parts or "tests" in md_path.parts:
            continue
        content = md_path.read_text(encoding="utf-8")
        for match in re.finditer(r"\[[^\]]+\]\((?!https?:|mailto:|file:|#)([^)]+)\)", content):
            rel_link = match.group(1).split("#")[0].strip()
            if not rel_link:
                continue
            resolved = (md_path.parent / rel_link).resolve()
            if not resolved.exists():
                broken_links.append(f"{md_path.relative_to(repo_root)} -> {rel_link}")

    if broken_links:
        raise ValueError(f"Broken relative markdown links: {broken_links}")

    return skill_name, version


def build_archives(repo_root: pathlib.Path, out_dir: pathlib.Path, skill_name: str, version: str) -> list[pathlib.Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = [
        out_dir / f"{skill_name}.skill",
        out_dir / f"{skill_name}-v{version}.zip",
    ]

    for archive_path in targets:
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for rel in RUNTIME_FILES:
                src_file = repo_root / rel
                arcname = f"{skill_name}/{rel}"
                zf.write(src_file, arcname)

        with zipfile.ZipFile(archive_path, "r") as zf:
            corrupted = zf.testzip()
            if corrupted is not None:
                raise RuntimeError(f"Corrupted entry in {archive_path}: {corrupted}")
            if any("\\" in entry for entry in zf.namelist()):
                raise RuntimeError(f"Backslash found in archive path: {archive_path}")

    return targets


def main() -> int:
    repo_default = pathlib.Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Validate and package bruce-ui-diagnosis skill archives")
    parser.add_argument("--repo", type=pathlib.Path, default=repo_default, help="Repository root path")
    parser.add_argument("--out-dir", type=pathlib.Path, default=repo_default / "dist", help="Output directory")
    args = parser.parse_args()

    repo_root = args.repo.resolve()
    skill_name, version = validate_skill_tree(repo_root)
    built = build_archives(repo_root, args.out_dir.resolve(), skill_name, version)

    for path in built:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        print(f"{path} ({path.stat().st_size} bytes, sha256={digest}...)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
