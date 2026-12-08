from __future__ import annotations

from typing import Any

POMODORO_DEFAULT_MINUTES = 25
POMODORO_DEFAULT_SECONDS = POMODORO_DEFAULT_MINUTES * 60


def _ensure_subjects(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    if not isinstance(data, dict):
        raise ValueError("Data format error")
    subjects = data.get("subjects")
    if not isinstance(subjects, dict):
        subjects = {}
        data["subjects"] = subjects
    return subjects


def _find_note(subject_data: dict[str, Any], title: str) -> dict[str, Any] | None:
    notes = subject_data.get("notes", [])
    if not isinstance(notes, list):
        return None
    for note in notes:
        if isinstance(note, dict) and note.get("title") == title:
            return note
    return None


def get_subject_names(data: dict[str, Any]) -> list[str]:
    return sorted(_ensure_subjects(data).keys(), key=str.lower)


def add_subject(data: dict[str, Any], name: str) -> tuple[bool, str]:
    clean_name = name.strip() if isinstance(name, str) else ""
    if not clean_name:
        return False, "Subject name cannot be blank."

    subjects = _ensure_subjects(data)
    if clean_name in subjects:
        return False, f'Subject "{clean_name}" already exists.'

    subjects[clean_name] = {"minutes": 0, "podomoros": 0, "notes": []}
    return True, f'Subject "{clean_name}" added.'


def delete_subject(data: dict[str, Any], name: str) -> tuple[bool, str]:
    clean_name = name.strip() if isinstance(name, str) else ""
    subjects = _ensure_subjects(data)
    if not clean_name or clean_name not in subjects:
        return False, "Please select a subject to delete."

    del subjects[clean_name]
    return True, f'Subject "{clean_name}" deleted.'


def get_subject_list_with_counts(data: dict[str, Any]) -> list[dict[str, Any]]:
    subjects = _ensure_subjects(data)
    result: list[dict[str, Any]] = []
    for name, info in subjects.items():
        notes = info.get("notes", [])
        try:
            minutes = int(info.get("minutes", 0))
        except (TypeError, ValueError):
            minutes = 0
        try:
            podomoros = int(info.get("podomoros", info.get("pomodoros", 0)))
        except (TypeError, ValueError):
            podomoros = 0
        result.append({
            "subject": name,
            "note_count": len(notes) if isinstance(notes, list) else 0,
            "minutes": minutes,
            "podomoros": podomoros,
        })
    return sorted(result, key=lambda item: str(item["subject"]).lower())


def complete_pomodoro(
    data: dict[str, Any],
    subject_name: str,
    minutes: int = POMODORO_DEFAULT_MINUTES,
) -> tuple[bool, str]:
    clean_name = subject_name.strip() if isinstance(subject_name, str) else ""
    subjects = _ensure_subjects(data)
    if not clean_name or clean_name not in subjects:
        return False, "Please select a subject first."

    added_minutes = max(1, int(minutes))
    subject_info = subjects[clean_name]
    subject_info["minutes"] = int(subject_info.get("minutes", 0)) + added_minutes
    subject_info["podomoros"] = int(subject_info.get("podomoros", subject_info.get("pomodoros", 0))) + 1
    return True, "Pomodoro completed!"


def format_countdown(total_seconds: int) -> str:
    clamped = max(0, int(total_seconds))
    minutes, seconds = divmod(clamped, 60)
    return f"{minutes:02d}:{seconds:02d}"


def add_note(data: dict[str, Any], subject_name: str, title: str, content: str = "") -> tuple[bool, str]:
    subjects = _ensure_subjects(data)
    clean_subject = subject_name.strip() if isinstance(subject_name, str) else ""
    if not clean_subject or clean_subject not in subjects:
        return False, "Please add and select a subject."

    clean_title = title.strip() if isinstance(title, str) else ""
    if not clean_title:
        return False, "Note title cannot be blank."

    subject_info = subjects[clean_subject]
    if _find_note(subject_info, clean_title) is not None:
        return False, f'A note titled "{clean_title}" already exists.'

    notes = subject_info.setdefault("notes", [])
    if not isinstance(notes, list):
        notes = []
        subject_info["notes"] = notes
    notes.append({
        "title": clean_title,
        "content": content if isinstance(content, str) else "",
        "images": [],
    })
    return True, f'Note "{clean_title}" added.'


def delete_note(data: dict[str, Any], subject_name: str, title: str) -> tuple[bool, str]:
    subjects = _ensure_subjects(data)
    clean_subject = subject_name.strip() if isinstance(subject_name, str) else ""
    if not clean_subject or clean_subject not in subjects:
        return False, "Please select a valid subject."

    clean_title = title.strip() if isinstance(title, str) else ""
    if not clean_title:
        return False, "Please select a note to delete."

    notes = subjects[clean_subject].get("notes", [])
    if not isinstance(notes, list):
        return False, "Note not found."
    for index, note in enumerate(notes):
        if isinstance(note, dict) and note.get("title") == clean_title:
            notes.pop(index)
            return True, f'Note "{clean_title}" deleted.'
    return False, f'Note "{clean_title}" not found.'


def update_note(data: dict[str, Any], subject_name: str, title: str, content: str) -> tuple[bool, str]:
    subjects = _ensure_subjects(data)
    clean_subject = subject_name.strip() if isinstance(subject_name, str) else ""
    if not clean_subject or clean_subject not in subjects:
        return False, "Please select a valid subject."

    clean_title = title.strip() if isinstance(title, str) else ""
    if not clean_title:
        return False, "Please select a note to save."

    note = _find_note(subjects[clean_subject], clean_title)
    if note is None:
        return False, f'Note "{clean_title}" not found.'

    note["content"] = content if isinstance(content, str) else ""
    return True, f'Note "{clean_title}" saved.'


def add_note_image(
    data: dict[str, Any],
    subject_name: str,
    title: str,
    image_path: str,
) -> tuple[bool, str]:
    subjects = _ensure_subjects(data)
    clean_subject = subject_name.strip() if isinstance(subject_name, str) else ""
    if not clean_subject or clean_subject not in subjects:
        return False, "Please select a valid subject."

    clean_title = title.strip() if isinstance(title, str) else ""
    clean_image = image_path.strip() if isinstance(image_path, str) else ""
    if not clean_title:
        return False, "Please select a note."
    if not clean_image:
        return False, "The image path is invalid."

    note = _find_note(subjects[clean_subject], clean_title)
    if note is None:
        return False, f'Note "{clean_title}" not found.'

    images = note.setdefault("images", [])
    if not isinstance(images, list):
        images = []
        note["images"] = images
    images.append(clean_image)
    return True, f'Image added to "{clean_title}".'


def get_notes_for_subject(data: dict[str, Any], subject_name: str) -> list[dict[str, Any]]:
    subjects = _ensure_subjects(data)
    clean_subject = subject_name.strip() if isinstance(subject_name, str) else ""
    if clean_subject not in subjects:
        return []
    notes = subjects[clean_subject].get("notes", [])
    return list(notes) if isinstance(notes, list) else []


def get_note(data: dict[str, Any], subject_name: str, title: str) -> dict[str, Any] | None:
    subjects = _ensure_subjects(data)
    clean_subject = subject_name.strip() if isinstance(subject_name, str) else ""
    if clean_subject not in subjects:
        return None
    return _find_note(subjects[clean_subject], title)


def get_total_minutes(data: dict[str, Any]) -> int:
    subjects = _ensure_subjects(data)
    total = 0
    for info in subjects.values():
        try:
            total += max(0, int(info.get("minutes", 0)))
        except (TypeError, ValueError):
            pass
    return total


def get_total_pomodoros(data: dict[str, Any]) -> int:
    subjects = _ensure_subjects(data)
    total = 0
    for info in subjects.values():
        try:
            total += max(0, int(info.get("podomoros", info.get("pomodoros", 0))))
        except (TypeError, ValueError):
            pass
    return total


def get_ranking(data: dict[str, Any]) -> list[dict[str, Any]]:
    items = get_subject_list_with_counts(data)
    items.sort(key=lambda item: (-item["minutes"], -item["podomoros"], str(item["subject"]).lower()))
    return items
