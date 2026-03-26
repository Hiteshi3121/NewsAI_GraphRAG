"""
app/query.py
------------
Query interface for the News Event Tracker.

This version is designed to work after Colab indexing, so it does not require
Ollama for query routing. Routing falls back to lightweight local heuristics,
while GraphRAG itself uses the provider configured in settings.yaml.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
REQUIRED_OUTPUTS = (
    "entities.parquet",
    "relationships.parquet",
    "communities.parquet",
    "community_reports.parquet",
    "text_units.parquet",
)


def _find_graphrag_executable() -> str:
    candidates = [
        ROOT_DIR / ".venv" / "Scripts" / "graphrag.exe",
        ROOT_DIR / ".venv" / "bin" / "graphrag",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)

    path_executable = shutil.which("graphrag")
    if path_executable:
        return path_executable

    raise FileNotFoundError(
        "Could not find the GraphRAG CLI. Install it in your virtual environment "
        "or add `graphrag` to PATH."
    )


def check_environment() -> None:
    errors: list[str] = []
    output_dir = ROOT_DIR / "output"

    if not output_dir.exists():
        errors.append("output/ not found. Run indexing first.")
    else:
        for name in REQUIRED_OUTPUTS:
            if not (output_dir / name).exists():
                errors.append(f"Missing output/{name}. Indexing did not finish.")

    try:
        _find_graphrag_executable()
    except FileNotFoundError as exc:
        errors.append(str(exc))

    if errors:
        print("\nIssues found:")
        for error in errors:
            print(f"  - {error}")
        print("\nIf you indexed on Colab, copy the full output/ folder back into this project.")
        sys.exit(1)


def auto_route(query: str) -> tuple[str, int]:
    """
    Lightweight heuristic router so queries still work without Ollama.
    """
    text = query.lower().strip()

    global_markers = (
        "summarize",
        "summary",
        "themes",
        "theme",
        "trend",
        "trends",
        "overview",
        "overall",
        "dominant",
        "main",
        "biggest",
        "across",
        "all articles",
        "news this week",
        "what happened",
    )
    local_markers = (
        "who is",
        "who's",
        "connected",
        "linked",
        "relation",
        "relationship",
        "between",
        "did",
        "announce",
        "involved",
        "happened in",
        "what organizations",
        "what events",
    )

    if any(marker in text for marker in global_markers):
        mode = "global"
    elif any(marker in text for marker in local_markers):
        mode = "local"
    else:
        mode = "global" if len(text.split()) >= 10 else "local"

    if mode == "global":
        level = 0 if any(marker in text for marker in ("overview", "themes", "trend", "summarize")) else 1
    else:
        level = 4 if any(marker in text for marker in ("exactly", "specific", "on ", "date", "when")) else 2

    return mode, level


def search(query: str, mode: str, level: int) -> str:
    cmd = [
        _find_graphrag_executable(),
        "query",
        "--root",
        str(ROOT_DIR),
        "--method",
        mode,
        "--community-level",
        str(level),
        query,
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(ROOT_DIR),
    )

    if result.returncode != 0:
        message = (result.stderr or result.stdout).strip()
        raise RuntimeError(message or "GraphRAG query failed.")

    lines = result.stdout.strip().splitlines()
    answer = [line for line in lines if not line.startswith(("INFO", "SUCCESS", "WARNING"))]
    return "\n".join(answer).strip()


def print_result(query: str, mode: str, level: int, result: str, auto: bool = False) -> None:
    width = 68
    auto_tag = " (auto-detected)" if auto else ""
    print("\n" + "=" * width)
    print(f"  {'LOCAL' if mode == 'local' else 'GLOBAL'} SEARCH{auto_tag}  |  Community level: {level}")
    print("=" * width)
    print(f"  Query: {query}")
    print("-" * width)
    print(result)
    print("=" * width + "\n")


EXAMPLES = {
    "local": [
        "Who is connected to the Ukraine conflict?",
        "What organizations is Sam Altman linked to?",
        "How are the Fed and inflation related?",
    ],
    "global": [
        "What are the biggest geopolitical themes?",
        "Summarize major AI industry developments.",
        "Which topics dominated the news?",
    ],
}


def interactive_mode() -> None:
    print("\n" + "#" * 52)
    print("  NEWS EVENT TRACKER - GraphRAG Query Interface")
    print("  Auto-routing uses local heuristics for Colab-friendly querying")
    print("#" * 52)
    print("\nType 'exit' to quit | 'examples' for sample queries\n")

    while True:
        query = input("Your question: ").strip()

        if not query:
            continue
        if query.lower() == "exit":
            print("Goodbye!")
            break
        if query.lower() == "examples":
            print("\n-- Local (specific entities) --")
            for item in EXAMPLES["local"]:
                print(f"  - {item}")
            print("\n-- Global (broad themes) --")
            for item in EXAMPLES["global"]:
                print(f"  - {item}")
            print()
            continue

        mode, level = auto_route(query)
        print(f"\n  -> Mode: {mode.upper()}  |  Community level: {level}")
        print("  Searching...\n")

        try:
            result = search(query, mode, level)
            print_result(query, mode, level, result, auto=True)
        except Exception as exc:
            print(f"\n  Search failed: {exc}\n")


def cli_mode(query: str, mode: str | None) -> None:
    if mode is None:
        mode, level = auto_route(query)
        auto = True
    else:
        level = 2 if mode == "local" else 1
        auto = False

    try:
        result = search(query, mode, level)
        print_result(query, mode, level, result, auto=auto)
    except Exception as exc:
        print(f"\nSearch failed: {exc}")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Query the News Event Tracker")
    parser.add_argument("--query", type=str, help="Question to ask")
    parser.add_argument(
        "--mode",
        type=str,
        choices=["local", "global"],
        help="Force local or global (default: auto-detect)",
    )
    args = parser.parse_args()

    check_environment()

    if args.query:
        cli_mode(args.query, args.mode)
    else:
        interactive_mode()


if __name__ == "__main__":
    main()
