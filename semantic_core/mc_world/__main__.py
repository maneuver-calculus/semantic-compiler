"""Development and read-only inspection CLI; no scored-trial command yet."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    development = commands.add_parser("development-probe", help="Retain a new scripted engineering trace; never a scored trial")
    development.add_argument("--out", type=Path, required=True)
    model = commands.add_parser("model-extraction-probe", help="Run a captured model helper on one development source")
    model.add_argument("--source", type=Path, required=True)
    model.add_argument("--config", type=Path, required=True)
    model.add_argument("--out", type=Path, required=True)
    agent = commands.add_parser("agent-development", help="Run an actual agent through the broker on development material; never scored")
    agent.add_argument("--corpus", type=Path, required=True)
    agent.add_argument("--mission", type=Path, required=True)
    agent.add_argument("--config", type=Path, required=True)
    agent.add_argument("--arm", choices=("mc", "control"), required=True)
    agent.add_argument("--checkpoint", type=int, action="append", required=True)
    agent.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "development-probe":
        from .qualification import run_development_probe
        result = run_development_probe(args.out)
    elif args.command == "agent-development":
        from .agent_runtime import run_agent_development
        result = run_agent_development(config=json.loads(args.config.read_text(encoding="utf-8-sig")),
            sources=json.loads(args.corpus.read_text(encoding="utf-8-sig")), arm=args.arm,
            mission=args.mission.read_text(encoding="utf-8-sig"), checkpoints=args.checkpoint, output=args.out)
    else:
        from .runtime import AppServerExtractor
        from .pipeline import WorldSession
        args.out.mkdir(parents=True, exist_ok=False)
        provider = AppServerExtractor(json.loads(args.config.read_text(encoding="utf-8-sig")), args.out / "helpers")
        source = json.loads(args.source.read_text(encoding="utf-8-sig"))
        session = WorldSession(args.out / "world", provider)
        result = session.advance([source], evaluation_time=source["available_at"], checkpoint="DEVELOPMENT")
        (args.out / "snapshot.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        result = {"status": "MODEL_EXTRACTION_DEVELOPMENT_ONLY", "snapshot_id": result["snapshot_id"],
                  "benchmark_ready": False, "provider_capture": provider.last_call}
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
