from __future__ import annotations

import json
import os
import shutil
import uuid
from typing import Any

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA_PATH = os.path.join(BASE_DIR, "study_data.json")
DEFAULT_IMAGES_DIR = os.path.join(BASE_DIR, "images")
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def default_data() -> dict[str, Any]:
    return {"subjects": {}}


def ensure_images_dir(images_dir: str | None = None) -> str:
    target = images_dir if images_dir is not None else DEFAULT_IMAGES_DIR
    os.makedirs(target, exist_ok=True)
    return target


def _normalize_note(note: Any) -> dict[str, Any] | None:
    if not isinstance(note, dict):
        return None
    title = str(note.get("title", "")).strip()
    if not title:
        return None

    content = note.get("content", "")
    if not isinstance(content, str):
        content = str(content)

    images: list[str] = []
    raw_images = note.get("images", [])
    if isinstance(raw_images, list):
        for image in raw_images:
            if isinstance(image, str) and image.strip():
                images.append(image.strip().replace("\\", "/"))

    return {"title": title, "content": content, "images": images}


def _normalize_data(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict) or not isinstance(raw.get("subjects"), dict):
        return default_data()

    normalized_subjects: dict[str, dict[str, Any]] = {}
    for name, info in raw["subjects"].items():
        if not isinstance(name, str) or not name.strip() or not isinstance(info, dict):
            continue

        try:
            minutes = max(0, int(info.get("minutes", 0)))
        except (ValueError, TypeError):
            minutes = 0

        try:
            podomoros = max(0, int(info.get("podomoros", info.get("pomodoros", 0))))
        except (ValueError, TypeError):
            podomoros = 0

        notes: list[dict[str, Any]] = []
        seen_titles: set[str] = set()
        raw_notes = info.get("notes", [])
        if isinstance(raw_notes, list):
            for item in raw_notes:
                normalized_note = _normalize_note(item)
                if normalized_note and normalized_note["title"] not in seen_titles:
                    seen_titles.add(normalized_note["title"])
                    notes.append(normalized_note)

        normalized_subjects[name.strip()] = {
            "minutes": minutes,
            "podomoros": podomoros,
            "notes": notes,
        }

    return {"subjects": normalized_subjects}


def load_data(filepath: str | None = None, images_dir: str | None = None) -> dict[str, Any]:
    target_file = filepath if filepath is not None else DEFAULT_DATA_PATH
    ensure_images_dir(images_dir)

    if not os.path.exists(target_file):
        initial_data = default_data()
        save_data(initial_data, filepath=target_file)
        return initial_data

    try:
        with open(target_file, "r", encoding="utf-8") as file:
            raw = json.load(file)
    except (OSError, json.JSONDecodeError, ValueError):
        return default_data()

    return _normalize_data(raw)


def save_data(data_to_save: dict[str, Any], filepath: str | None = None) -> bool:
    target_file = filepath if filepath is not None else DEFAULT_DATA_PATH
    try:
        parent = os.path.dirname(os.path.abspath(target_file))
        if parent:
            os.makedirs(parent, exist_ok=True)
        temp_path = f"{target_file}.tmp"
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data_to_save, file, ensure_ascii=False, indent=2)
        os.replace(temp_path, target_file)
        return True
    except (OSError, TypeError, ValueError):
        return False


def save_image(source_path: str, images_dir: str | None = None) -> str:
    if not source_path or not isinstance(source_path, str):
        raise ValueError("Invalid source path")
    if not os.path.isfile(source_path):
        raise ValueError("Source path does not point to a valid file")

    _, ext = os.path.splitext(source_path)
    ext_lower = ext.lower()
    if ext_lower not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(f"Unsupported image extension: {ext}")

    target_images_dir = ensure_images_dir(images_dir)
    file_name = f"{uuid.uuid4().hex[:12]}{ext_lower}"
    destination = os.path.join(target_images_dir, file_name)
    shutil.copy2(source_path, destination)
    return os.path.join("images", file_name).replace("\\", "/")


def resolve_image_path(relative_or_abs_path: str, base_dir: str | None = None) -> str:
    if os.path.isabs(relative_or_abs_path):
        return relative_or_abs_path
    root = base_dir if base_dir is not None else BASE_DIR
    return os.path.join(root, os.path.normpath(relative_or_abs_path))
