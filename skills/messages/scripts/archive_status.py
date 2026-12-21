"""Check local archive availability without opening any conversation."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys


def check(directory, args):
    files = [f for f in Path(directory).glob("messages-*.jsonl") if f.is_file() and f.stat().st_size]
    if not args.doctor and files:
        return
    result = {"archive": Path(directory).name, "nonempty_files": len(files)}
    if files:
        newest = max(f.stat().st_mtime for f in files)
        result["last_file_update_utc"] = datetime.fromtimestamp(newest, timezone.utc).isoformat()
        result["note"] = "File times do not guarantee complete coverage. See references/archives.md."
    else:
        result["error"] = "No local archive. Check the agent server before drawing conclusions."
    print(json.dumps(result), file=sys.stdout if args.doctor else sys.stderr)
    raise SystemExit(0 if files else 1)
