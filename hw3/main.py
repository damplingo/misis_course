# === ВАРИАНТ ===
# ДЗ3 · вариант для: damplingo
# Логи — в папке hw3/logs/ (их создал hw_variant.py). Файл <сервер>.log пишет сервер <сервер>.
# SERVER_TIMEZONES: сервер -> часовой пояс, где он стоит (имя для zoneinfo.ZoneInfo).
# Время в строке без пояса (без Z и без +03:00) — местное время сервера в этом поясе.
SERVER_TIMEZONES = {
    "cdn": "Europe/Lisbon",
    "gateway": "Asia/Tokyo",
    "orders": "America/New_York",
    "search": "UTC",
    "worker": "Europe/Madrid",
}
# === КОНЕЦ ВАРИАНТА ===
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class LogEvent:
    moment_utc: datetime
    file: str
    line_no: int
    level: str
    message: str


LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
bad_lines: list[dict[str, str | int]] = []
levels: dict[str, int] = {level: 0 for level in LEVELS}
events: list[LogEvent] = []
moscow_zone = ZoneInfo("Europe/Moscow")
errors_by_hour_msk: dict[str, int] = {f"{hour:02d}": 0 for hour in range(24)}
error_counts: dict[str, int] = {}


def read_log(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1251")


def parse_log_line(line: str) -> tuple[datetime, str, str]:
    """Разбирает строку вида '2026-10-25 02:30:00 | ERROR | Нет связи с базой'."""
    parts = line.strip().split(" | ", maxsplit=2)
    if len(parts) != 3:
        raise ValueError(f"ожидал 3 части через ' | ', а нашёл {len(parts)}")
    moment_text, level, message = parts
    if level not in LEVELS:
        raise ValueError(f"неизвестный уровень {level!r}")
    if "T" not in moment_text and " " not in moment_text:
        raise ValueError(f"ожидала 'T' или пробел между датой и временем: {moment_text!r}")
    moment = datetime.fromisoformat(moment_text)
    return moment, level, message

def parse_log_file(path: Path, lines: list[str]) -> None:
    previous_utc = None
    for line_no, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            moment, level, message = parse_log_line(line)
        except ValueError as error:
            print(f"{path.name}, строка {line_no}: {error}")
            bad_lines.append({
                "file": path.name,
                "line_no": line_no,
                "reason": str(error),
            })
        else:
            levels[level] += 1
            if moment.tzinfo is None:
                server_zone = ZoneInfo(SERVER_TIMEZONES[path.stem])
                local_time = moment.replace(tzinfo=server_zone)
                moment_utc = local_time.astimezone(timezone.utc)
                if previous_utc is not None and moment_utc < previous_utc:
                    # Первый проход двойного часа нарушил бы порядок записей.
                    second_utc = local_time.replace(fold=1).astimezone(timezone.utc)
                    if second_utc > moment_utc:
                        moment_utc = second_utc
            else:
                moment_utc = moment.astimezone(timezone.utc)

            events.append(LogEvent(moment_utc, path.name, line_no, level, message))
            previous_utc = moment_utc
            if level == "ERROR":
                hour_msk = moment_utc.astimezone(moscow_zone).strftime("%H")
                errors_by_hour_msk[hour_msk] += 1
                template = re.sub(r"\d+", "<N>", message)
                error_counts[template] = error_counts.get(template, 0) + 1


def find_longest_gap(events: list[LogEvent]) -> tuple[LogEvent, LogEvent] | None:
    ordered = sorted(events, key=lambda event: event.moment_utc)
    if len(ordered) < 2:
        return None

    best_start, best_end = ordered[0], ordered[1]
    for start, end in zip(ordered[1:], ordered[2:]):
        if end.moment_utc - start.moment_utc > best_end.moment_utc - best_start.moment_utc:
            best_start, best_end = start, end

    return best_start, best_end


class GapReport(TypedDict):
    start: str
    end: str
    seconds: int


class Report(TypedDict):
    levels: dict[str, int]
    errors_by_hour_msk: dict[str, int]
    top_errors: list[tuple[str, int]]
    longest_gap: GapReport | None
    bad_lines: list[dict[str, str | int]]


def build_report(
    levels: dict[str, int],
    errors_by_hour_msk: dict[str, int],
    error_counts: dict[str, int],
    gap_events: tuple[LogEvent, LogEvent] | None,
    bad_lines: list[dict[str, str | int]],
) -> Report:
    top_errors = sorted(error_counts.items(), key=lambda item: (-item[1], item[0]))[:5]
    longest_gap: GapReport | None = None
    if gap_events is not None:
        start_event, end_event = gap_events
        start, end = start_event.moment_utc, end_event.moment_utc
        longest_gap = {
            "start": start.astimezone(moscow_zone).isoformat(),
            "end": end.astimezone(moscow_zone).isoformat(),
            "seconds": int((end - start).total_seconds()),
        }

    return {
        "levels": dict(sorted(levels.items())),
        "errors_by_hour_msk": errors_by_hour_msk,
        "top_errors": top_errors,
        "longest_gap": longest_gap,
        "bad_lines": bad_lines,
    }

def format_text_report(report: Report, gap_events: tuple[LogEvent, LogEvent] | None) -> str:
    lines = ["Отчёт по серверным логам", "", "Самый длинный промежуток без записей:"]
    gap = report["longest_gap"]
    if gap is None or gap_events is None:
        lines.append("  Меньше двух корректных записей.")
    else:
        hours, remainder = divmod(gap["seconds"], 3600)
        minutes, seconds = divmod(remainder, 60)
        start = gap["start"].replace("T", " ")
        end = gap["end"].replace("T", " ")
        for label, moment, event in zip(("Начало", "Конец"), (start, end), gap_events):
            lines.append(f"  {label} (МСК): {moment}")
            lines.append(f"    {event.file}, строка {event.line_no} | {event.level} | {event.message}")
        lines.append(f"  Длительность: {hours} ч {minutes} мин {seconds} с")

    lines.extend(["", "Записи по уровням:"])
    for level, count in report["levels"].items():
        lines.append(f"  {level}: {count}")

    lines.extend(["", "Ошибки ERROR по часам (МСК):"])
    for hour, count in report["errors_by_hour_msk"].items():
        lines.append(f"  {hour}:00 — {count}")

    lines.extend(["", "Топ-5 шаблонов ошибок:"])
    if not report["top_errors"]:
        lines.append("  Ошибок ERROR нет.")
    for rank, (template, count) in enumerate(report["top_errors"], start=1):
        lines.append(f"  {rank}. {template} — {count}")

    lines.extend(["", f"Битые строки ({len(report['bad_lines'])}):"])
    if not report["bad_lines"]:
        lines.append("  Битых строк нет.")
    for entry in report["bad_lines"]:
        lines.append(f"  {entry['file']}, строка {entry['line_no']}: {entry['reason']}")

    return "\n".join(lines) + "\n"

logs_dir = Path(__file__).resolve().parent / "logs"
for path in sorted(logs_dir.glob("*.log")):
    parse_log_file(path, read_log(path).splitlines())

gap_events = find_longest_gap(events)
report = build_report(levels, errors_by_hour_msk, error_counts, gap_events, bad_lines)
with (logs_dir.parent / "report.json").open("w", encoding="utf-8") as report_file:
    json.dump(report, report_file, ensure_ascii=False, indent=2)
    report_file.write("\n")
(logs_dir.parent / "report.txt").write_text(format_text_report(report, gap_events), encoding="utf-8")