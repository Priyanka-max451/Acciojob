"""Build two credential-free, allowlisted Vercel source directories outside the checkout."""

import argparse
import json
from pathlib import Path
from shutil import copy2

ROOT = Path(__file__).resolve().parent
API_MODULES = "accounts agent api bootstrap_runtime catalogue commerce contracts conversation database gateway language migrate provider safety seed inference".split()
UI_FILES = "next.config.mjs package.json package-lock.json postcss.config.mjs tsconfig.json".split()


def prepare(directory):
    directory = directory.resolve()
    if directory.is_relative_to(ROOT):
        raise ValueError("Choose a staging directory outside the checkout")
    api, web = directory / "api", directory / "web"
    for d in (api, web):
        d.mkdir(parents=True, exist_ok=True)
        (d / ".vercelignore").write_text(
            ".env*\n.git\n.venv\n.next\nnode_modules\n__pycache__\n"
        )
    for name in API_MODULES:
        copy2(ROOT / (name + ".py"), api)
    copy2(ROOT / "approval.html", api)
    copy2(ROOT / "dataset.zip", api)
    for name in ("schema.sql", "integrity.sql", "threads.sql"):
        copy2(ROOT / name, api)
    (api / "index.py").write_text("from api import app as app\n")
    # Keep versions shared with local development. Tests and development tools stay local.
    deps = [
        s
        for s in (ROOT / "requirements.txt").read_text().splitlines()
        if s and not s.startswith(("pytest==", "ruff==", "pywin32=="))
    ]
    deps.extend((ROOT / "deploy" / "cpu.txt").read_text().splitlines())
    (api / "requirements.txt").write_text("\n".join(deps) + "\n")
    (api / ".python-version").write_text("3.13\n")
    (api / "vercel.json").write_text(
        json.dumps(
            {"framework": "fastapi", "functions": {"index.py": {"maxDuration": 300}}}
        )
    )
    for name in UI_FILES:
        copy2(ROOT / "web" / name, web)
    for sub in ("app", "public"):
        for f in (ROOT / "web" / sub).rglob("*"):
            if f.is_file() and f.suffix in {
                ".tsx",
                ".ts",
                ".css",
                ".jpg",
                ".svg",
                ".png",
                ".ico",
                ".webp",
            }:
                target = web / f.relative_to(ROOT / "web")
                target.parent.mkdir(exist_ok=True, parents=True)
                copy2(f, target)
    (web / "vercel.json").write_text(json.dumps({"framework": "nextjs"}))
    print("Prepared FastAPI and Next.js sources")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    prepare(p.parse_args().directory)
