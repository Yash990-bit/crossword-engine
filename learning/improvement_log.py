from __future__ import annotations

from pathlib import Path

from schemas.evaluation import ImprovementLogEntry


class ImprovementLogger:
    def __init__(self, path: str | Path = "logs/improvement_log.jsonl") -> None:
        self.path = Path(path)

    def load_entries(self) -> list[ImprovementLogEntry]:
        if not self.path.is_file():
            return []
        entries: list[ImprovementLogEntry] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                entries.append(ImprovementLogEntry.model_validate_json(line))
        return entries

    def has_evaluation(self, evaluation_id: str) -> bool:
        return any(e.evaluation_id == evaluation_id for e in self.load_entries())

    def append(self, entry: ImprovementLogEntry) -> None:
        if self.has_evaluation(entry.evaluation_id):
            raise ValueError(f"Duplicate evaluation_id in improvement log: {entry.evaluation_id}")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = entry.model_dump_json() + "\n"
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(line)

    def render_markdown(self) -> str:
        entries = self.load_entries()
        if not entries:
            return "# Improvement Log\n\nNo rounds recorded yet.\n"
        lines = [
            "# Improvement Log",
            "",
            "| Eval ID | Date | Sports | Ent | CA | Status | Update | Rev |",
            "|---|---|---:|---:|---:|---|---|---|",
        ]
        for e in entries:
            sp = e.persona_solved.get("sports_fan", 0)
            ent = e.persona_solved.get("entertainment_fan", 0)
            ca = e.persona_solved.get("current_affairs_fan", 0)
            rev = f"{e.previous_revision}->{e.new_revision}"
            lines.append(
                f"| {e.evaluation_id} | {e.news_date.isoformat()} | {sp} | {ent} | {ca} | "
                f"{e.overall_status} | {e.update_applied} | {rev} |"
            )
        any_lessons = any(e.lessons_learned for e in entries)
        if any_lessons:
            lines.extend(["", "## Lessons Learned Per Round", ""])
            for e in entries:
                if e.lessons_learned:
                    lines.append(f"### {e.evaluation_id} ({e.news_date.isoformat()})")
                    for lesson in e.lessons_learned:
                        lines.append(f"- {lesson}")
        return "\n".join(lines) + "\n"
