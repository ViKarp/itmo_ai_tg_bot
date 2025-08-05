#!/usr/bin/env python3
"""
Вспомогательный скрипт для получения информации о магистерских программах
«Искусственный интеллект» и «Управление ИИ‑продуктами» с сайта abit.itmo.ru.

Сайт abit.itmo.ru построен на Next.js и подгружает данные динамически через
внутренние API. В условиях выполнения задачи прямой доступ к этим API
ограничен, поэтому данный скрипт демонстрирует, как можно попытаться
распарсить статическую HTML‑страницу, и при неудаче воспользоваться заранее
подготовленным JSON‑файлом.
"""

import json
import os
import re
from typing import Any, Dict, Optional

import requests
from bs4 import BeautifulSoup


HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(HERE, "data", "study_plans.json")


def load_fallback() -> Dict[str, Any]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_program_page(url: str) -> Optional[Dict[str, Any]]:
    """
    Пытается скачать и распарсить страницу программы. Возвращает None при
    любой ошибке.
    """
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
    except Exception:
        return None
    soup = BeautifulSoup(resp.text, "html.parser")
    data: Dict[str, Any] = {}

    text = soup.get_text(separator="\n")
    # Удаляем множественные пробелы
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    # Паттерны для основных параметров
    patterns = {
        "mode": re.compile(r"форма обучения\s*([А-Яа-яA-Za-z\s]+)", re.IGNORECASE),
        "duration": re.compile(r"длительность\s*([\d\s]+(?:год|года))", re.IGNORECASE),
        "language": re.compile(r"язык обучения\s*([А-Яа-яA-Za-z\s]+)", re.IGNORECASE),
        "cost": re.compile(r"стоимость[\s\S]*?(\d+[\s\d]*₽)", re.IGNORECASE),
        "dorm": re.compile(r"общежитие\s*(да|нет)", re.IGNORECASE),
        "military": re.compile(r"военный учебный центр\s*(да|нет)", re.IGNORECASE),
        "accreditation": re.compile(r"гос\.\s*аккредитация\s*(да|нет)", re.IGNORECASE)
    }
    joined = "\n".join(lines)
    for key, pat in patterns.items():
        m = pat.search(joined)
        if m:
            data[key] = m.group(1).strip()

    return data if data else None


def get_program_data(slug: str) -> Dict[str, Any]:
    """
    Загружает данные о программе по slug. Если парсинг не удался,
    возвращает данные из локального JSON.
    """
    url = f"https://abit.itmo.ru/program/master/{slug}"
    parsed = parse_program_page(url)
    fallback = load_fallback()
    key = "ai" if slug == "ai" else "ai_product"
    if parsed:
        # Объединим распарсенные данные с fallback, чтобы сохранить описание,
        # карьерные роли и список курсов.
        merged = fallback.get(key, {}).copy()

        if "mode" in parsed:
            merged["mode"] = parsed["mode"]
        if "duration" in parsed:
            merged["duration"] = parsed["duration"]
        if "language" in parsed:
            merged["language"] = parsed["language"]
        if "cost" in parsed:
            merged["cost_per_year"] = parsed["cost"]
        if "dorm" in parsed:
            merged["dorm"] = parsed["dorm"]
        if "military" in parsed:
            merged["military_training"] = parsed["military"]
        if "accreditation" in parsed:
            merged["accreditation"] = parsed["accreditation"]
        return merged
    else:
        return fallback.get(key, {})


def main() -> None:
    """Выполняет загрузку данных для обеих программ и печатает их."""
    for slug in ["ai", "ai_product"]:
        data = get_program_data(slug)
        print(f"\nДанные для {slug}:")
        print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()