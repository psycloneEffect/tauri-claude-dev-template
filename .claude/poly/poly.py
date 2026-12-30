"""言語をまたいでプロジェクトの検出と検証を行うランナー(標準ライブラリのみ)。

    uv run --no-project .claude/poly/poly.py detect
    uv run --no-project .claude/poly/poly.py run check
    uv run --no-project .claude/poly/poly.py run lint test --lang python rust
    uv run --no-project .claude/poly/poly.py doctor

run check は、言語ごとに languages.json の "check" に並べたタスクを実行する。
内容は package.json の check:web / check:python / check:rust(CI と同じ)に揃える。

終了コード: 0 = すべて合格 / 1 = 失敗あり / 2 = 失敗はないが未検証の項目あり
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DEFAULT_CHECK = ["format-check", "lint", "typecheck", "test"]
IGNORED = {"node_modules", "target", "dist", "build", "venv", "__pycache__", "vendor"}
LOCKFILES = {
    "pnpm-lock.yaml": "pnpm",
    "yarn.lock": "yarn",
    "bun.lock": "bun",
    "bun.lockb": "bun",
    "package-lock.json": "npm",
}
MAX_OUTPUT_LINES = 60


def load_registry() -> dict:
    return json.loads((HERE / "languages.json").read_text(encoding="utf-8"))


def is_cargo_workspace(directory: Path) -> bool:
    manifest = directory / "Cargo.toml"
    return manifest.is_file() and bool(
        re.search(r"^\s*\[workspace\b", manifest.read_text(encoding="utf-8"), re.M)
    )


def detect(root: Path, registry: dict) -> list[dict]:
    projects = []
    cargo_roots: list[Path] = []
    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED and not d.startswith("."))
        here = Path(current)
        for lang, spec in registry.items():
            if not set(spec["markers"]) & set(files):
                continue
            if lang == "rust":
                # ワークスペースのメンバーは、ルートの --workspace でまとめて検証される
                if any(r in here.parents for r in cargo_roots):
                    continue
                if is_cargo_workspace(here):
                    cargo_roots.append(here)
            projects.append(
                {
                    "lang": lang,
                    "path": here.relative_to(root).as_posix(),
                    "agent": spec["agent"],
                }
            )
    return projects


def project_python(directory: Path, root: Path) -> str:
    for base in [directory, *directory.parents]:
        for relative in ("Scripts/python.exe", "bin/python"):
            candidate = base / ".venv" / relative
            if candidate.exists():
                return str(candidate)
        if base == root:
            break
    return sys.executable


def package_manager(directory: Path, root: Path) -> str:
    for base in [directory, *directory.parents]:
        for lockfile, manager in LOCKFILES.items():
            if (base / lockfile).exists():
                return manager
        if base == root:
            break
    return "npm"


def run_task(project: dict, task: str, spec: dict, root: Path, timeout: int) -> dict:
    def result(status: str, detail: str = "", output: str = "") -> dict:
        return {
            **project,
            "task": task,
            "status": status,
            "detail": detail,
            "output": output,
        }

    template = spec["tasks"].get(task)
    if template is None:
        return result("n/a", "この言語には定義なし")

    cwd = root / project["path"]
    if template[0] == "{pm}":
        package = json.loads((cwd / "package.json").read_text(encoding="utf-8-sig"))
        if template[2] not in package.get("scripts", {}):
            return result(
                "unverified", f"package.json に script '{template[2]}' がない"
            )

    argv = list(template)
    if argv[0] == "{python}":
        argv[0] = project_python(cwd, root)
    elif argv[0] == "{pm}":
        argv[0] = package_manager(cwd, root)

    executable = shutil.which(argv[0])
    if executable is None:
        return result("unverified", f"'{argv[0]}' が未インストール")
    argv[0] = executable

    try:
        done = subprocess.run(
            argv,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return result("fail", f"{timeout} 秒でタイムアウト")

    if done.returncode == 0:
        return result("pass")
    if template[0] == "{python}" and re.search(
        rf"No module named '?{re.escape(template[2])}'?\s*$", done.stdout.strip()
    ):
        return result("unverified", f"'{template[2]}' が未インストール")
    if done.returncode in spec.get("unverified_exit_codes", {}).get(task, []):
        return result("unverified", "対象が見つからない(テスト 0 件など)")
    tail = "\n".join(done.stdout.rstrip().splitlines()[-MAX_OUTPUT_LINES:])
    return result("fail", f"終了コード {done.returncode}", tail)


def command_detect(args: argparse.Namespace, registry: dict) -> int:
    projects = detect(args.root, registry)
    if args.json:
        print(json.dumps(projects, ensure_ascii=False, indent=2))
    elif not projects:
        print("対象言語のプロジェクトは見つかりませんでした")
    else:
        for p in projects:
            print(f"{p['lang']:<12} {p['path']:<32} -> {p['agent']}")
    return 0


def command_run(args: argparse.Namespace, registry: dict) -> int:
    known = {task for spec in registry.values() for task in spec["tasks"]}
    for name in args.tasks:
        if name != "check" and name not in known:
            print(f"不明なタスク: {name} (使用可能: check, {', '.join(sorted(known))})")
            return 1

    projects = detect(args.root, registry)
    if args.lang:
        projects = [p for p in projects if p["lang"] in args.lang]
    if args.path:
        wanted = [(args.root / p).resolve() for p in args.path]
        projects = [
            p
            for p in projects
            if any((args.root / p["path"]).resolve().is_relative_to(w) for w in wanted)
        ]
    if not projects:
        print("条件に合うプロジェクトがないため、何も検証していません")
        return 2

    def run_project(project: dict) -> list[dict]:
        spec = registry[project["lang"]]
        tasks: list[str] = []
        for name in args.tasks:
            tasks += spec.get("check", DEFAULT_CHECK) if name == "check" else [name]
        tasks = list(dict.fromkeys(tasks))

        results: list[dict] = []
        blocked: set[str] = set()
        setup = spec.get("setup")
        if setup and set(setup["before"]) & set(tasks):
            # 準備も通常のタスクと同じ形で実行し、失敗したら依存するタスクは動かさない
            prepared = {**spec, "tasks": {"setup": setup["command"]}}
            ready = run_task(project, "setup", prepared, args.root, args.timeout)
            results.append(ready)
            if ready["status"] != "pass":
                blocked = set(setup["before"])
        for task in tasks:
            if task in blocked:
                skipped = {"status": "unverified", "detail": "準備 (setup) が未完了"}
                results.append({**project, "task": task, **skipped, "output": ""})
            else:
                results.append(run_task(project, task, spec, args.root, args.timeout))
        return results

    # プロジェクト間は並列、プロジェクト内は順番に実行する
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = [r for group in pool.map(run_project, projects) for r in group]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            detail = f"  ({r['detail']})" if r["detail"] else ""
            head = f"{r['status'].upper():<11} {r['lang']:<11} {r['path']:<28}"
            print(f"{head} {r['task']}{detail}")
        for r in results:
            if r["output"]:
                print(f"\n--- {r['path']} [{r['task']}] ---\n{r['output']}")

    statuses = {r["status"] for r in results}
    if "fail" in statuses:
        return 1
    return 2 if "unverified" in statuses or "pass" not in statuses else 0


def command_doctor(args: argparse.Namespace, registry: dict) -> int:
    """レジストリ・エージェント定義・CLAUDE.md の食い違いを見つける。"""
    problems = []
    claude_md = args.root / "CLAUDE.md"
    guide = claude_md.read_text(encoding="utf-8") if claude_md.exists() else ""
    if not guide:
        problems.append("CLAUDE.md がない")

    names = {}
    for file in sorted((args.root / ".claude" / "agents").glob("*.md")):
        parts = file.read_text(encoding="utf-8").split("---", 2)
        header = parts[1] if len(parts) == 3 and not parts[0].strip() else ""
        fields = dict(re.findall(r"^(\w+):[ \t]*(.+)$", header, re.M))
        for required in ("name", "description"):
            if required not in fields:
                problems.append(f"{file.name}: frontmatter に {required} がない")
        names[fields.get("name", file.stem)] = file.name

    for lang, spec in registry.items():
        if spec["agent"] not in names:
            problems.append(
                f"{lang}: エージェント '{spec['agent']}' の定義ファイルがない"
            )
        if f"`{spec['prefix']}:`" not in guide:
            problems.append(f"{lang}: 接頭辞 `{spec['prefix']}:` が CLAUDE.md にない")
    for name, filename in names.items():
        if f"`{name}`" not in guide:
            problems.append(f"{filename}: '{name}' が CLAUDE.md にない")

    for problem in problems:
        print(f"NG  {problem}")
    if not problems:
        counts = f"{len(registry)} 言語 / {len(names)} エージェント"
        print(f"OK  {counts}の設定は一致しています")
    return 1 if problems else 0


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    registry = load_registry()

    parser = argparse.ArgumentParser(description="言語横断ランナー")
    parser.add_argument("--root", type=Path, default=REPO, help="対象リポジトリ")
    commands = parser.add_subparsers(dest="command", required=True)

    p = commands.add_parser("detect", help="プロジェクトと担当エージェントを一覧")
    p.add_argument("--json", action="store_true")
    p.set_defaults(handler=command_detect)

    p = commands.add_parser("run", help="タスクを横断実行")
    p.add_argument(
        "tasks", nargs="+", help="check / format / lint / typecheck / test / build"
    )
    p.add_argument("--lang", nargs="+", choices=list(registry))
    p.add_argument("--path", nargs="+", help="このパス配下のプロジェクトに限定")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--timeout", type=int, default=1800, help="1 タスクの上限秒数")
    p.add_argument("--json", action="store_true")
    p.set_defaults(handler=command_run)

    p = commands.add_parser("doctor", help="設定の食い違いを検査")
    p.set_defaults(handler=command_doctor)

    args = parser.parse_args()
    args.root = args.root.resolve()
    return args.handler(args, registry)


if __name__ == "__main__":
    sys.exit(main())
