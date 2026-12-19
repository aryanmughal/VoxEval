"""Generate a self-contained, interactive report from a completed English Piper batch."""
import argparse
from html import escape
import json
from pathlib import Path

from backend.app.services.drive_service import match_slots, score
from scripts.drive_batch import summarize


def literal_replay(run):
    case = run["case"]
    initial = match_slots(case["domain"], case["initial"], {})
    return [score(case, match_slots(case["domain"], r["text"], initial))["passed"] for r in run["results"]]


def render(folder):
    def load(name):
        return json.loads((folder / (name + ".json")).read_text(encoding="utf-8"))
    plan = load("plan")
    if plan["source"] != "piper" or plan["engine"] != "ollama":
        raise ValueError("This shareable report accepts synthetic Ollama runs only.")
    runs = [load(case_id) for case_id in plan["cases"]]
    assert all(r["source"]["kind"] == "piper" and r["case"]["language"] == "English"
               and r["source"]["noise"] == "gaussian" and r["model"] == plan["model"] for r in runs)
    summary = summarize(runs)
    rule = [literal_replay(r) for r in runs]
    numbers = [sum(r["results"][i]["passed"] for r in runs) for i in range(3)]
    rules = [sum(row[i] for row in rule) for i in range(3)]
    labels = ["Reference text", "Clean speech", "Added noise"]
    n = len(runs)
    cards = ""
    for i, label in enumerate(labels):
        note = "Written correction" if i == 0 else f'{summary[i-1]["pooled_wer"]:.1%} pooled word error rate'
        cards += f"""<article><h2>{label}</h2><b>{numbers[i]}<small> / {n} passed</small></b>
        <div class="bar"><div style="width:{100*numbers[i]/n}%"></div></div><p>{note}</p>
        <small>Literal rules passed {rules[i]} / {n}</small></article>"""
    body = ""
    def fields(state):
        return " · ".join(escape(k+" = "+str(v if v is not None else "unknown")) for k,v in state.items())
    def mark(ok):
        return '<span class="pass">Pass</span>' if ok else '<span class="fail">Fail</span>'
    for r, literal in zip(runs,rule):
        c = r["case"]
        failed = any(not a["passed"] for a in r["results"])
        label = escape(c["family"].replace("-", " ").capitalize())
        category = "reference" if not r["results"][0]["passed"] else "loss" if failed else "stable"
        body += f'<details data-kind="{category}"><summary><strong>{label}</strong>'
        body += "".join(mark(a["passed"]) for a in r["results"]) + "</summary>"
        body += f'<div class="inner"><p><strong>First request</strong> · {escape(c["initial"])}</p><p>First state · {fields(r["initial_state"])}</p><p>Target after correction · {fields(c["expected"])}</p>'
        for i, row in enumerate(r["results"]):
            body += f'<div class="quote"><strong>{labels[i]}</strong> · {escape(row["text"]) or "No speech"}<p>{fields(row["state"])}</p><small>Model {mark(row["passed"])} &nbsp; Literal rules {mark(literal[i])} &nbsp; Word edits {row["metrics"]["word_edits"]} / {row["metrics"]["reference_words"]}</small></div>'
        body += "</div></details>"
    template = (Path(__file__).with_name("drive_template.html")).read_text(encoding="utf-8")
    tokens = {"MODEL":escape(plan["model"]), "N":str(n), "ASR":escape(plan["recognizer"]),
              "SNR":str(plan["snr"]), "CARDS":cards,"BODY":body,
              "BASE":str(numbers[0]), "LOST":str(summary[1]["lost"]), "CLEAN":str(summary[0]["lost"])}
    for key, value in tokens.items():
        template = template.replace("{{"+key+"}}", value)
    return template


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--output", type=Path, default=Path("frontend/public/drive-pilot.html"))
    args = parser.parse_args()
    args.output.write_text(render(args.folder), encoding="utf-8")
