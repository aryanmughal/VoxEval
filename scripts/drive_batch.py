"""Collect a local, resumable experiment. Python standard library only."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
from statistics import mean
import urllib.request
import urllib.error
from uuid import uuid4

API = "http://127.0.0.1:8157/api/v1/drive"


def request(path, fields=None, files=None):
    req = urllib.request.Request(API + path)
    if fields is not None:
        boundary = uuid4().hex
        body = bytearray()
        for key, value in fields.items():
            body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode())
        for key, file in (files or {}).items():
            body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"; filename="clip.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode())
            body.extend(file.read_bytes())
            body.extend(b"\r\n")
        body.extend(f"--{boundary}--\r\n".encode())
        req.data = bytes(body)
        req.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
    with urllib.request.urlopen(req, timeout=1200) as res:
        return json.load(res)


def summarize(runs):
    """Per-language paired counts. Each family appears once within a language."""
    summary = []
    for language in sorted({r["case"]["language"] for r in runs}):
        part = [r for r in runs if r["case"]["language"] == language]
        for index, condition in [(1, "clean"), (2, "noisy")]:
            outcomes = [r["results"][index] for r in part]
            n = len(outcomes)
            ref_pass = sum(r["results"][0]["passed"] for r in part)
            losses = sum(o["lost"] for o in outcomes)
            gains = sum(o["recovered"] for o in outcomes)
            # Paired bootstrap. Resample the case differences, never individual turns.
            delta = [int(o["recovered"]) - int(o["lost"]) for o in outcomes]
            rng = random.Random(43)
            draws = sorted(mean(rng.choices(delta, k=n)) for _ in range(2000)) if n >= 10 else []
            summary.append(dict(language=language, condition=condition, n=n, initial_pass=sum(r["initial_ok"] for r in part),
                                reference_pass=ref_pass, task_pass=sum(o["passed"] for o in outcomes),
                                lost=losses, recovered=gains, loss_given_reference_pass=losses/ref_pass if ref_pass else None,
                                change_in_success=mean(delta), exploratory_interval=[draws[49],draws[1949]] if draws else None,
                                pooled_wer=sum(o["metrics"]["word_edits"] for o in outcomes) /
                                sum(o["metrics"]["reference_words"] for o in outcomes),
                                field_errors=dict(Counter(k for o in outcomes for k in o["errors"]))))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=["rules","ollama"], default="rules")
    parser.add_argument("--model")
    parser.add_argument("--recordings", type=Path, help="Folder containing <case-id>.wav. Omit for synthetic English.")
    parser.add_argument("--background", type=Path)
    parser.add_argument("--language", nargs="+", choices=["English","Hinglish","Hindi"], default=["English"])
    parser.add_argument("--snr", type=int, default=10, choices=range(31), metavar="0..30")
    parser.add_argument("--limit", type=int, default=60, choices=range(1,61), metavar="1..60")
    parser.add_argument("--out", type=Path, required=True, help="Use a new directory for each experiment.")
    args = parser.parse_args()
    if not args.recordings and args.language != ["English"]:
        parser.error("For non-English cases supply human WAV files with --recordings.")
    config = request("/cases")
    cases = [c for c in config["cases"] if c["language"] in args.language][:args.limit]
    model = (args.model or config["default_model"]) if args.engine == "ollama" else None
    if model and model not in config["models"]:
        parser.error("Choose an installed Ollama model.")
    if args.background and not args.background.is_file():
        parser.error("Missing background WAV.")
    plan = dict(protocol=config["protocol"], engine=args.engine, model=model, snr=args.snr,
                source="recording" if args.recordings else "piper", recognizer=config["whisper"],
                cases=[c["id"] for c in cases])
    import hashlib
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest() if path and path.is_file() else None
    plan["background_hash"] = digest(args.background)
    if args.recordings:
        plan["clip_hashes"] = {c["id"]:digest(args.recordings/(c["id"]+".wav")) for c in cases}
        missing = [k for k,v in plan["clip_hashes"].items() if v is None]
        if missing:
            parser.error("Missing WAV recordings for " + ", ".join(missing))
    args.out.mkdir(exist_ok=True, parents=True)
    def save(path, value):
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
    manifest = args.out/"plan.json"
    if manifest.exists():
        if json.loads(manifest.read_text(encoding="utf-8")) != plan:
            parser.error("This directory contains a different experiment. Choose another --out.")
    elif any(args.out.iterdir()):
        parser.error("Use an empty output directory.")
    save(manifest, plan)
    runs, failed = [], []
    for i, case in enumerate(cases, 1):
        key = case["id"]
        path = args.out/(key+".json")
        try:
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
            else:
                files = {}
                if args.recordings:
                    files["clip"] = args.recordings/(key+".wav")
                if args.background:
                    files["background"] = args.background
                fields = dict(case_id=key, engine=args.engine, source=plan["source"], snr=args.snr)
                if model:
                    fields["model"] = model
                data = request("/speech", fields, files)
                save(path, data)
            if data["case"] != case or data["protocol"] != plan["protocol"]:
                raise ValueError("Stale script or protocol. Use a new output directory.")
            runs.append(data)
            print(i, key, [r["passed"] for r in data["results"]],flush=True)
        except (urllib.error.URLError, TimeoutError) as exc:
            failed.append(key)
            print(key, "excluded", str(exc), flush=True)
        save(args.out/"summary.json", dict(planned=len(cases), complete=len(runs), errors=failed,
                                           comparisons=summarize(runs)))
    if failed:
        raise SystemExit("Partial result. Resolve errors and rerun to retry excluded cases.")


if __name__ == "__main__":
    main()
