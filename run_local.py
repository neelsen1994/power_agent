"""Run your agent on a few questions on your own computer. Nothing is submitted.

    python run_local.py --list            show all 20 questions
    python run_local.py 2d83110e          run one question (start of its task_id)
    python run_local.py 2d83110e 6f37996b run several
"""
import json
import os
import sys
from pathlib import Path

import requests

API_URL = os.getenv("GAIA_API_URL", "https://agents-course-unit4-scoring.hf.space")
QUESTIONS = Path("questions.json")
ANSWERS = Path("answers.json")


def load_questions():
    if not QUESTIONS.exists():  # download once, then reuse
        response = requests.get(f"{API_URL}/questions", timeout=30)
        response.raise_for_status()
        QUESTIONS.write_text(json.dumps(response.json(), indent=2, ensure_ascii=False), encoding="utf-8")
    return json.loads(QUESTIONS.read_text(encoding="utf-8"))


def main():
    questions = load_questions()
    wanted = sys.argv[1:]

    if not wanted or wanted == ["--list"]:
        for q in questions:
            print(q["task_id"][:8], "|", q["file_name"] or "no file", "|", q["question"][:80].replace("\n", " "))
        return

    from agent import GaiaAgent

    agent = GaiaAgent()
    answers = json.loads(ANSWERS.read_text(encoding="utf-8")) if ANSWERS.exists() else {}
    for q in questions:
        if not q["task_id"].startswith(tuple(wanted)):
            continue
        try:
            answers[q["task_id"]] = agent(q["question"])
        except Exception as error:  # one failure must not stop the others
            print(f"FAILED {q['task_id'][:8]}: {error}")
            continue
        ANSWERS.write_text(json.dumps(answers, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\n>>> {q['task_id'][:8]} answer: {answers[q['task_id']]!r}\n")


if __name__ == "__main__":
    main()
