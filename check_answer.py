from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional



DEFAULT_ANSWER_KEY: Dict[int, Set[str]] = {
    1: {"D"},
    2: {"B"},
    3: {"D"},
    4: {"A", "C"},
    5: {"E"},
    6: {"B"},
    7: {"C"},
    8: {"B"},
    9: {"C"},
    10: {"B"},
    11: {"C"},
    12: {"B"},
    13: {"D"},
    14: {"A", "D"},
    15: {"B"},
    16: {"A"},
    17: {"C"},
    18: {"C"},
    19: {"C"},
    20: {"B"},
    21: {"B"},
    22: {"A", "B", "C"},
    23: {"A"},
    24: {"C"},
    25: {"D"},
}

ANSWER_KEY_FILE = Path("module9_answer_key.json")
OUTPUT_DIR = Path("grading_results")


def save_default_answer_key(path: Path) -> None:
    """Write answer key to JSON so it can be edited without changing code."""
    serializable = {str(k): sorted(v) for k, v in DEFAULT_ANSWER_KEY.items()}
    path.write_text(json.dumps(serializable, indent=2), encoding="utf-8")


def load_answer_key(path: Path) -> Dict[int, Set[str]]:
    """
    Load answer key from JSON if it exists; otherwise create it from default.
    JSON format:
    {
        "1": ["D"],
        "4": ["A", "C"]
    }
    """
    if not path.exists():
        save_default_answer_key(path)
        return DEFAULT_ANSWER_KEY.copy()

    raw = json.loads(path.read_text(encoding="utf-8"))
    answer_key: Dict[int, Set[str]] = {}
    for k, v in raw.items():
        answer_key[int(k)] = {str(item).strip().upper() for item in v}
    return answer_key


def normalize_answer_token(token: str) -> str:
    """Convert tokens like 'a,' or 'D.' to 'A' or 'D'."""
    return token.strip().upper().strip(".,;:")



def parse_line(line: str):
    """
    format:
    1. D
    2. A, B, C

    Rules:
    - Must use "1. " (dot + space)
    - Answers must be separated by commas
    - Case-insensitive
    """

    line = line.strip()
    
    if not line:
        return None

    # regex:
    # 1. D
    # 2. A, B, C
    match = re.fullmatch(r"(\d{1,2})\.\s*([A-Za-z](?:\s*,\s*[A-Za-z])*)", line)

    if not match:
        raise ValueError(f"Invalid format: '{line}'")

    qnum = int(match.group(1))
    answers_raw = match.group(2)

    # Split by comma ONLY
    answers = {a.strip().upper() for a in answers_raw.split(",")}

    # Validate letters
    for a in answers:
        if a not in {"A", "B", "C", "D", "E"}:
            raise ValueError(f"Invalid answer '{a}' in line: '{line}'")

    return qnum, answers


def read_student_answers(file_path):
    student_answers = {}

    for line_num, raw_line in enumerate(open(file_path, encoding="utf-8"), 1):
        try:
            parsed = parse_line(raw_line)

            # Skip empty lines safely
            if parsed is None:
                continue

            qnum, answers = parsed
            student_answers[qnum] = answers

        except ValueError as e:
            print(f"[FORMAT ERROR] {file_path.name} (line {line_num}): {e}")

    return student_answers


QUESTION_POINTS = 4
PARTIAL_PER_OPTION = 1.5
    
    
def grade_file(file_path: Path, answer_key: Dict[int, Set[str]]) -> Tuple[int, List[dict]]:
    """
    Grade one student file.
    Returns:
      (score, detailed_rows)
    """
    

    score = 0
    rows = []

    student_answers = read_student_answers(file_path)
    # rows: List[dict] = []
    

    for qnum in sorted(answer_key):
        expected = answer_key[qnum]
        got = student_answers.get(qnum, set())

    #  Count correct selections
        correct_selected = len(got & expected)

    #  Compute partial score
        
        total_correct_options = len(expected)

        question_score = (correct_selected / total_correct_options) * QUESTION_POINTS

    #  Cap at max points per question
        question_score = min(question_score, QUESTION_POINTS)

        score += question_score
        
        
        rows.append({
        "question": qnum,
        "expected": " ".join(sorted(expected)),
        "student": " ".join(sorted(got)) if got else "",
        "score": round(question_score, 2),
        "correct": "Yes" if question_score == QUESTION_POINTS else "No"
})

        
    return score, rows


def write_report(student_file: Path, score: int, rows: List[dict], answer_key: Dict[int, Set[str]]) -> None:
    """
    Write per-student CSV report and a small text summary.
    """
    OUTPUT_DIR.mkdir(exist_ok=True)

    report_csv = OUTPUT_DIR / f"{student_file.stem}_report.csv"
    report_txt = OUTPUT_DIR / f"{student_file.stem}_summary.txt"

    with report_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["question", "expected", "student", "score", "correct"])
        writer.writeheader()
        writer.writerows(rows)

    
    total = len(answer_key) * QUESTION_POINTS  # = 100
    missing_questions = [str(q) for q in sorted(answer_key) if all(r["question"] != q for r in rows)]
    wrong_questions = [str(r["question"]) for r in rows if r["score"] < QUESTION_POINTS]
    
    report_txt.write_text(
        (
            f"Student file: {student_file.name}\n"
            f"Score: {score}/{total}\n"
            f"Missing questions: {', '.join(missing_questions) if missing_questions else 'None'}\n"
            f"Wrong questions: {', '.join(wrong_questions) if wrong_questions else 'None'}\n"
        ),
        encoding="utf-8",
    )


def grade_folder(folder: Path, answer_key: Dict[int, Set[str]]) -> None:
    """
    Grade every .txt file in a folder.
    """
    if not folder.exists() or not folder.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")

    txt_files = sorted(folder.glob("*.txt"))
    if not txt_files:
        print(f"No .txt files found in: {folder}")
        return

    summary_rows = []

    for student_file in txt_files:
        score, rows = grade_file(student_file, answer_key)
        write_report(student_file, score, rows, answer_key)
        summary_rows.append(
            {
                "file": student_file.name,
                
                "score": round(score, 2),
                "total": len(answer_key) * QUESTION_POINTS,
                "percent": round((score / (len(answer_key) * QUESTION_POINTS)) * 100, 2),


            }
        )
        print(f"{student_file.name}: {round(score,2)}/{len(answer_key)*QUESTION_POINTS}")
        

    summary_csv = OUTPUT_DIR / "class_summary.csv"
    with summary_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["file", "score", "total", "percent"])
        writer.writeheader()
        writer.writerows(summary_rows)

    print(f"\nReports saved to: {OUTPUT_DIR.resolve()}")


def main() -> None:
    
    answer_key = load_answer_key(ANSWER_KEY_FILE)

    if len(sys.argv) >= 2:
        folder = Path(sys.argv[1])
    else:
        folder_input = input("Enter the folder path containing student .txt files: ").strip()
        folder = Path(folder_input)

    grade_folder(folder, answer_key)


if __name__ == "__main__":
    main()