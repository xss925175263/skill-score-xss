from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from skill_score_xss.config import load_llm_config
from skill_score_xss.evaluator import evaluate
from skill_score_xss.input_loader import InputError, cleanup_context, load_input
from skill_score_xss.report import write_reports


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        context, input_issues = load_input(
            Path(args.input),
            Path(args.out),
            keep_temp=args.keep_temp,
            llm_enabled=not args.no_llm,
            include_subskills=args.include_subskills,
            max_subskill_depth=args.max_subskill_depth,
            max_subskills=args.max_subskills,
            subskill_weight=args.subskill_weight,
        )
        config = load_llm_config(Path(args.config))
        final_report = evaluate(context, config, input_issues)
        written = write_reports(final_report, context.output_path, args.format)
        for path in written:
            print(path)
        return 1 if final_report.status == "fail" else 0
    except InputError as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    finally:
        if "context" in locals():
            cleanup_context(context)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evaluate an Agent Skill directory or archive.")
    parser.add_argument("input", help="Skill directory, .zip, .tar, .tar.gz, .tgz, .tar.bz2, or .tar.xz")
    parser.add_argument("--out", default="./skill-score-report", help="Report output directory")
    parser.add_argument(
        "--format",
        choices=["json", "markdown", "both"],
        default="both",
        help="Report format",
    )
    parser.add_argument("--config", default="env/.env", help="LLM env config path")
    parser.add_argument("--no-llm", action="store_true", help="Skip LLM semantic evaluation")
    parser.add_argument(
        "--include-subskills",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Evaluate sub Skills under references/",
    )
    parser.add_argument("--max-subskill-depth", type=int, default=3)
    parser.add_argument("--max-subskills", type=int, default=20)
    parser.add_argument("--subskill-weight", type=float, default=0.3)
    parser.add_argument("--keep-temp", action="store_true", help="Keep archive extraction temp directory")
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
