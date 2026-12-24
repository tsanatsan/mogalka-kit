#!/usr/bin/env python3
"""Проверяет карточки и собирает CATALOG.md. С --check только проверяет."""
import re, sys
from pathlib import Path

AREAS = {"world": "Мир и природа", "vehicles": "Транспорт", "characters": "Персонажи", "combat": "Бой",
         "ai": "Боты", "camera": "Камеры", "input": "Управление", "net": "Сеть", "social": "Друзья и лобби",
         "audio": "Звук", "ui": "Интерфейс", "fx": "Эффекты", "tools": "Инструменты"}
STATUS = {"ready": "✅ готов, можно брать", "in-game": "📦 пока внутри игры", "in-progress": "🔨 в работе",
          "external": "🔗 живёт в другом репозитории", "retired": "🗄 больше не развиваем"}
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*$")
VERSION = re.compile(r"\d+\.\d+\.\d+$")


def head(path, need, errors):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    data = dict(re.findall(r"^(\w+):[ \t]*(.*)$", m[1], re.M)) if m else {}
    for key in need:
        if not data.get(key):
            errors.append(f"{path}: нет поля {key}")
    return data


def build(root):
    root, errors, projects, modules = Path(root), [], {}, {}
    for p in sorted((root / "projects").glob("*.md")):
        projects[p.stem] = head(p, ["title", "genre", "status"], errors)
    for area in sorted((root / "modules").iterdir()):
        if not area.is_dir():
            continue
        if area.name not in AREAS:
            errors.append(f"{area}: неизвестный раздел")
        for folder in sorted(x for x in area.iterdir() if x.is_dir()):
            if folder.name in modules:
                errors.append(f"{folder}: имя модуля уже занято")
            if not NAME.match(folder.name):
                errors.append(f"{folder}: имя пишется латиницей через дефис")
            if not (folder / "README.md").exists():
                errors.append(f"{folder}: нет README.md")
                continue
            card = head(folder / "README.md", ["title", "status", "origin", "summary"], errors)
            if card.get("status") not in STATUS:
                errors.append(f"{folder}: неизвестное состояние {card.get('status')}")
            if card.get("origin") not in projects:
                errors.append(f"{folder}: нет проекта {card.get('origin')}")
            versions = {}
            places = [folder / "base"] + sorted((folder / "variants").glob("*"))
            for v in places:
                if not v.is_dir():
                    continue
                need = ["version", "engine"] + ([] if v.name == "base" else ["from", "origin", "why"])
                if not (v / "VERSION.md").exists():
                    errors.append(f"{v}: нет VERSION.md")
                    continue
                versions[v.name] = head(v / "VERSION.md", need, errors)
                if not VERSION.match(versions[v.name].get("version", "")):
                    errors.append(f"{v}: версия пишется как 1.0.0")
                if v.name != "base" and versions[v.name].get("origin") not in projects:
                    errors.append(f"{v}: нет проекта {versions[v.name].get('origin')}")
            for name, v in versions.items():
                source = v.get("from", "").partition("@")[0]
                if name != "base" and (source not in versions or source == name):
                    errors.append(f"{folder}/variants/{name}: нет исходной версии {source}")
            if card.get("status") == "ready" and not versions:
                errors.append(f"{folder}: готовый модуль без кода")
            modules[folder.name] = dict(card, area=area.name, versions=versions, path=folder.relative_to(root).as_posix(), users=[])
    for pid, p in projects.items():
        for use in filter(None, (x.strip() for x in p.get("uses", "").split(","))):
            m = re.match(r"([\w-]+)/([\w-]+)@(\d+\.\d+\.\d+)$", use)
            if not m or m[2] not in modules.get(m[1], {}).get("versions", {}):
                errors.append(f"projects/{pid}.md: не найдено {use}")
                continue
            now = modules[m[1]]["versions"][m[2]].get("version")
            modules[m[1]]["users"].append((pid, m[2], m[3], now))
    link = lambda pid: f"[{projects[pid]['title']}](projects/{pid}.md)" if pid in projects else pid
    out = ["# Каталог", "", "Собирается командой `python3 kit.py`. Руками не править, менять карточки.", "",
           "Состояния: " + " · ".join(STATUS.values()), ""]
    for area, title in AREAS.items():
        rows = [(k, m) for k, m in modules.items() if m["area"] == area]
        if not rows:
            continue
        out += [f"## {title}", "", "| Модуль | Что даёт | Откуда | Состояние | Версии | Кто использует |", "|---|---|---|---|---|---|"]
        for k, m in rows:
            vs = "<br>".join(f"{n} {v.get('version')}" + (f": {v.get('why')}" if n != "base" else "") for n, v in m["versions"].items()) or "нет"
            us = "<br>".join(f"{link(p)}: {n} {v}" + ("" if v == now else f" (есть {now})") for p, n, v, now in m["users"]) or "нет"
            out.append(f"| [{m.get('title')}]({m['path']}/README.md) | {m.get('summary')} | {link(m.get('origin'))} | {STATUS.get(m.get('status'))} | {vs} | {us} |")
        out.append("")
    out += ["## Проекты", "", "| Проект | Жанр | Движок | Состояние | Берёт из набора | Что родилось здесь |", "|---|---|---|---|---|---|"]
    for pid, p in projects.items():
        born = ", ".join(f"[{m.get('title')}]({m['path']}/README.md)" for m in modules.values() if m.get("origin") == pid) or "нет"
        out.append(f"| {link(pid)} | {p.get('genre')} | {p.get('engine') or 'не выбран'} | {p.get('status')} | {p.get('uses') or 'ничего'} | {born} |")
    return "\n".join(out) + "\n", errors


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    text, errors = build(root)
    target = root / "CATALOG.md"
    if "--check" in sys.argv:
        if target.read_text(encoding="utf-8") != text:
            errors.append("CATALOG.md устарел, запусти python3 kit.py")
    elif not errors:
        target.write_text(text, encoding="utf-8")
    print("\n".join(errors) or "Всё в порядке")
    sys.exit(bool(errors))
