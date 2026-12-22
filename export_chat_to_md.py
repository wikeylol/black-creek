#!/usr/bin/env python3
"""Extract one ChatGPT conversation from an official account data export.

Inputs: the export ZIP (containing conversations.json) or conversations.json itself.
Only user/assistant visible text is included; media and attachment bytes are not.
Usage:
  python export_chat_to_md.py 'chatgpt-export.zip' --list --search 'Блэк-Крик'
  python export_chat_to_md.py 'chatgpt-export.zip' --id '<conversation id>'
"""
from __future__ import annotations
import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from zipfile import ZipFile


def load_json(path: Path) -> list[dict]:
    if path.suffix.lower() == '.zip':
        with ZipFile(path) as zf:
            names = [n for n in zf.namelist() if n.endswith('conversations.json')]
            if not names:
                raise ValueError('В ZIP не найден файл conversations.json')
            with zf.open(names[0]) as f:
                obj = json.load(f)
    else:
        obj = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict) and isinstance(obj.get('conversations'), list):
        return obj['conversations']
    raise ValueError('Неизвестный формат экспорта: ожидается список бесед ChatGPT')


def visible_text(content: dict) -> str:
    if not isinstance(content, dict):
        return ''
    strings = []
    if isinstance(content.get('text'), str):
        strings.append(content['text'])
    for item in content.get('parts', []):
        if isinstance(item, str):
            strings.append(item)
        elif isinstance(item, dict):
            if isinstance(item.get('text'), str):
                strings.append(item['text'])
            elif isinstance(item.get('content'), str):
                strings.append(item['content'])
            elif item.get('content_type') in ('image_asset_pointer','image') or item.get('asset_pointer'):
                strings.append('[Изображение или другое вложение — содержимое см. в экспорте]')
    return '\n\n'.join(s for s in strings if s.strip())


def messages(conv: dict) -> list[tuple[float, str, str]]:
    nodes = conv.get('mapping') or {}
    chosen = []
    current_id = conv.get('current_node')
    if current_id and current_id in nodes:
        seen = set()
        while current_id and current_id in nodes and current_id not in seen:
            seen.add(current_id)
            chosen.append(nodes[current_id])
            current_id = nodes[current_id].get('parent')
        chosen.reverse()
    else:
        chosen = sorted(nodes.values(), key=lambda n: ((n.get('message') or {}).get('create_time') or 0))
    result = []
    for node in chosen:
        msg = node.get('message') or {}
        author = msg.get('author') or {}
        role = author.get('role')
        if role not in ('user', 'assistant'):
            continue
        if msg.get('recipient') not in (None, 'all'):
            continue
        metadata = msg.get('metadata') or {}
        if metadata.get('is_visually_hidden_from_conversation'):
            continue
        body = visible_text(msg.get('content') or {})
        if not body.strip():
            continue
        result.append((msg.get('create_time') or 0, role, body))
    return result


def find_matches(convs: list[dict], search: str | None, id_arg: str | None) -> list[dict]:
    if id_arg:
        return [c for c in convs if c.get('id') == id_arg]
    if not search:
        return convs
    needle = search.casefold()
    out = []
    for conv in convs:
        if needle in (conv.get('title') or '').casefold() or any(needle in body.casefold() for _, _, body in messages(conv)):
            out.append(conv)
    return out


def fmt_date(value: float) -> str:
    if not value:
        return 'дата неизвестна'
    try:
        return dt.datetime.fromtimestamp(float(value), tz=dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    except (ValueError, TypeError, OverflowError):
        return 'дата неизвестна'


def save_markdown(conv: dict, out: Path) -> int:
    msgs = messages(conv)
    title = conv.get('title') or '(без названия)'
    header = [
        f'# Дословная переписка ChatGPT: {title}',
        '',
        '> Архив пользовательских и видимых ответов ассистента, извлечённый из официального экспорта ChatGPT.',
        '> Вложения и изображения не копируются; ответы могут содержать старые, позже отменённые предложения.',
        '> При противоречиях актуальный канон см. в `Блэк-Крик_сценарий.md` и `AGENTS.md`.',
        '',
        f'**ID:** `{conv.get("id", "")}`  ',
        f'**Сообщений:** {len(msgs)}  ',
        '',
    ]
    lines = header
    for i, (when, role, body) in enumerate(msgs, start=1):
        speaker = 'Пользователь' if role == 'user' else 'Ассистент'
        lines.extend([f'## {i:03d}. {speaker} — {fmt_date(when)}', '', body.rstrip(), '', '---', ''])
    out.write_text('\n'.join(lines), encoding='utf-8')
    return len(msgs)


def main() -> None:
    parser = argparse.ArgumentParser(description='Перенос одной переписки ChatGPT в Markdown для Codex')
    parser.add_argument('export', type=Path, help='ZIP экспорта ChatGPT или conversations.json')
    parser.add_argument('--list', action='store_true', help='Показать найденные беседы и ID')
    parser.add_argument('--search', help='Найти по названию или содержимому, например "Блэк-Крик"')
    parser.add_argument('--id', help='Точный ID беседы из --list')
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent / 'ПЕРЕПИСКА_ПОЛНАЯ.md')
    args = parser.parse_args()
    convs = load_json(args.export)
    found = find_matches(convs, args.search, args.id)
    found.sort(key=lambda x: x.get('update_time') or x.get('create_time') or 0, reverse=True)
    if args.list or len(found) != 1:
        print(f'Найдено бесед: {len(found)}')
        for c in found[:70]:
            print(f'ID: {c.get("id", "?")} | {fmt_date(c.get("update_time") or c.get("create_time") or 0)} | {c.get("title") or "(без названия)"}')
        if len(found) > 70:
            print(f'Показано 70 из {len(found)}. Уточните --search.')
        if not args.list:
            print('Нужна одна беседа: укажите --id <ID> из списка.')
            sys.exit(1)
        return
    count = save_markdown(found[0], args.output)
    print(f'Готово: {args.output.resolve()} ({count} сообщений)')


if __name__ == '__main__':
    main()
