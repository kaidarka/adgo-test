#!/usr/bin/env python3
"""
Мониторинг страницы события dklurie.ru на появление новых дат или открытие продажи билетов.
Отправляет уведомление в Telegram при обнаружении изменений.
"""

import json
import os
import re
import sys
from pathlib import Path
from typing import List

import requests
from bs4 import BeautifulSoup

# URL страницы события (можно изменить или задать через EVENT_URL)
EVENT_URL = os.environ.get("EVENT_URL", "https://dklurie.ru/afisha/detail/316109/")
STATE_FILE = Path(__file__).parent / "state.json"
CHECK_INTERVAL = 60  # секунд между проверками


def fetch_page(url: str) -> str:
    """Загружает HTML страницы."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    return resp.text


def parse_dates(html: str) -> List[dict]:
    """Парсит блок 'Даты проведения' и извлекает информацию о датах."""
    soup = BeautifulSoup(html, "html.parser")
    dates_slider = soup.find("div", class_="dates-slider")
    if not dates_slider:
        return []

    dates = []
    for slide in dates_slider.find_all("div", class_="dates-slide"):
        date_elem = slide.find("div", class_="slide-date")
        time_elem = slide.find("div", class_="slide-time")
        buttons = slide.find("div", class_="slide-buttons")

        date_text = " ".join(date_elem.get_text().split()) if date_elem else ""
        time_text = time_elem.get_text(strip=True) if time_elem else ""

        # Проверяем наличие кнопки "Купить"
        buy_btn = buttons.find("a", string=re.compile(r"Купить")) if buttons else None
        sold_out = buy_btn and "disabled" in (buy_btn.get("class") or [])
        can_buy = bool(buy_btn and not sold_out)

        dates.append({
            "date": date_text,
            "time": time_text,
            "can_buy": can_buy,
            "raw": f"{date_text} {time_text}",
        })

    return dates


def load_state() -> dict | None:
    """Загружает предыдущее состояние из файла."""
    if STATE_FILE.exists():
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return None


def save_state(dates: List[dict]):
    """Сохраняет текущее состояние."""
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"dates": dates}, f, ensure_ascii=False, indent=2)


def send_telegram(message: str, bot_token: str, chat_id: str):
    """Отправляет сообщение в Telegram."""
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    requests.post(url, json={"chat_id": chat_id, "text": message}, timeout=10)


def format_dates(dates: List[dict]) -> str:
    """Форматирует даты для сообщения."""
    lines = []
    for d in dates:
        status = "✅ Купить" if d["can_buy"] else "⏳ Пока нет"
        lines.append(f"• {d['raw']} — {status}")
    return "\n".join(lines)


def check_and_notify():
    """Основная логика: проверка страницы и уведомление при изменениях."""
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        print(
            "⚠️  Для уведомлений в Telegram задайте переменные:\n"
            "   TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID\n"
            "   (скрипт всё равно будет показывать изменения в консоли)"
        )

    try:
        html = fetch_page(EVENT_URL)
        current_dates = parse_dates(html)
    except Exception as e:
        print(f"❌ Ошибка загрузки: {e}")
        return

    if not current_dates:
        print("⚠️  Даты не найдены на странице (возможно изменилась вёрстка)")
        return

    prev_state = load_state()
    changed = False
    message_parts = ["🔔 Изменения на странице события!\n"]

    if prev_state is None:
        # Первый запуск — просто сохраняем
        print("📋 Первый запуск. Текущие даты:")
        print(format_dates(current_dates))
        save_state(current_dates)
        return

    prev_dates = prev_state.get("dates", [])
    prev_raw = {d["raw"] for d in prev_dates}
    curr_raw = {d["raw"] for d in current_dates}

    # Новые даты
    new_dates = [d for d in current_dates if d["raw"] not in prev_raw]
    if new_dates:
        changed = True
        message_parts.append("🆕 Появились новые даты:")
        for d in new_dates:
            status = "✅ Можно купить!" if d["can_buy"] else "⏳ Пока закрыто"
            message_parts.append(f"  • {d['raw']} — {status}")
        message_parts.append("")

    # Открылась продажа на существующей дате
    for d in current_dates:
        if d["raw"] in prev_raw and d["can_buy"]:
            prev_d = next((p for p in prev_dates if p["raw"] == d["raw"]), None)
            if prev_d and not prev_d.get("can_buy"):
                changed = True
                message_parts.append(f"🎫 Открылась продажа: {d['raw']}")
                message_parts.append("")

    # Исчезли даты (опционально)
    removed = prev_raw - curr_raw
    if removed:
        changed = True
        message_parts.append("📉 Удалены даты:")
        for r in removed:
            message_parts.append(f"  • {r}")
        message_parts.append("")

    if changed:
        message_parts.append(f"🔗 {EVENT_URL}")
        message = "\n".join(message_parts)
        print(message)

        if bot_token and chat_id:
            try:
                send_telegram(message, bot_token, chat_id)
                print("✅ Уведомление отправлено в Telegram")
            except Exception as e:
                print(f"❌ Ошибка отправки в Telegram: {e}")
        save_state(current_dates)
    else:
        print(".", end="", flush=True)  # Точка = проверка прошла, изменений нет

    save_state(current_dates)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        check_and_notify()
    else:
        import time

        print(f"🔄 Мониторинг {EVENT_URL}")
        print("   Проверка каждые 60 сек. Ctrl+C для выхода.\n")
        while True:
            check_and_notify()
            time.sleep(CHECK_INTERVAL)
