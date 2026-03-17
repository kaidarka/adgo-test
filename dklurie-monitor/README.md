# Мониторинг dklurie.ru — уведомления о новых датах

Скрипт отслеживает страницу события и отправляет уведомление в Telegram, когда:
- появляются **новые даты** проведения;
- **открывается продажа** на дате, которая раньше была закрыта.

## Быстрый старт

### 1. Установка зависимостей

```bash
cd dklurie-monitor
pip install -r requirements.txt
```

### 2. Одна проверка (тест)

```bash
python monitor.py --once
```

### 3. Непрерывный мониторинг (каждые 60 сек)

```bash
python monitor.py
```

Скрипт будет писать точку (`.`) при каждой проверке без изменений и выведет сообщение при обнаружении изменений.

---

## Уведомления в Telegram

Чтобы получать push-уведомления на телефон:

### Шаг 1: Создать бота

1. Откройте Telegram, найдите **@BotFather**
2. Отправьте `/newbot`, придумайте имя
3. Скопируйте **токен** (например, `123456789:ABCdefGHI...`)

### Шаг 2: Узнать свой Chat ID

1. Напишите своему боту любое сообщение
2. Откройте в браузере:  
   `https://api.telegram.org/bot<ВАШ_ТОКЕН>/getUpdates`
3. В ответе найдите `"chat":{"id": 123456789}` — это ваш Chat ID

### Шаг 3: Запуск с уведомлениями

```bash
export TELEGRAM_BOT_TOKEN="ваш_токен"
export TELEGRAM_CHAT_ID="ваш_chat_id"
python monitor.py
```

Или одной строкой:

```bash
TELEGRAM_BOT_TOKEN="..." TELEGRAM_CHAT_ID="..." python monitor.py
```

---

## Запуск в фоне (сервер / VPS)

Чтобы скрипт работал постоянно:

```bash
nohup env TELEGRAM_BOT_TOKEN="..." TELEGRAM_CHAT_ID="..." python monitor.py > monitor.log 2>&1 &
```

Или через **systemd** (Linux): создайте файл `/etc/systemd/system/dklurie-monitor.service`:

```ini
[Unit]
Description=DK Lurie event monitor
After=network.target

[Service]
Type=simple
User=ваш_пользователь
WorkingDirectory=/путь/к/dklurie-monitor
Environment="TELEGRAM_BOT_TOKEN=ваш_токен"
Environment="TELEGRAM_CHAT_ID=ваш_chat_id"
ExecStart=/usr/bin/python3 monitor.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Затем:
```bash
sudo systemctl daemon-reload
sudo systemctl enable dklurie-monitor
sudo systemctl start dklurie-monitor
```

---

## Альтернативы без кода

| Сервис | Описание |
|--------|----------|
| [Visualping](https://visualping.io) | Мониторинг изменений страницы, уведомления на email |
| [Distill Web Monitor](https://distill.io) | Расширение для Chrome, отслеживает изменения |
| [ChangeTower](https://changetower.com) | Мониторинг страниц, уведомления |

---

## Изменение URL события

```bash
EVENT_URL="https://dklurie.ru/afisha/detail/ДРУГОЙ_ID/" python monitor.py
```
