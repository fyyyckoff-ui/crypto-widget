#!/usr/bin/env python3
"""Crypto Widget — неоновый виджет курсов криптовалют для Windows.

Всегда поверх окон, полупрозрачный, курсы обновляются каждую секунду (Binance, Bybit, OKX)
или раз в полминуты (CoinGecko), мини-графики, большой график, новости, выбор монет и источника.
Только стандартная библиотека Python (tkinter), ничего устанавливать не нужно.
"""
import gzip
import hashlib
import json
import math
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from collections import deque
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import tkinter as tk
from tkinter import colorchooser, messagebox

# ----- настройки автора (заполните один раз; их можно менять и удалённо через version.json) -----
VERSION = "2.8.0"
UPDATE_URL = "https://fyyyckoff-ui.github.io/crypto-widget/version.json"      # ссылка на version.json, например https://ВАШ-ЛОГИН.github.io/crypto-widget/version.json
CONTACT_URL = "https://t.me/weltnem"     # как с вами связаться, например https://t.me/ваш_ник
DONATE_URL = ""      # страница пожертвований (необязательно)
DONATE = []          # адреса для пожертвований: [("USDT TRC20", "T..."), ("XRP", "r...")]
UPDATE_EVERY = 6 * 3600   # как часто проверять обновления, секунд
# --------------------------------------------------------------------------------------------

IS_WIN = sys.platform == "win32"
HOME = os.path.expanduser("~")
CONFIG_PATH = os.path.join(HOME, ".crypto_widget.json")
CACHE_PATH = os.path.join(HOME, ".crypto_widget_cache.json")
CG = "https://api.coingecko.com/api/v3"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) CryptoWidget/2.0", "Accept-Encoding": "gzip"}

SOURCES = {"binance": "Binance", "bybit": "Bybit", "okx": "OKX", "kucoin": "KuCoin", "gate": "Gate.io",
           "bitget": "Bitget", "coingecko": "CoinGecko"}
SOURCE_INFO = {
    "binance": "Цены в USDT, обновление до 1 раза в секунду",
    "bybit": "Цены в USDT, обновление до 1 раза в секунду",
    "okx": "Цены в USDT, обновление до 1 раза в секунду",
    "kucoin": "Цены в USDT; график строится по данным Binance",
    "gate": "Цены в USDT; график строится по данным Binance",
    "bitget": "Цены в USDT; график строится по данным Binance",
    "coingecko": "Агрегатор, обновление не чаще раза в 30 сек, есть USD / EUR / RUB",
}
COINGECKO_MIN_INTERVAL = 30

DEFAULTS = {
    "coins": ["bitcoin", "ethereum", "ripple", "solana"],
    "names": {},
    "currency": "usd",
    "source": "binance",
    "interval": 1,
    "alpha": 0.95,
    "theme": "neon",
    "bg_custom": None,
    "accent_custom": None,
    "topmost": True,
    "news_lang": "all",
    "chart_coin": "bitcoin",
    "tf": "1h",
    "chart_type": "candles",
    "scale": 1.0,
    "x": None, "y": 60,
    "compact": False,
    "strip": "off",          # "off" | "top" | "bottom": плоская полоса у края экрана
    "strip_full": False,     # полоса на всю ширину экрана
    "strip_x": None,
    "strip_y": None,
    "strip_w": None,         # ширина полосы; None = по содержимому. Что не влезло — скрывается
    "strip_snap": False,     # прилипать к верхнему/нижнему краю после перетаскивания
    "update_check": True,    # проверять обновления
    "update_seen": "",       # для какой версии уже показали окно «Доступно обновление»
    "fng": True,             # индекс страха и жадности
    "strip_fs": 14,          # размер шрифта полосы
    "strip_over": True,      # полоса на самом краю экрана, поверх панели задач
    "lang": "auto",          # "auto" | "ru" | "en": язык интерфейса
}

STRIP_FS_MIN, STRIP_FS_MAX = 8, 40
STRIP_MODES = {"off": "Обычное окно", "top": "Полоса сверху", "bottom": "Полоса снизу"}
CURRENCIES = {"usd": "$", "eur": "€", "rub": "₽"}
TIMEFRAMES = (("1с", "1s"), ("1м", "1m"), ("5м", "5m"), ("15м", "15m"), ("1ч", "1h"), ("4ч", "4h"), ("1д", "1d"), ("1н", "1w"))
ALL_TIMEFRAMES = (("1с", "1s"), ("1м", "1m"), ("3м", "3m"), ("5м", "5m"), ("15м", "15m"), ("30м", "30m"),
                  ("1ч", "1h"), ("2ч", "2h"), ("4ч", "4h"), ("6ч", "6h"), ("8ч", "8h"), ("12ч", "12h"),
                  ("1д", "1d"), ("3д", "3d"), ("1н", "1w"), ("1мес", "1M"))
TF_LABEL = {tf: text for text, tf in ALL_TIMEFRAMES}
TF_LIMIT = {tf: 300 for _, tf in ALL_TIMEFRAMES}
TF_LIMIT.update({"3d": 200, "1w": 200, "1M": 120})
CG_DAYS = {"1s": "1", "1m": "1", "3m": "1", "5m": "1", "15m": "1", "30m": "1", "1h": "7", "2h": "7", "4h": "30",
           "6h": "30", "8h": "30", "12h": "90", "1d": "90", "3d": "180", "1w": "365", "1M": "365"}
BYBIT_TF = {"1m": "1", "3m": "3", "5m": "5", "15m": "15", "30m": "30", "1h": "60", "2h": "120", "4h": "240", "6h": "360",
            "12h": "720", "1d": "D", "1w": "W", "1M": "M"}
OKX_TF = {"1s": "1s", "1m": "1m", "3m": "3m", "5m": "5m", "15m": "15m", "30m": "30m", "1h": "1H", "2h": "2H", "4h": "4H",
          "6h": "6H", "12h": "12H", "1d": "1D", "3d": "3D", "1w": "1W", "1M": "1M"}


class TimeframeError(ValueError):
    pass
INTERVAL_CHOICES = (1, 2, 5, 15, 60)
MAX_COINS = 15
HIST_LEN = 120

PRESETS = {
    "neon": {"title": "Неон", "bg": "#0b0e1a", "card": "#121830", "accent": "#00f0ff", "accent2": "#ff2bd6"},
    "cyber": {"title": "Киберпанк", "bg": "#120a1f", "card": "#1c1030", "accent": "#ff2bd6", "accent2": "#ffe600"},
    "matrix": {"title": "Матрица", "bg": "#06100a", "card": "#0c1c12", "accent": "#39ff88", "accent2": "#00e5ff"},
    "ice": {"title": "Лёд", "bg": "#0a1424", "card": "#11213a", "accent": "#7dd3ff", "accent2": "#b38cff"},
    "gray": {"title": "Серый", "bg": "#2b2d31", "card": None, "accent": "#7db2ff", "accent2": "#9b6bff"},
}

FALLBACK_COINS = [
    ("bitcoin", "btc", "Bitcoin"), ("ethereum", "eth", "Ethereum"), ("ripple", "xrp", "XRP"),
    ("solana", "sol", "Solana"), ("binancecoin", "bnb", "BNB"), ("dogecoin", "doge", "Dogecoin"),
    ("cardano", "ada", "Cardano"), ("tron", "trx", "TRON"), ("toncoin", "ton", "Toncoin"),
    ("chainlink", "link", "Chainlink"), ("avalanche-2", "avax", "Avalanche"), ("litecoin", "ltc", "Litecoin"),
    ("stellar", "xlm", "Stellar"), ("polkadot", "dot", "Polkadot"), ("shiba-inu", "shib", "Shiba Inu"),
]

FEEDS = {
    "en": (("Cointelegraph", "https://cointelegraph.com/rss"),
           ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/")),
    "ru": (("ForkLog", "https://forklog.com/feed/"),
           ("Cointelegraph RU", "https://ru.cointelegraph.com/rss")),
}
LANG_CHOICES = {"auto": "Авто / Auto", "ru": "Русский", "en": "English"}
NEWS_LANGS = {"all": "Все", "ru": "Русские", "en": "English"}

BINANCE_HOSTS = ("https://api.binance.com", "https://data-api.binance.vision")
_binance_host = [0]
BAD_PAIRS = {"binance": set()}


# ----------------------------------------------------------------- язык интерфейса (русский / English)
# Тексты в программе написаны по-русски. В английском режиме они переводятся в момент показа на экране
# (T), так что логика программы не меняется. Перевод ищет точное совпадение, затем начало строки или её части.
LANG = "ru"

EN_EXACT = {
    "Цены в USDT, обновление до 1 раза в секунду": "Prices in USDT, updates up to once per second",
    "Цены в USDT; график строится по данным Binance": "Prices in USDT; the chart uses Binance data",
    "Агрегатор, обновление не чаще раза в 30 сек, есть USD / EUR / RUB": "Aggregator, updates at most every 30 sec, USD / EUR / RUB",
    "Обычное окно": "Normal window", "Полоса сверху": "Strip at top", "Полоса снизу": "Strip at bottom",
    "1с": "1s", "3м": "3m", "30м": "30m", "2ч": "2h", "6ч": "6h", "8ч": "8h", "12ч": "12h", "3д": "3d", "1мес": "1M",
    "Неон": "Neon", "Киберпанк": "Cyberpunk", "Матрица": "Matrix", "Лёд": "Ice", "Серый": "Gray",
    "Все": "All", "Русские": "Russian",
    "Кр. страх": "Ext. fear", "Крайний страх": "Extreme fear", "Страх": "Fear", "Нейтрально": "Neutral",
    "Жадность": "Greed", "Кр. жадность": "Ext. greed", "Крайняя жадность": "Extreme greed",
    "ссылка на файл обновления должна быть https": "the update file link must be https",
    "в version.json нет контрольной суммы sha256": "version.json has no sha256 checksum",
    "контрольная сумма не совпала — файл повреждён": "checksum mismatch — the file is damaged",
    "файл не похож на нужную версию виджета": "the file does not look like the right widget version",
    "только что": "just now", "лимит запросов, подожду": "rate limit, waiting",
    "источник недоступен в вашем регионе": "source is not available in your region",
    "нет связи": "offline", "ошибка данных": "data error", "нет пары": "no pair",
    "Курсы": "Rates", "График": "Chart", "Нов.": "New", "Новости": "News", "Свечи": "Candles", "Линия": "Line",
    "загрузка…": "loading…", "курс валюты…": "currency rate…", "показаны последние данные": "showing the last data",
    "Загрузка графика…": "Loading chart…", "двойной клик — сброс": "double-click to reset", "   Сбросить масштаб": "   Reset zoom",
    "График на таймфрейме ▸": "Chart timeframe ▸", "Открыть график": "Open chart", "Убрать из виджета": "Remove from widget",
    "Загрузка новостей…": "Loading news…", "Настройки…": "Settings…", "Монеты и пары…": "Coins and pairs…",
    "Оформление…": "Appearance…", "♥ Связь и поддержка…": "♥ Contact and support…", "Обновить": "Update",
    "Индекс страха и жадности": "Fear & Greed index", "⤢ Обычное окно": "⤢ Normal window", "Прижать вверх": "Snap to top",
    "Прижать вниз": "Snap to bottom", "На всю ширину экрана": "Full screen width",
    "Показать все монеты (авто-ширина)": "Show all coins (auto width)", "Прилипать к краю экрана": "Snap to screen edge",
    "Поверх панели задач (у края экрана)": "Over the taskbar (at the screen edge)", "Крупнее  (колесо вверх)": "Larger  (wheel up)",
    "Мельче  (колесо вниз)": "Smaller  (wheel down)", "Свернуть/развернуть": "Collapse/expand",
    "━ Полоса сверху": "━ Strip at top", "━ Полоса снизу": "━ Strip at bottom", "Закрыть": "Close",
    "Автор ещё не указал адрес обновлений (UPDATE_URL).": "The author has not set the update address (UPDATE_URL) yet.",
    "Проверяю…": "Checking…", "Доступно обновление": "Update available", "Что нового:": "What’s new:",
    "Открыть страницу загрузки": "Open the download page", "Обновить сейчас": "Update now", "Позже": "Later",
    "Скачиваю и проверяю файл…": "Downloading and checking the file…", "Готово, перезапускаю…": "Done, restarting…",
    "Связь и поддержка": "Contact and support", "Проверить обновления": "Check for updates",
    "💬  Написать автору": "💬  Contact the author", "♥  ПОДДЕРЖАТЬ АВТОРА": "♥  SUPPORT THE AUTHOR",
    "Открыть страницу пожертвований": "Open the donation page", "Копировать": "Copy",
    "Контакты автора пока не указаны.": "The author’s contacts are not set yet.", "Скопировано": "Copied",
    "Настройки Crypto Widget": "Crypto Widget settings", "ИСТОЧНИК ДАННЫХ": "DATA SOURCE", "Откуда брать курсы": "Rate source",
    "Обновлять каждые (сек)": "Refresh every (sec)", "Валюта": "Currency", "ОКНО": "WINDOW", "Вид окна": "Window mode",
    "Полоса — плоская строка с курсами. Перетащите её мышью куда угодно: останется там, где отпустите.":
        "Strip — a flat line of rates. Drag it anywhere with the mouse: it stays where you drop it.",
    "Полоса на всю ширину экрана": "Strip across the full screen width", "Язык новостей": "News language",
    "Индекс страха и жадности (F&G)": "Fear & Greed index (F&G)", "Проверять обновления": "Check for updates automatically",
    "Поверх всех окон": "Always on top", "Запускать вместе с Windows": "Start with Windows", "ЕЩЁ": "MORE",
    "🎨  Оформление: цвета, размер, прозрачность…": "🎨  Appearance: colors, size, transparency…",
    "♥  Связь и поддержка…": "♥  Contact and support…", "Готово": "Done", "Оформление": "Appearance", "ТЕМА": "THEME",
    "Свой фон…": "Custom background…", "Свой неон…": "Custom accent…", "Сброс": "Reset",
    "РАЗМЕР И ПРОЗРАЧНОСТЬ": "SIZE AND TRANSPARENCY", "Размер (%)": "Size (%)", "Прозрачность (цифры тоже)": "Transparency (digits too)",
    "Размер полосы": "Strip size", "Полоса поверх панели задач (на самом краю экрана)": "Strip over the taskbar (at the very screen edge)",
    "Монеты и пары": "Coins and pairs",
    "Введите тикер (xrp, sol…) или пару (xrp/btc). У каждой монеты есть пары USDT, BTC и ETH; любые монеты ищутся на CoinGecko.":
        "Enter a ticker (xrp, sol…) or a pair (xrp/btc). Every coin has USDT, BTC and ETH pairs; any coin is searched on CoinGecko.",
    "Цвет фона": "Background color", "Цвет неона": "Accent color", "автозапуск работает только в Windows": "autostart works only on Windows",
    "Ничего не найдено": "Nothing found", "Язык / Language": "Language", "Авто / Auto": "Auto", "Русский": "Русский",
}
EN_PREFIX = (   # (русское начало, английское начало): остаток строки переводится отдельно
    ("на Bybit нет таймфрейма ", "Bybit has no timeframe "), ("на OKX нет таймфрейма ", "OKX has no timeframe "),
    ("нет пары на ", "no pair on "), ("данные от ", "data from "), ("24ч ", "24h "), ("На графике ", "On chart "),
    ("⬆ Обновить до ", "⬆ Update to "), ("Не удалось проверить: ", "Could not check: "),
    ("Доступна версия ", "Version available: "), ("У вас последняя версия (", "You have the latest version ("),
    ("Вышла новая версия ", "New version available: "), ("Сейчас у вас ", "You have "),
    ("Не удалось обновить: ", "Could not update: "), ("Не удалось записать файл: ", "Could not write the file: "),
    ("Файл обновлён, запустите виджет заново (", "File updated, start the widget again ("), ("Версия ", "Version "),
    ("Монеты и пары: выбрано ", "Coins and pairs: selected "), ("Не удалось изменить автозапуск: ", "Could not change autostart: "),
    ("Ошибка запуска: ", "Startup error: "), ("Подробности: ", "Details: "),
)
_EN_RX = (
    (re.compile(r"^(\d+)(с|м|ч|д|н|мес)( ▾)?$"), lambda m: m.group(1) + {"с": "s", "м": "m", "ч": "h", "д": "d", "н": "w", "мес": "M"}[m.group(2)] + (m.group(3) or "")),
    (re.compile(r"^(\d+) мин назад$"), lambda m: m.group(1) + " min ago"),
    (re.compile(r"^(\d+) ч назад$"), lambda m: m.group(1) + " h ago"),
    (re.compile(r"^(\d+) дн назад$"), lambda m: m.group(1) + " d ago"),
    (re.compile(r"^(\d+) мс$"), lambda m: m.group(1) + " ms"),
    (re.compile(r"^(\d+) из (\d+)$"), lambda m: m.group(1) + " of " + m.group(2)),
    (re.compile(r"^🪙  Монеты и пары \((\d+) из (\d+)\)…$"), lambda m: "🪙  Coins and pairs (%s of %s)…" % m.groups()),
    (re.compile(r"^Не больше (\d+) монет и пар\.$"), lambda m: "No more than %s coins and pairs." % m.group(1)),
)


def T(s):
    """Перевод строки для показа на экране (в русском режиме возвращает её без изменений)."""
    if LANG != "en" or not isinstance(s, str) or not s:
        return s
    r = EN_EXACT.get(s)
    if r is not None:
        return r
    for rx, fn in _EN_RX:
        m = rx.match(s)
        if m:
            return fn(m)
    for ru, en in EN_PREFIX:
        if s.startswith(ru):
            return en + T(s[len(ru):])
    if s.startswith("⚠ "):
        return "⚠ " + T(s[2:])
    for sep in ("\n", " · ", " — "):
        if sep in s:
            return sep.join(T(p) for p in s.split(sep))
    return s


def detect_lang():
    """Язык системы: русский для ru/uk/be/kk, иначе английский."""
    try:
        import ctypes
        lid = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return "ru" if lid in (0x19, 0x22, 0x23, 0x3F) else "en"
    except Exception:
        pass
    try:
        import locale
        loc = (locale.getlocale()[0] or os.environ.get("LANG", "")).lower()
        return "ru" if loc[:2] in ("ru", "uk", "be", "kk") else "en"
    except Exception:
        return "en"


def set_lang(code):
    global LANG
    LANG = code if code in ("ru", "en") else detect_lang()
    _install_i18n()


_i18n_done = [False]


def _install_i18n():
    """Один раз подменяет точки вывода текста в tkinter: подписи, пункты меню, заголовки окон, сообщения."""
    if _i18n_done[0]:
        return
    _i18n_done[0] = True
    misc = getattr(tk, "Misc", None)
    orig = getattr(misc, "_options", None)
    if orig is not None:
        def options(self, cnf, kw=None):
            if LANG == "en":
                if isinstance(cnf, dict):
                    cnf = {k: (T(v) if k in ("text", "label") else v) for k, v in cnf.items()}
                if isinstance(kw, dict):
                    kw = {k: (T(v) if k in ("text", "label") else v) for k, v in kw.items()}
            return orig(self, cnf, kw)
        misc._options = options
    wm = getattr(tk, "Wm", None)
    if wm is not None and hasattr(wm, "wm_title"):
        old_title = wm.wm_title

        def wm_title(self, string=None):
            return old_title(self, T(string) if isinstance(string, str) else string)
        wm.wm_title = wm_title
        wm.title = wm_title
    for name in ("showinfo", "showerror", "showwarning", "askyesno", "askokcancel"):
        f = getattr(messagebox, name, None)
        if f is None:
            continue

        def wrap(f=f):
            def g(title=None, message=None, **kw):
                return f(T(title), T(message), **kw)
            return g
        setattr(messagebox, name, wrap())


# ----------------------------------------------------------------- конфиг и сеть
def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            cfg.update({k: v for k, v in data.items() if k in DEFAULTS})
    except (OSError, ValueError):
        pass
    if not isinstance(cfg["coins"], list) or not cfg["coins"]:
        cfg["coins"] = list(DEFAULTS["coins"])
    if cfg["source"] not in SOURCES:
        cfg["source"] = DEFAULTS["source"]
    if cfg["lang"] not in ("auto", "ru", "en"):
        cfg["lang"] = "auto"
    if cfg["theme"] not in PRESETS:
        cfg["theme"] = DEFAULTS["theme"]
    if cfg["tf"] not in TF_LIMIT:
        cfg["tf"] = DEFAULTS["tf"]
    if cfg["chart_type"] not in ("candles", "line"):
        cfg["chart_type"] = "candles"
    if cfg["currency"] not in CURRENCIES:
        cfg["currency"] = "usd"
    if not isinstance(cfg["names"], dict):
        cfg["names"] = {}
    if cfg["strip"] not in STRIP_MODES:
        cfg["strip"] = "off"
    cfg["strip_full"] = bool(cfg["strip_full"])
    cfg["strip_over"] = bool(cfg["strip_over"])
    cfg["strip_snap"] = bool(cfg["strip_snap"])
    cfg["fng"] = bool(cfg["fng"])
    cfg["update_check"] = bool(cfg["update_check"])
    if not isinstance(cfg["update_seen"], str):
        cfg["update_seen"] = ""
    if not isinstance(cfg["strip_w"], int) or cfg["strip_w"] < 20:
        cfg["strip_w"] = None
    if not isinstance(cfg["strip_y"], int):
        cfg["strip_y"] = None
    try:
        cfg["strip_fs"] = max(STRIP_FS_MIN, min(STRIP_FS_MAX, int(cfg["strip_fs"])))
    except (TypeError, ValueError):
        cfg["strip_fs"] = 14
    if not isinstance(cfg["strip_x"], int):
        cfg["strip_x"] = None
    try:
        cfg["alpha"] = max(0.5, min(1.0, float(cfg["alpha"])))
    except (TypeError, ValueError):
        cfg["alpha"] = DEFAULTS["alpha"]
    try:
        cfg["interval"] = int(cfg["interval"])
    except (TypeError, ValueError):
        cfg["interval"] = 1
    return cfg


def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except OSError:
        pass


def http_get(url, timeout=8):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
        if r.headers.get("Content-Encoding", "").lower() == "gzip":
            body = gzip.decompress(body)
        return body


def get_json(url, timeout=8):
    return json.loads(http_get(url, timeout))


def binance_get(path):
    last = None
    for k in range(len(BINANCE_HOSTS)):
        i = (_binance_host[0] + k) % len(BINANCE_HOSTS)
        try:
            data = get_json(BINANCE_HOSTS[i] + path)
            _binance_host[0] = i
            return data
        except urllib.error.HTTPError as e:
            if e.code == 400:
                raise
            last = e
        except OSError as e:
            last = e
    raise last


CRYPTO_QUOTES = {"btc": "BTC", "eth": "ETH"}


def parse_key(key):
    """'ripple' -> ('ripple', None); 'ripple:btc' -> ('ripple', 'btc')."""
    cid, _, q = key.partition(":")
    return cid, (q or None)


def pair_key(cid, quote):
    return f"{cid}:{quote}" if quote else cid


def _norm(items):
    """Приводит элементы к (ключ, символ, название, котировка, id монеты)."""
    out = []
    for it in items:
        key, sym, name = it[0], it[1], it[2]
        quote = it[3] if len(it) > 3 else None
        out.append((key, sym, name, quote, parse_key(key)[0]))
    return out


def _quote(cid, sym, name, price, pct, high=None, low=None):
    return {"id": cid, "symbol": sym, "name": name, "current_price": price,
            "price_change_percentage_24h": pct, "high_24h": high, "low_24h": low}


def fetch_markets(ids, cur):
    """CoinGecko: курсы в выбранной валюте + недельный мини-график."""
    q = urllib.parse.urlencode({"vs_currency": cur, "ids": ",".join(ids), "order": "market_cap_desc",
                                "per_page": 50, "sparkline": "true", "price_change_percentage": "24h"})
    data = get_json(f"{CG}/coins/markets?{q}", 15)
    if not isinstance(data, list):
        raise ValueError(str(data)[:120])
    by_id = {d["id"]: d for d in data}
    return [by_id[i] for i in ids if i in by_id]


def quotes_binance(items, fx):
    pairs = {}
    for key, sym, name, quote, cid in _norm(items):
        pair = sym.upper() + (quote or "usdt").upper()
        if pair not in BAD_PAIRS["binance"]:
            pairs[pair] = (key, sym, name, quote)
    if not pairs:
        return []
    names = list(pairs)
    try:
        rows = binance_get("/api/v3/ticker/24hr?symbols=" + urllib.parse.quote(json.dumps(names, separators=(",", ":")), safe=""))
    except urllib.error.HTTPError as e:
        if e.code != 400:
            raise
        rows = []  # в списке есть пара, которой нет на бирже: ищем её по одной
        for pair in names:
            try:
                rows.append(binance_get("/api/v3/ticker/24hr?symbol=" + pair))
            except urllib.error.HTTPError as e2:
                if e2.code != 400:
                    raise
                BAD_PAIRS["binance"].add(pair)
    out = []
    for r in rows:
        if r["symbol"] in pairs:
            key, sym, name, quote = pairs[r["symbol"]]
            k = 1.0 if quote else fx
            out.append(_quote(key, sym, name, float(r["lastPrice"]) * k, float(r["priceChangePercent"]),
                              float(r["highPrice"]) * k, float(r["lowPrice"]) * k))
    return out


def quotes_bybit(items, fx):
    rows = get_json("https://api.bybit.com/v5/market/tickers?category=spot")["result"]["list"]
    by = {r["symbol"]: r for r in rows}
    out = []
    for key, sym, name, quote, cid in _norm(items):
        r = by.get(sym.upper() + (quote or "usdt").upper())
        if r:
            k = 1.0 if quote else fx
            out.append(_quote(key, sym, name, float(r["lastPrice"]) * k, float(r["price24hPcnt"]) * 100,
                              float(r["highPrice24h"]) * k, float(r["lowPrice24h"]) * k))
    return out


def quotes_okx(items, fx):
    rows = get_json("https://www.okx.com/api/v5/market/tickers?instType=SPOT")["data"]
    by = {r["instId"]: r for r in rows}
    out = []
    for key, sym, name, quote, cid in _norm(items):
        r = by.get(sym.upper() + "-" + (quote or "usdt").upper())
        if r:
            k = 1.0 if quote else fx
            last, op = float(r["last"]), float(r["open24h"])
            out.append(_quote(key, sym, name, last * k, (last / op - 1) * 100 if op else None,
                              float(r["high24h"]) * k, float(r["low24h"]) * k))
    return out


def _bulk_quotes(items, fx, url, rows_of, sym_of, price_of, pct_of):
    """Общая часть для бирж с одним «пакетным» запросом всех тикеров."""
    by = {}
    for r in rows_of(get_json(url, 15)):
        try:
            by[sym_of(r).replace("-", "").replace("_", "").upper()] = r
        except (KeyError, AttributeError):
            continue
    out = []
    for key, sym, name, quote, cid in _norm(items):
        r = by.get(sym.upper() + (quote or "usdt").upper())
        if not r:
            continue
        try:
            price = float(price_of(r))
        except (KeyError, TypeError, ValueError):
            continue
        if not price > 0:
            continue
        k = 1.0 if quote else fx
        try:
            pct = pct_of(r)
        except (KeyError, TypeError, ValueError):
            pct = None
        out.append(_quote(key, sym, name, price * k, pct, None, None))
    return out


def quotes_kucoin(items, fx):
    return _bulk_quotes(items, fx, "https://api.kucoin.com/api/v1/market/allTickers",
                        lambda j: j["data"]["ticker"], lambda r: r["symbol"], lambda r: r["last"],
                        lambda r: float(r["changeRate"]) * 100)


def quotes_gate(items, fx):
    return _bulk_quotes(items, fx, "https://api.gateio.ws/api/v4/spot/tickers",
                        lambda j: j, lambda r: r["currency_pair"], lambda r: r["last"],
                        lambda r: float(r["change_percentage"]))


def quotes_bitget(items, fx):
    return _bulk_quotes(items, fx, "https://api.bitget.com/api/v2/spot/market/tickers",
                        lambda j: j["data"], lambda r: r.get("symbol") or r["instId"], lambda r: r["lastPr"],
                        lambda r: float(r["change24h"]) * 100)


QUOTE_FN = {"binance": quotes_binance, "bybit": quotes_bybit, "okx": quotes_okx,
            "kucoin": quotes_kucoin, "gate": quotes_gate, "bitget": quotes_bitget}


def fetch_quotes(source, items, cur, fx):
    """items: [(ключ, символ, название[, котировка])]. Возвращает список словарей в формате CoinGecko."""
    if source == "coingecko":
        groups = {}
        for key, sym, name, quote, cid in _norm(items):
            groups.setdefault(quote or cur, []).append((key, cid))
        out = []
        for vs, members in groups.items():
            by_cid = {}
            for key, cid in members:
                by_cid.setdefault(cid, []).append(key)
            for d in fetch_markets(list(by_cid), vs):
                for key in by_cid.get(d["id"], ()):
                    out.append(dict(d, id=key))
        return out
    fn = QUOTE_FN[source]
    return cross_fix(items, fn(items, fx), fn)


def cross_fix(items, out, fn):
    """Пары к BTC/ETH на бирже бывают «мёртвыми» (последняя сделка давно, курс застыл) или отсутствуют.
    Сверяем с курсом через USDT (база/USDT ÷ котировка/USDT) и при расхождении больше 3% берём расчётный."""
    need = {}
    for key, sym, name, quote, cid in _norm(items):
        if quote:
            need[key] = (sym, name, quote)
    if not need:
        return out
    syms = sorted({v[0].upper() for v in need.values()} | {v[2].upper() for v in need.values()})
    try:
        usd = {str(r["symbol"]).upper(): r for r in fn([(x.lower(), x, x) for x in syms], 1.0)}
    except Exception:
        return out
    have = {r["id"]: r for r in out}
    for key, (sym, name, quote) in need.items():
        b, q = usd.get(sym.upper()), usd.get(quote.upper())
        if not (b and q and b.get("current_price") and q.get("current_price")):
            continue
        cross = b["current_price"] / q["current_price"]
        r = have.get(key)
        if r is None or not r.get("current_price") or abs(r["current_price"] / cross - 1) > 0.03:
            pb, pq = b.get("price_change_percentage_24h"), q.get("price_change_percentage_24h")
            pct = ((1 + pb / 100) / (1 + pq / 100) - 1) * 100 if pb is not None and pq is not None else None
            have[key] = _quote(key, sym, name, cross, pct)
    order = [it[0] for it in items]
    return [have[k] for k in order if k in have]


def fetch_fx(cur):
    """Сколько единиц валюты стоит 1 USDT (через CoinGecko)."""
    data = get_json(f"{CG}/simple/price?ids=tether&vs_currencies={cur}", 12)
    return float(data["tether"][cur])


def fetch_top(cur="usd"):
    q = urllib.parse.urlencode({"vs_currency": cur, "order": "market_cap_desc", "per_page": 100, "page": 1})
    data = get_json(f"{CG}/coins/markets?{q}", 15)
    if not isinstance(data, list):
        raise ValueError(str(data)[:120])
    return [(d["id"], d["symbol"], d["name"]) for d in data]


def fetch_chart(source, coin, symbol, cur, tf, fx, ctype="line", quote=None):
    """Возвращает [(время_мс, open, high, low, close)] в выбранной валюте. tf — таймфрейм свечи: 1s ... 1w."""
    if quote:
        cur, fx = quote, 1.0
    coin = parse_key(coin)[0]
    if source == "coingecko":
        q = urllib.parse.urlencode({"vs_currency": cur, "days": CG_DAYS[tf]})
        if ctype == "candles":
            data = get_json(f"{CG}/coins/{urllib.parse.quote(coin)}/ohlc?{q}", 15)
            if not isinstance(data, list) or not data:
                raise ValueError(str(data)[:120])
            return [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in data]
        data = get_json(f"{CG}/coins/{urllib.parse.quote(coin)}/market_chart?{q}", 15)
        pts = data.get("prices") if isinstance(data, dict) else None
        if not pts:
            raise ValueError(str(data)[:120])
        return [(p[0], p[1], p[1], p[1], p[1]) for p in pts if p[1] is not None]
    lim = TF_LIMIT[tf]
    qa = (quote or "usdt").upper()
    pair = symbol.upper() + qa
    if source in ("binance", "kucoin", "gate", "bitget"):   # у остальных бирж графики берём с Binance
        rows = binance_get(f"/api/v3/klines?symbol={pair}&interval={tf}&limit={lim}")
        pts = [(int(r[0]),) + tuple(float(x) for x in r[1:5]) for r in rows]
    elif source == "bybit":
        if tf not in BYBIT_TF:
            raise TimeframeError(f"на Bybit нет таймфрейма {TF_LABEL[tf]}")
        rows = get_json(f"https://api.bybit.com/v5/market/kline?category=spot&symbol={pair}&interval={BYBIT_TF[tf]}&limit={lim}")["result"]["list"]
        pts = sorted((int(r[0]),) + tuple(float(x) for x in r[1:5]) for r in rows)
    else:
        if tf not in OKX_TF:
            raise TimeframeError(f"на OKX нет таймфрейма {TF_LABEL[tf]}")
        inst = symbol.upper() + "-" + qa
        rows = get_json(f"https://www.okx.com/api/v5/market/candles?instId={inst}&bar={OKX_TF[tf]}&limit={min(lim, 300)}")["data"]
        pts = sorted((int(r[0]),) + tuple(float(x) for x in r[1:5]) for r in rows)
    if not pts:
        raise ValueError("empty chart")
    return [(t, o * fx, h * fx, l * fx, c * fx) for t, o, h, l, c in pts]


FNG_BANDS = ((25, "Кр. страх", "Крайний страх"), (45, "Страх", "Страх"), (56, "Нейтрально", "Нейтрально"),
              (76, "Жадность", "Жадность"), (101, "Кр. жадность", "Крайняя жадность"))


def fng_text(v, short=True):
    for top, s_, l_ in FNG_BANDS:
        if v < top:
            return s_ if short else l_
    return FNG_BANDS[-1][1 if short else 2]


def fng_color(v, red, green, mid="#ffd23f"):
    """Красный (страх) → жёлтый (нейтрально) → зелёный (жадность)."""
    v = max(0, min(100, v))
    return mix(red, mid, v / 50) if v < 50 else mix(mid, green, (v - 50) / 50)


def fetch_fng():
    data = get_json("https://api.alternative.me/fng/?limit=1", 10)
    item = data["data"][0]
    v = int(item["value"])
    if not 0 <= v <= 100:
        raise ValueError("bad fng value")
    return v


def parse_version(v):
    nums = re.findall(r"\d+", str(v))
    return tuple(int(x) for x in nums[:4]) or (0,)


def is_newer(a, b):
    return parse_version(a) > parse_version(b)


def clean_links(data):
    """Контакты и адреса из version.json: только строки разумной длины."""
    out = {}
    for k in ("contact", "donate_url"):
        v = data.get(k)
        if isinstance(v, str) and v.startswith(("https://", "http://", "tg://")) and len(v) < 300:
            out[k] = v
    don = []
    for d in data.get("donate") or []:
        if isinstance(d, dict) and isinstance(d.get("name"), str) and isinstance(d.get("address"), str):
            if 0 < len(d["address"]) < 200 and 0 < len(d["name"]) < 40:
                don.append((d["name"], d["address"]))
    if don or "donate" in data:
        out["donate"] = don[:6]
    return out


def fetch_update(url):
    data = get_json(url, 10)
    if not isinstance(data, dict) or not isinstance(data.get("version"), str):
        raise ValueError("bad manifest")
    return data


def download_update(info):
    """Скачивает новую версию и проверяет её: https, контрольная сумма, синтаксис, номер версии."""
    url = str(info.get("url", ""))
    if not url.startswith("https://"):
        raise ValueError("ссылка на файл обновления должна быть https")
    want = str(info.get("sha256", "")).lower()
    if len(want) != 64:
        raise ValueError("в version.json нет контрольной суммы sha256")
    raw = http_get(url, 40)
    if hashlib.sha256(raw).hexdigest() != want:
        raise ValueError("контрольная сумма не совпала — файл повреждён")
    text = raw.decode("utf-8")
    compile(text, "crypto_widget.py", "exec")
    if f'VERSION = "{info["version"]}"' not in text or "class CryptoWidget" not in text:
        raise ValueError("файл не похож на нужную версию виджета")
    return raw


def install_update(raw, path):
    """Заменяет файл программы новой версией, старая остаётся рядом как .bak."""
    new, bak = path + ".new", path + ".bak"
    with open(new, "wb") as f:
        f.write(raw)
    try:
        shutil.copy2(path, bak)
    except OSError:
        pass
    os.replace(new, path)


def restart_self():
    exe = sys.executable
    if IS_WIN and os.path.basename(exe).lower() == "python.exe":
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(w):
            exe = w
    subprocess.Popen([exe, os.path.abspath(__file__)], close_fds=True, creationflags=0x08000000 if IS_WIN else 0)


def fetch_search(query):
    """Поиск монет по названию или тикеру (CoinGecko), чтобы находить любые монеты, а не только топ-100."""
    data = get_json(f"{CG}/search?query={urllib.parse.quote(query)}", 10)
    return [(c["id"], c["symbol"], c["name"]) for c in data.get("coins", [])[:20] if c.get("id")]


def merge_candles(data, n):
    """Склеивает свечи так, чтобы их было не больше n (иначе они не поместятся на экране)."""
    if n < 1 or len(data) <= n:
        return list(data)
    g = -(-len(data) // n)
    out = []
    for i in range(0, len(data), g):
        ch = data[i:i + g]
        out.append((ch[0][0], ch[0][1], max(c[2] for c in ch), min(c[3] for c in ch), ch[-1][4]))
    return out


def zoom_view(a, b, frac, factor, n):
    """Масштаб графика: окно просмотра [a,b] (доли данных) сжимается/растягивается вокруг точки frac (0..1 внутри окна)."""
    span = b - a
    new = max(min(1.0, 10.0 / max(n, 1)), min(1.0, span * factor))
    anchor = a + frac * span
    a2 = max(0.0, min(1.0 - new, anchor - frac * new))
    return a2, a2 + new


def pan_view(a, b, shift):
    span = b - a
    a2 = max(0.0, min(1.0 - span, a + shift))
    return a2, a2 + span


BASE_W, BASE_H = 360, 560
SCALE_MIN, SCALE_MAX = 0.4, 1.5


def clamp_scale(v):
    """Масштаб окна: от 40% до 150%, шаг 5%."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 1.0
    return max(SCALE_MIN, min(SCALE_MAX, round(v * 20) / 20))


def parse_rss(xml_bytes, source, limit=20):
    items = []
    root = ET.fromstring(xml_bytes)
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        if not title or not link:
            continue
        ts = 0.0
        raw = it.findtext("pubDate")
        if raw:
            try:
                d = parsedate_to_datetime(raw)
                if d.tzinfo is None:
                    d = d.replace(tzinfo=timezone.utc)
                ts = d.timestamp()
            except (TypeError, ValueError):
                pass
        items.append({"title": title, "link": link, "ts": ts, "source": source})
        if len(items) >= limit:
            break
    return items


def fetch_news(lang):
    langs = ("ru", "en") if lang == "all" else (lang,)
    items, errors = [], 0
    for lg in langs:
        for source, url in FEEDS[lg]:
            try:
                items.extend(parse_rss(http_get(url, 15), source))
            except Exception:
                errors += 1
    if not items and errors:
        raise ValueError("feeds unavailable")
    items.sort(key=lambda x: x["ts"], reverse=True)
    return items[:50]


# ----------------------------------------------------------------- форматирование и цвета
def fmt_price(v, cur):
    if v is None:
        return "—"
    if cur in CRYPTO_QUOTES:                      # цена в BTC / ETH: нужны знаки после запятой
        return f"{v:,.4f}".replace(",", " ") if v >= 1 else (f"{v:.8f}".rstrip("0").rstrip(".") or "0")
    if v >= 1000:
        s = f"{v:,.0f}".replace(",", " ")
    elif v >= 1:
        s = f"{v:,.2f}".replace(",", " ")
    elif v >= 0.01:
        s = f"{v:.4f}"
    else:
        s = f"{v:.8f}".rstrip("0")
    return f"{s} ₽" if cur == "rub" else f"{CURRENCIES.get(cur, '')}{s}"


def fmt_pct(p):
    return "—" if p is None else f"{p:+.2f}%"


def ago(ts, now=None):
    if not ts:
        return ""
    d = int((now or time.time()) - ts)
    if d < 90:
        return "только что"
    if d < 3600:
        return f"{d // 60} мин назад"
    if d < 86400:
        return f"{d // 3600} ч назад"
    return f"{d // 86400} дн назад"


def mix(color, other, f):
    """Смешивает два #rrggbb: f=0 — первый, f=1 — второй."""
    a = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * f):02x}" for x, y in zip(a, b))


def is_dark(color):
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return (0.299 * r + 0.587 * g + 0.114 * b) < 140


def make_theme(cfg):
    p = PRESETS[cfg["theme"]]
    bg = cfg["bg_custom"] or p["bg"]
    accent = cfg["accent_custom"] or p["accent"]
    dark = is_dark(bg)
    pole = "#ffffff" if dark else "#000000"
    card = p["card"] if (p["card"] and not cfg["bg_custom"]) else mix(bg, pole, 0.07)
    fg = "#ffffff" if dark else "#000000"
    return {"bg": bg, "card": card, "hover": mix(card, accent, 0.18), "fg": fg, "dim": mix(bg, fg, 0.78),
            "line": mix(card, accent, 0.4), "accent": accent, "accent2": p["accent2"],
            "up": "#00ff55" if dark else "#008a2e", "down": "#ff1f1f" if dark else "#d80000", "dark": dark}


def scale_points(values, x0, y0, x1, y1):
    """Переводит ряд значений в координаты холста. Возвращает (точки, min, max)."""
    n = len(values)
    lo, hi = min(values), max(values)
    span = (hi - lo) or (abs(hi) * 0.01 or 1.0)
    pts = []
    for i, v in enumerate(values):
        x = x0 + (x1 - x0) * (i / (n - 1) if n > 1 else 0.5)
        y = y1 - (y1 - y0) * ((v - lo) / span)
        pts.append((x, y))
    return pts, lo, hi


def chart_date(ts_ms, tf):
    d = datetime.fromtimestamp(ts_ms / 1000)
    fmt = {"1s": "%H:%M:%S", "1m": "%H:%M", "1d": "%d.%m.%y", "3d": "%d.%m.%y", "1w": "%d.%m.%y",
           "1M": "%m.%Y"}.get(tf, "%d.%m %H:%M")
    return d.strftime(fmt)


def work_area(root):
    """Рабочая область экрана без панели задач: (x0, y0, x1, y1)."""
    if IS_WIN:
        try:
            import ctypes
            from ctypes import wintypes
            r = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(r), 0):    # SPI_GETWORKAREA
                return (r.left, r.top, r.right, r.bottom)
        except Exception:
            pass
    return (0, 0, root.winfo_screenwidth(), root.winfo_screenheight())


def strip_geometry(area, w, h, pos, x=None, full=False, y=None):
    """Положение полосы: прижата к верхнему/нижнему краю рабочей области."""
    x0, y0, x1, y1 = area
    aw = x1 - x0
    w = aw if full else min(w, aw)
    x = x0 + (aw - w) // 2 if (x is None or full) else max(x0, min(x, x1 - w))
    if y is None:
        y = y0 if pos == "top" else y1 - h
    else:
        y = max(y0, min(y, y1 - h))
    return x, y, w, h


def strip_pos_for(y, h, area):
    """К какому краю прилипнет полоса, если её отпустили на высоте y."""
    return "top" if y + h / 2 < (area[1] + area[3]) / 2 else "bottom"


def clamp_window(x, y, w, h, sw, sh, margin=48):
    return max(0, min(x, sw - w)), max(0, min(y, sh - h - margin))


def window_pos(root_rect, size, screen, strip="off", gap=12, shift=0):
    """Где открыть окно настроек: рядом с виджетом (под полосой / над полосой), но целиком на экране."""
    rx, ry, rw, rh = root_rect
    w, h = size
    sw, sh = screen
    if strip == "top":
        x, y = rx, ry + rh + gap
    elif strip == "bottom":
        x, y = rx, ry - h - gap
    else:
        x = rx - w - gap
        if x < 0:
            x = rx + rw + gap
        y = ry
    return clamp_window(x + shift, y + shift, w, h, sw, sh)


def set_autostart(enabled):
    if not IS_WIN:
        return False
    import winreg
    exe = sys.executable
    if exe.lower().endswith("python.exe"):
        exe = exe[:-10] + "pythonw.exe"
    cmd = f'"{exe}"' if getattr(sys, "frozen", False) else f'"{exe}" "{os.path.abspath(__file__)}"'
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                        winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, "CryptoWidget", 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, "CryptoWidget")
            except FileNotFoundError:
                pass
    return True


def autostart_enabled():
    if not IS_WIN:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
            winreg.QueryValueEx(k, "CryptoWidget")
            return True
    except OSError:
        return False


# ----------------------------------------------------------------- вспомогательные виджеты
class ScrollFrame(tk.Frame):
    """Прокручиваемый список. Колесо мыши работает над любым вложенным элементом (один общий обработчик)."""
    _wheel_bound = False

    def __init__(self, parent, bg, on_width=None, scrollbar=False):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, yscrollincrement=26)
        if scrollbar:
            sb = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
            sb.pack(side="right", fill="y")
            self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.on_width = on_width
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._resize)
        if not ScrollFrame._wheel_bound:
            ScrollFrame._wheel_bound = True
            self.bind_all("<MouseWheel>", ScrollFrame._on_wheel, add="+")

    def _resize(self, e):
        self.canvas.itemconfigure(self.win, width=e.width)
        if self.on_width:
            self.on_width(e.width)

    @staticmethod
    def _on_wheel(e):
        try:
            w = e.widget.winfo_containing(e.x_root, e.y_root)
        except Exception:
            return
        while w is not None:
            if isinstance(w, ScrollFrame):
                w.scroll(e.delta)
                return
            w = getattr(w, "master", None)

    def scroll(self, delta):
        if self.inner.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-delta / 120) or (-1 if delta > 0 else 1), "units")

    def clear(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self.canvas.yview_moveto(0)


class GradientBar(tk.Canvas):
    """Тонкая неоновая линия-градиент."""

    def __init__(self, parent, c1, c2, bg, height=2):
        super().__init__(parent, height=height, bg=bg, highlightthickness=0, bd=0)
        self.c1, self.c2 = c1, c2
        self.bind("<Configure>", lambda e: self.redraw(e.width))

    def redraw(self, w):
        self.delete("all")
        steps = 48
        h = int(self.cget("height"))
        for i in range(steps):
            self.create_rectangle(w * i / steps, 0, w * (i + 1) / steps + 1, h, fill=mix(self.c1, self.c2, i / (steps - 1)), outline="")


def bind_tree(widget, sequence, func):
    widget.bind(sequence, func)
    for child in widget.winfo_children():
        bind_tree(child, sequence, func)


# ----------------------------------------------------------------- виджет
class CryptoWidget:
    def __init__(self):
        self.cfg = load_config()
        set_lang(self.cfg["lang"])
        self.root = tk.Tk()
        self.root.title("Crypto Widget")
        self.root.overrideredirect(True)
        self.root.minsize(100, 16)
        self.scale = clamp_scale(self.cfg["scale"])
        self.cfg["scale"] = self.scale
        self._resizing = False
        self._pending_scale = self.scale
        self._scale_job = None
        self.view = [0.0, 1.0]
        self.chart_inflight = False
        self.search_results = []
        self._search_job = None
        self._plot = (0, 1)
        self._pan = None
        self.q = queue.Queue()
        self.markets = {}
        self.market_error = ""
        self.updated = 0.0
        self.latency = None
        self.inflight = False
        self.news = []
        self.news_error = ""
        self.chart = None
        self.chart_error = ""
        self.top_coins = []
        self.names = {c[0]: (c[1], c[2]) for c in FALLBACK_COINS}
        for cid, v in self.cfg["names"].items():
            if isinstance(v, (list, tuple)) and len(v) == 2:
                self.names[cid] = (v[0], v[1])
        self.fx = {}          # валюта -> (курс за 1 USDT, время)
        self.fx_inflight = False
        self.hist = {}
        self.prev = {}
        self.rows = {}
        self.rows_sig = None
        self.tab = "rates"
        self.settings_win = None
        self.look_win = None
        self.coins_win = None
        self.win_pos = {}
        self._last_search = ""
        self.fng = None
        self.fng_lbl = None
        self.fng_row = None
        self.update_info = None
        self.update_win = None
        self.about_win = None
        self.about_status = None
        self._updating = False
        self.links = {"contact": CONTACT_URL, "donate_url": DONATE_URL, "donate": list(DONATE)}
        self.strip_rows = {}
        self.strip_cells = []
        self._strip_shown = -1
        self.strip_frame = None
        self.strip_warn = None
        self._strip_req = None
        self.coin_job = None
        self.geom_job = None
        self.news_labels = []
        self._last_cache = 0.0
        self._load_cache()
        sw = self.root.winfo_screenwidth()
        x = self.cfg["x"] if self.cfg["x"] is not None else max(0, sw - self.win_w() - 20)
        self.root.geometry(f"{self.win_w()}x{self.win_h()}+{int(x)}+{int(self.cfg['y'])}")
        self.root.bind("<Configure>", self._on_configure)
        self.build_ui()
        self.apply_window()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind_all("<Control-MouseWheel>", self._zoom_wheel)
        self.poll()
        self.tick()
        self.refresh_news()
        self.refresh_fng()
        self.root.after(8000, self.update_tick)
        self.root.after(300000, self.news_tick)
        self.root.after(2000, self.chart_tick)
        self.keep_on_top()

    # --- служебное
    def _load_cache(self):
        try:
            with open(CACHE_PATH, encoding="utf-8") as f:
                c = json.load(f)
            if c.get("source") == self.cfg["source"] and c.get("currency") == self.cfg["currency"]:
                self.markets = {d["id"]: d for d in c.get("markets", []) if "id" in d}
                self.updated = c.get("updated", 0.0)
            self.news = c.get("news", [])
            if isinstance(c.get("fng"), int):
                self.fng = c["fng"]
            lk = c.get("links")
            if isinstance(lk, dict):
                for k in ("contact", "donate_url"):
                    if isinstance(lk.get(k), str) and lk[k]:
                        self.links[k] = lk[k]
                don = [tuple(d) for d in lk.get("donate", []) if isinstance(d, (list, tuple)) and len(d) == 2
                       and all(isinstance(x, str) for x in d)]
                if don:
                    self.links["donate"] = don
        except (OSError, ValueError, TypeError):
            pass

    def _save_cache(self, force=False):
        if not force and time.time() - self._last_cache < 20:
            return
        self._last_cache = time.time()
        slim = [{k: v for k, v in d.items() if k != "sparkline_in_7d"} for d in self.markets.values()]
        save_json(CACHE_PATH, {"markets": slim, "news": self.news[:30], "updated": self.updated,
                               "source": self.cfg["source"], "currency": self.cfg["currency"], "fng": self.fng,
                               "links": {"contact": self.links["contact"], "donate_url": self.links["donate_url"],
                                         "donate": [list(d) for d in self.links["donate"]]}})

    def save(self):
        save_json(CONFIG_PATH, self.cfg)

    def apply_window(self):
        self.root.attributes("-alpha", float(self.cfg["alpha"]))
        self.root.attributes("-topmost", bool(self.cfg["topmost"]))

    def keep_on_top(self):
        if self.cfg["topmost"]:
            try:
                self.root.attributes("-topmost", True)
            except tk.TclError:
                return
        self.root.after(3000, self.keep_on_top)

    def close(self):
        self.save()
        self._save_cache(force=True)
        self.root.destroy()

    def _on_configure(self, e):
        if e.widget is not self.root:
            return
        if self.geom_job:
            self.root.after_cancel(self.geom_job)
        self.geom_job = self.root.after(300, self._store_geometry)

    def _store_geometry(self):
        self.geom_job = None
        if self._resizing:
            self.geom_job = self.root.after(300, self._store_geometry)
            return
        if self.strip_on:
            self.cfg["strip_x"] = self.root.winfo_x()
        else:
            self.cfg["x"], self.cfg["y"] = self.root.winfo_x(), self.root.winfo_y()
        self.save()

    def win_w(self):
        return round(BASE_W * self.scale)

    def win_h(self):
        return self.px(38) if self.cfg["compact"] else round(BASE_H * self.scale)

    def apply_scale(self, value):
        """Меняет размер всего окна целиком: шрифты, графики и отступы уменьшаются/растут вместе с ним."""
        new = clamp_scale(value)
        self._resizing = False
        changed = new != self.scale
        self.scale = self.cfg["scale"] = new
        self._pending_scale = new
        self.save()
        if getattr(self, "scale_var", None) is not None:
            try:
                self.scale_var.set(round(new * 100))
            except tk.TclError:
                pass
        if self.strip_on:
            if changed:
                self.build_ui()
        elif changed or self.root.winfo_width() != self.win_w():
            self.root.geometry(f"{self.win_w()}x{self.win_h()}")
            self.build_ui()

    def _scale_slider(self, v):
        if self._scale_job:
            self.root.after_cancel(self._scale_job)
        self._scale_job = self.root.after(300, lambda: self.apply_scale(float(v) / 100))

    def _zoom_wheel(self, e):
        self.apply_scale(self.scale + (0.05 if e.delta > 0 else -0.05))

    def F(self, family, size, *style):
        return (family, max(8, round(size * self.scale))) + tuple(style)

    def Fm(self, family, size, minimum, *style):
        """Шрифт с нижним порогом: важные цифры остаются читаемыми даже в маленьком окне."""
        return (family, max(minimum, round(size * self.scale))) + tuple(style)

    @property
    def strip_on(self):
        return self.cfg["strip"] in ("top", "bottom")

    @property
    def small(self):
        return self.scale < 0.8

    def px(self, n):
        return max(1, round(n * self.scale))

    def base_sym(self, cid):
        if cid in self.names:
            return self.names[cid][0].upper()
        m = self.markets.get(cid)
        return str(m.get("symbol", cid)).upper() if m else cid[:5].upper()

    def sym(self, key):
        cid, quote = parse_key(key)
        base = self.base_sym(cid)
        return f"{base}/{quote.upper()}" if quote else base

    def coin_name(self, key):
        return self.names.get(parse_key(key)[0], ("", key))[1]

    def cur_of(self, key):
        """Валюта, в которой показана цена этой строки: BTC/ETH для пар, иначе общая валюта."""
        return parse_key(key)[1] or self.disp_cur()

    def coin_items(self):
        out = []
        for key in self.cfg["coins"]:
            cid, quote = parse_key(key)
            sym, name = self.names.get(cid, (cid[:5], cid))
            out.append((key, sym, name, quote))
        return out

    def src_name(self):
        return SOURCES[self.cfg["source"]]

    def disp_cur(self):
        """Валюта, в которой реально показываем цены."""
        cur = self.cfg["currency"]
        if self.cfg["source"] == "coingecko" or cur == "usd" or cur in self.fx:
            return cur
        return "usd"

    def fx_rate(self):
        cur = self.cfg["currency"]
        if self.cfg["source"] == "coingecko" or cur == "usd":
            return 1.0
        return self.fx[cur][0] if cur in self.fx else 1.0

    def interval(self):
        iv = max(1, int(self.cfg["interval"]))
        return max(iv, COINGECKO_MIN_INTERVAL) if self.cfg["source"] == "coingecko" else iv

    # --- фоновые задачи
    def bg(self, kind, fn, *args, key=None):
        def work():
            t0 = time.time()
            try:
                self.q.put((kind, key, fn(*args), None, time.time() - t0))
            except Exception as e:
                self.q.put((kind, key, None, e, time.time() - t0))
        threading.Thread(target=work, daemon=True).start()

    def poll(self):
        try:
            while True:
                kind, key, data, err, took = self.q.get_nowait()
                getattr(self, "on_" + kind)(key, data, err, took)
        except queue.Empty:
            pass
        except tk.TclError:
            return
        self.root.after(100, self.poll)

    @staticmethod
    def err_text(e):
        if "429" in str(e):
            return "лимит запросов, подожду"
        if isinstance(e, TimeframeError):
            return str(e)
        if isinstance(e, urllib.error.HTTPError) and e.code in (403, 451):
            return "источник недоступен в вашем регионе"
        return "нет связи" if isinstance(e, OSError) else "ошибка данных"

    def tick(self):
        try:
            self.ensure_fx()
            if not self.inflight:
                self.refresh_markets()
        except tk.TclError:
            return
        self.root.after(self.interval() * 1000, self.tick)

    def news_tick(self):
        self.refresh_news()
        self.refresh_fng()
        self.root.after(300000, self.news_tick)

    def chart_delay(self):
        """Как часто обновлять график: для секундных свечей — каждую секунду."""
        if self.cfg["source"] == "coingecko":
            return 60000
        return {"1s": 1000, "1m": 5000, "3m": 10000}.get(self.cfg["tf"], 15000)

    def chart_tick(self):
        if self.tab == "chart" and not self.chart_inflight and not self.strip_on:
            self.refresh_chart()
        self.root.after(self.chart_delay(), self.chart_tick)

    def ensure_fx(self):
        cur = self.cfg["currency"]
        if self.cfg["source"] == "coingecko" or cur == "usd" or self.fx_inflight:
            return
        if cur not in self.fx or time.time() - self.fx[cur][1] > 300:
            self.fx_inflight = True
            self.bg("fx", fetch_fx, cur, key=cur)

    def on_fx(self, key, data, err, took):
        self.fx_inflight = False
        if not err and key == self.cfg["currency"]:
            self.fx[key] = (data, time.time())
            self.markets = {}
            self.hist = {}
            self.rows_sig = None
            self.refresh_markets()

    def quote_key(self):
        return (self.cfg["source"], tuple(self.cfg["coins"]), self.disp_cur())

    def refresh_markets(self):
        self.inflight = True
        self.bg("markets", fetch_quotes, self.cfg["source"], self.coin_items(), self.disp_cur(), self.fx_rate(),
                key=self.quote_key())

    def on_markets(self, key, data, err, took):
        self.inflight = False
        if key != self.quote_key():
            self.refresh_markets()
            return
        if err:
            self.market_error = self.err_text(err)
        else:
            self.market_error = ""
            self.latency = took
            self.markets = {d["id"]: d for d in data}
            self.updated = time.time()
            if self.cfg["source"] != "coingecko":
                for d in data:
                    self.hist.setdefault(d["id"], deque(maxlen=HIST_LEN)).append(d["current_price"])
            self._save_cache()
        self.render_rates()
        self.update_status()
        if self.tab == "chart":
            self.update_chart_live()

    def refresh_news(self):
        self.bg("news", fetch_news, self.cfg["news_lang"], key=self.cfg["news_lang"])

    def refresh_fng(self):
        if self.cfg["fng"]:
            self.bg("fng", fetch_fng)

    def on_fng(self, key, data, err, took):
        if err or not isinstance(data, int):
            return
        self.fng = data
        self.update_fng()

    def update_fng(self):
        """Обновляет цифру индекса страха и жадности: сверху в окне и в начале полосы."""
        v = self.fng
        t = self.t
        shown = self.cfg["fng"]
        col = fng_color(v, t["down"], t["up"]) if v is not None else t["dim"]
        num = "—" if v is None else str(v)
        try:
            if self.fng_lbl is not None:
                if not shown:
                    self.fng_lbl.configure(text="")
                elif self.small or v is None:
                    self.fng_lbl.configure(text=f"F&G {num}" if v is None else num, fg=col)
                else:
                    self.fng_lbl.configure(text=f"F&G {num} {fng_text(v)}", fg=col)
            if self.fng_row is not None:
                self.fng_row["price"].configure(text=num, fg=col)
        except tk.TclError:
            pass

    def on_news(self, key, data, err, took):
        if key != self.cfg["news_lang"]:
            return
        if err:
            self.news_error = self.err_text(err)
        else:
            self.news_error = ""
            self.news = data
        self.render_news()

    def chart_key(self):
        return (self.cfg["source"], self.cfg["chart_coin"], self.cur_of(self.cfg["chart_coin"]), self.cfg["tf"], self.cfg["chart_type"])

    def refresh_chart(self):
        coin = self.cfg["chart_coin"]
        cid, quote = parse_key(coin)
        sym = self.names.get(cid, (cid[:5], cid))[0]
        self.chart_inflight = True
        self.bg("chart", fetch_chart, self.cfg["source"], coin, sym, self.disp_cur(), self.cfg["tf"], self.fx_rate(),
                self.cfg["chart_type"], quote, key=self.chart_key())

    def on_chart(self, key, data, err, took):
        self.chart_inflight = False
        if key != self.chart_key():
            return
        if err:
            self.chart_error = ("нет пары на " + self.src_name()) if isinstance(err, urllib.error.HTTPError) and err.code == 400 \
                else self.err_text(err)
            self.chart = None
        else:
            self.chart_error = ""
            self.chart = (key, data)
        self.draw_chart()

    def on_search(self, key, data, err, took):
        if err or key != self.search_var.get().strip().lower().split("/")[0].strip():
            return
        self.search_results = data
        for cid, s_, n in data:
            self.names.setdefault(cid, (s_, n))
        self.render_coin_list()

    def on_top(self, key, data, err, took):
        if not err and data:
            self.top_coins = data
            for cid, s, n in data:
                self.names[cid] = (s, n)
            self.render_coin_list()

    # --- интерфейс
    def build_ui(self):
        t = self.t = make_theme(self.cfg)
        for w in self.root.winfo_children():
            if w not in self.tool_wins():
                w.destroy()
        self.root.configure(bg=mix(t["bg"], t["accent"], 0.55))   # тонкая неоновая рамка
        self.rows, self.rows_sig = {}, None
        shell = self.shell = tk.Frame(self.root, bg=t["bg"])
        shell.pack(fill="both", expand=True, padx=1, pady=1)

        self.header = tk.Frame(shell, bg=t["bg"], height=self.px(34))
        self.header.pack(fill="x")
        self.title = tk.Label(self.header, text=("₿" if self.small else "₿ CRYPTO"), bg=t["bg"], fg=t["accent"], font=self.F("Consolas", 13, "bold"))
        self.title.pack(side="left", padx=(self.px(12), 4), pady=self.px(6))
        self.fng_lbl = tk.Label(self.header, text="", bg=t["bg"], fg=t["dim"], font=self.Fm("Consolas", 10, 10, "bold"))
        if self.cfg["fng"]:
            self.fng_lbl.pack(side="left", padx=(4, 0))
        items = [("✕", self.close), ("–", self.toggle_compact), ("⚙", self.open_settings), ("⟳", self.refresh_all)]
        if self.has_links() and not self.small:
            items.append(("♥", self.open_about))
        if self.update_info:
            items.append(("⬆", self.open_update))
        for text, cmd in items:
            rest = t["accent"] if text == "⬆" else t["dim"]
            b = tk.Label(self.header, text=text, bg=t["bg"], fg=rest, font=self.F("Segoe UI", 12), cursor="hand2", width=(2 if self.small else 3))
            b.pack(side="right")
            b.bind("<Button-1>", lambda e, c=cmd: c())
            b.bind("<Enter>", lambda e, w=b: w.configure(fg=t["accent"]))
            b.bind("<Leave>", lambda e, w=b, r=rest: w.configure(fg=r))
        for w in (self.header, self.title):
            w.bind("<ButtonPress-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)
            w.bind("<Button-3>", self._menu)
        self.glow = GradientBar(shell, t["accent"], t["accent2"], t["bg"])
        self.glow.pack(fill="x")

        self.statusbar = tk.Frame(shell, bg=t["bg"])
        self.statusbar.pack(fill="x", padx=10, pady=(6, 0))
        self.src_chip = tk.Label(self.statusbar, text="", bg=t["card"], fg=t["fg"], font=self.F("Consolas", 9, "bold"),
                                 cursor="hand2", padx=self.px(8), pady=2, highlightthickness=1, highlightbackground=t["line"])
        self.src_chip.pack(side="left")
        self.src_chip.bind("<Button-1>", self._source_menu)
        self.status = tk.Label(self.statusbar, text="", bg=t["bg"], fg=t["dim"], font=self.F("Consolas", 8))
        if not self.small:
            self.status.pack(side="right")

        self.tabbar = tk.Frame(shell, bg=t["bg"])
        self.tabbar.pack(fill="x", padx=10, pady=(6, 0))
        self.tab_btns, self.tab_marks = {}, {}
        for key, text in (("rates", "Курсы"), ("chart", "График"), ("news", "Нов." if self.scale < 0.6 else "Новости")):
            cell = tk.Frame(self.tabbar, bg=t["bg"])
            cell.pack(side="left", padx=(0, 2 if self.small else 6))
            b = tk.Label(cell, text=text, bg=t["bg"], fg=t["dim"], font=self.F("Segoe UI", 10, "bold"), cursor="hand2", padx=(3 if self.small else 8), pady=3)
            b.pack()
            mark = tk.Frame(cell, bg=t["bg"], height=2)
            mark.pack(fill="x")
            b.bind("<Button-1>", lambda e, k=key: self.show_tab(k))
            self.tab_btns[key], self.tab_marks[key] = b, mark

        self.body = tk.Frame(shell, bg=t["bg"])
        self.body.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        self.rates_sf = ScrollFrame(self.body, t["bg"])
        self.chart_frame = tk.Frame(self.body, bg=t["bg"])
        self.news_sf = ScrollFrame(self.body, t["bg"], on_width=self._news_width)
        self._build_chart_frame()
        self.grip = tk.Label(shell, text="◢", bg=t["bg"], fg=t["accent"], cursor="size_nw_se", font=self.F("Segoe UI", 9))
        self.grip.place(relx=1.0, rely=1.0, anchor="se")
        self.grip.bind("<B1-Motion>", self._resize_drag)
        self.grip.bind("<ButtonRelease-1>", lambda e: self.apply_scale(self._pending_scale))
        if not getattr(self, "_focus_bound", False):
            self._focus_bound = True
            self.root.bind("<Button-1>", lambda e: self.root.focus_force(), add="+")
        self.show_tab(self.tab)
        self.render_rates()
        self.render_news()
        self.update_status()
        self.update_fng()
        self.strip_rows, self.strip_cells, self.strip_frame, self.strip_warn, self._strip_req = {}, [], None, None, None
        self.fng_row = None
        if self.strip_on:
            self.build_strip()
        elif self.cfg["compact"]:
            for w in (self.statusbar, self.tabbar, self.body):
                w.pack_forget()
            self.grip.place_forget()
            self.root.geometry(f"{self.win_w()}x{self.win_h()}")

    def _build_chart_frame(self):
        t, f = self.t, self.chart_frame
        top = tk.Frame(f, bg=t["bg"])
        top.pack(fill="x", pady=(2, 4))
        self.coin_var = tk.StringVar(value=self.sym(self.cfg["chart_coin"]))
        self.coin_menu = tk.OptionMenu(top, self.coin_var, "")
        self.coin_menu.configure(bg=t["card"], fg=t["accent"], activebackground=t["hover"], activeforeground=t["fg"],
                                 highlightthickness=1, highlightbackground=t["line"], bd=0, font=self.F("Consolas", 10, "bold"))
        self.coin_menu["menu"].configure(bg=t["card"], fg=t["fg"], activebackground=t["accent"], activeforeground=t["bg"])
        self.coin_menu.pack(side="left")
        self.fill_coin_menu()
        self.type_btns = {}
        self.type_toggle = None
        if self.small:        # в маленьком окне одна кнопка переключает свечи и линию
            self.type_toggle = tk.Label(top, text="", bg=t["bg"], fg=t["accent"], font=self.F("Consolas", 9, "bold"),
                                        cursor="hand2", padx=4)
            self.type_toggle.pack(side="left", padx=(4, 0))
            self.type_toggle.bind("<Button-1>", lambda e: self.set_chart_type("line" if self.cfg["chart_type"] == "candles" else "candles"))
        else:
            for key, text in (("candles", "Свечи"), ("line", "Линия")):
                b = tk.Label(top, text=text, bg=t["bg"], fg=t["dim"], font=self.F("Consolas", 9, "bold"), cursor="hand2", padx=4)
                b.pack(side="left", padx=(6, 0))
                b.bind("<Button-1>", lambda e, k=key: self.set_chart_type(k))
                self.type_btns[key] = b
        tfrow = tk.Frame(f, bg=t["bg"])
        tfrow.pack(fill="x", pady=(0, 4))
        self.tf_btns = {}
        for text, tf in TIMEFRAMES:
            if self.small and tf not in ("1s", "1m", "15m", "1h", "1d"):
                continue
            b = tk.Label(tfrow, text=text, bg=t["bg"], fg=t["dim"], font=self.F("Consolas", 10, "bold"), cursor="hand2",
                         padx=(2 if self.small else 5))
            b.pack(side="left")
            b.bind("<Button-1>", lambda e, k=tf: self.set_tf(k))
            self.tf_btns[tf] = b
        self.tf_more = tk.Label(tfrow, text="▾", bg=t["bg"], fg=t["accent"], font=self.F("Consolas", 10, "bold"),
                                cursor="hand2", padx=(2 if self.small else 5))
        self.tf_more.pack(side="left")
        self.tf_more.bind("<Button-1>", lambda e: self._chart_menu(e, at_widget=self.tf_more))
        self.chart_info = tk.Label(f, text="", bg=t["bg"], fg=t["fg"], font=self.Fm("Consolas", 22, 14, "bold"), anchor="w")
        self.chart_info.pack(fill="x")
        self.chart_sub = tk.Label(f, text="", bg=t["bg"], fg=t["dim"], font=self.F("Consolas", 10, "bold"), anchor="w", justify="left",
                                  wraplength=self.px(330))
        self.chart_sub.pack(fill="x")
        self.chart_sub2 = tk.Label(f, text="", bg=t["bg"], fg=t["dim"], font=self.F("Consolas", 9), anchor="w", justify="left",
                                   wraplength=self.px(330))
        self.chart_sub2.pack(fill="x")
        self.canvas = tk.Canvas(f, bg=t["card"], highlightthickness=1, highlightbackground=t["line"], bd=0)
        self.canvas.pack(fill="both", expand=True, pady=(6, 0))
        self.canvas.bind("<Configure>", lambda e: self.draw_chart())
        self.canvas.bind("<Motion>", self._chart_hover)
        self.canvas.bind("<Leave>", lambda e: self.canvas.delete("hover"))
        self.canvas.bind("<MouseWheel>", self._chart_wheel)
        self.canvas.bind("<ButtonPress-1>", self._pan_start)
        self.canvas.bind("<B1-Motion>", self._pan_move)
        self.canvas.bind("<Double-Button-1>", self._view_reset)
        self.canvas.bind("<Button-3>", self._chart_menu)
        self._chart_pts = None
        self._mark_period()

    def fill_coin_menu(self):
        menu = self.coin_menu["menu"]
        menu.delete(0, "end")
        for cid in self.cfg["coins"]:
            menu.add_command(label=self.sym(cid), command=lambda c=cid: self.set_chart_coin(c))

    def set_chart_coin(self, cid):
        self.cfg["chart_coin"] = cid
        self.coin_var.set(self.sym(cid))
        self.save()
        self.view = [0.0, 1.0]
        self.chart = None
        self.draw_chart()
        self.refresh_chart()

    def set_tf(self, tf):
        self.cfg["tf"] = tf
        self._mark_period()
        self.save()
        self.view = [0.0, 1.0]
        self.chart = None
        self.draw_chart()
        self.refresh_chart()

    def set_chart_type(self, kind):
        self.cfg["chart_type"] = kind
        self._mark_period()
        self.save()
        self.view = [0.0, 1.0]
        self.chart = None
        self.draw_chart()
        self.refresh_chart()

    def _mark_period(self):
        for d, b in self.tf_btns.items():
            b.configure(fg=self.t["accent"] if d == self.cfg["tf"] else self.t["dim"])
        shown = self.cfg["tf"] in self.tf_btns
        self.tf_more.configure(text="▾" if shown else f"{TF_LABEL[self.cfg['tf']]} ▾")
        for k, b in self.type_btns.items():
            b.configure(fg=self.t["accent"] if k == self.cfg["chart_type"] else self.t["dim"])
        if self.type_toggle is not None:
            self.type_toggle.configure(text="Свечи" if self.cfg["chart_type"] == "candles" else "Линия")

    def show_tab(self, tab):
        self.tab = tab
        t = self.t
        for k, b in self.tab_btns.items():
            b.configure(fg=t["accent"] if k == tab else t["dim"])
            self.tab_marks[k].configure(bg=t["accent"] if k == tab else t["bg"])
        for fr in (self.rates_sf, self.chart_frame, self.news_sf):
            fr.pack_forget()
        {"rates": self.rates_sf, "chart": self.chart_frame, "news": self.news_sf}[tab].pack(fill="both", expand=True)
        if tab == "chart":
            if self.cfg["chart_coin"] not in self.cfg["coins"]:
                self.cfg["chart_coin"] = self.cfg["coins"][0]
            self.coin_var.set(self.sym(self.cfg["chart_coin"]))
            self.fill_coin_menu()
            self.root.update_idletasks()
            self.draw_chart()
            self.refresh_chart()

    # --- источник и статус
    def _source_menu(self, e):
        m = tk.Menu(self.root, tearoff=0, bg=self.t["card"], fg=self.t["fg"], activebackground=self.t["accent"],
                    activeforeground=self.t["bg"])
        for key, name in SOURCES.items():
            m.add_command(label=("● " if key == self.cfg["source"] else "   ") + name + "  —  " + SOURCE_INFO[key],
                          command=lambda k=key: self.set_source(k))
        m.tk_popup(e.x_root, e.y_root)

    def set_source(self, key):
        if key == self.cfg["source"]:
            return
        self.cfg["source"] = key
        self.save()
        self.markets, self.hist, self.chart = {}, {}, None
        self.market_error, self.updated, self.latency = "", 0.0, None
        self.rows_sig = None
        self.render_rates()
        self.update_status()
        if getattr(self, "source_var", None) is not None:
            self.source_var.set(SOURCES[key])
        if not self.inflight:
            self.refresh_markets()
        if self.tab == "chart":
            self.draw_chart()
            self.refresh_chart()

    def update_status(self):
        t = self.t
        age = time.time() - self.updated if self.updated else None
        if self.market_error:
            dot, col = "●", t["down"]
        elif age is not None and age < self.interval() * 3 + 5:
            dot, col = "●", t["up"]
        else:
            dot, col = "●", t["dim"]
        cur = self.disp_cur()
        if self.small:
            self.src_chip.configure(text=f"{dot} {self.src_name()} ▾")
        else:
            self.src_chip.configure(text=f"{dot} {self.src_name()}  {'USDT' if self.cfg['source'] != 'coingecko' and cur == 'usd' else cur.upper()} ▾")
        # цвет точки: у Label один цвет на весь текст, поэтому красим рамку чипа
        self.src_chip.configure(highlightbackground=col)
        if self.market_error:
            txt = self.market_error + (f" · данные от {datetime.fromtimestamp(self.updated):%H:%M:%S}" if self.updated else "")
        elif self.updated:
            ms = f" · {int(self.latency * 1000)} мс" if self.latency is not None else ""
            txt = f"{datetime.fromtimestamp(self.updated):%H:%M:%S}{ms}"
        else:
            txt = "загрузка…"
        extra = ""
        if self.cfg["currency"] != "usd" and self.cfg["source"] != "coingecko" and self.disp_cur() == "usd":
            extra = " · курс валюты…"
        self.status.configure(text=txt + extra, fg=t["down"] if self.market_error else t["dim"])

    def refresh_all(self):
        self.refresh_fng()
        if not self.inflight:
            self.refresh_markets()
        self.refresh_news()
        if self.tab == "chart":
            self.refresh_chart()

    # --- курсы (строки создаются один раз, потом только обновляются)
    def rows_signature(self):
        return (tuple(self.cfg["coins"]), self.cfg["strip"], self.cfg["theme"], self.cfg["bg_custom"], self.cfg["accent_custom"], self.disp_cur())

    def render_rates(self):
        sig = self.rows_signature()
        if sig != self.rows_sig:
            self.build_rows()
            self.rows_sig = sig
            if self.strip_on and self.strip_frame is not None and tuple(self.strip_rows) != tuple(self.cfg["coins"]):
                self.strip_frame.destroy()
                self._strip_req = None
                self.build_strip()
        self.update_rows()

    def build_rows(self):
        t = self.t
        sf = self.rates_sf
        sf.clear()
        self.rows = {}
        small = self.small
        for cid in self.cfg["coins"]:
            card = tk.Frame(sf.inner, bg=t["card"], cursor="hand2", highlightthickness=1, highlightbackground=t["line"])
            card.pack(fill="x", pady=self.px(2 if small else 3), padx=2)
            stripe = tk.Frame(card, bg=t["dim"], width=3)
            stripe.pack(side="left", fill="y")
            left = tk.Frame(card, bg=t["card"])
            left.pack(side="left", padx=self.px(10), pady=(2 if small else self.px(7)))
            sym = tk.Label(left, text=self.sym(cid), bg=t["card"], fg=t["fg"], font=self.Fm("Consolas", 14, 11, "bold"), anchor="w")
            sym.pack(anchor="w")
            name = None
            if not small:                                          # в маленьком окне оставляем только главное
                name = tk.Label(left, text=self.coin_name(cid), bg=t["card"], fg=t["dim"], font=self.F("Segoe UI", 8), anchor="w")
                name.pack(anchor="w")
            right = tk.Frame(card, bg=t["card"])
            right.pack(side="right", padx=self.px(10))
            price = tk.Label(right, text="…", bg=t["card"], fg=t["fg"], font=self.Fm("Consolas", 19, 14, "bold"), anchor="e")
            pct = tk.Label(right, text="", bg=t["card"], fg=t["dim"], font=self.Fm("Consolas", 10, 9, "bold"), anchor="e")
            if small:
                price.pack(side="left")
                pct.pack(side="left", padx=(4, 0))
            else:
                price.pack(anchor="e")
                pct.pack(anchor="e")
            spark = None
            if not small:
                spark = tk.Canvas(card, width=self.px(74), height=self.px(34), bg=t["card"], highlightthickness=0, bd=0)
                spark.pack(side="right", padx=4)
            bind_tree(card, "<Button-1>", lambda e, c=cid: self.open_chart(c))
            bind_tree(card, "<Button-3>", lambda e, c=cid: self._row_menu(e, c))
            card.bind("<Enter>", lambda e, w=card: w.configure(highlightbackground=t["accent"]))
            card.bind("<Leave>", lambda e, w=card: w.configure(highlightbackground=t["line"]))
            self.rows[cid] = {"card": card, "stripe": stripe, "sym": sym, "name": name, "price": price, "pct": pct, "spark": spark}
        self.rates_note = tk.Label(sf.inner, text="", bg=t["bg"], fg=t["down"], font=self.F("Segoe UI", 8), wraplength=self.px(300))
        self.rates_note.pack(pady=4)

    def update_rows(self):
        t = self.t
        self.update_strip()
        cur = self.disp_cur()
        live_source = self.cfg["source"] != "coingecko"
        for cid, row in self.rows.items():
            m = self.markets.get(cid)
            try:
                row["sym"].configure(text=self.sym(cid))
                if row["name"]:
                    row["name"].configure(text=self.coin_name(cid))
                if not m:
                    row["price"].configure(text="—", fg=t["dim"])
                    row["pct"].configure(text=(("нет пары" if self.small else f"нет пары на {self.src_name()}") if self.markets else ""), fg=t["dim"])
                    row["stripe"].configure(bg=t["dim"])
                    if row["spark"]:
                        self.draw_spark(row["spark"], [], t["dim"])
                    continue
                cur = self.cur_of(cid)
                price, pct = m.get("current_price"), m.get("price_change_percentage_24h")
                col = t["dim"] if pct is None else t["up"] if pct >= 0 else t["down"]
                txt = fmt_price(price, cur)
                size = 19 if len(txt) <= 8 else 16 if len(txt) <= 10 else 13
                floor = (14 if len(txt) <= 8 else 11 if len(txt) <= 10 else 9)    # цена не мельче этого даже в маленьком окне
                row["price"].configure(text=txt, font=self.Fm("Consolas", size, floor, "bold"))
                row["pct"].configure(text=("" if (self.small and len(txt) > 8) else fmt_pct(pct)), fg=col)
                row["stripe"].configure(bg=col)
                old = self.prev.get(cid)
                if old is not None and price is not None and price != old:
                    flash = t["up"] if price > old else t["down"]
                    row["price"].configure(fg=flash)
                    self.root.after(450, lambda w=row["price"]: self._unflash(w))
                else:
                    row["price"].configure(fg=t["fg"])
                self.prev[cid] = price
                if live_source:
                    series = list(self.hist.get(cid, ()))
                else:
                    series = (m.get("sparkline_in_7d") or {}).get("price") or []
                    series = series[::max(1, len(series) // 60)]
                if row["spark"]:
                    self.draw_spark(row["spark"], series, col)
            except tk.TclError:
                continue
        note = self.market_error and (self.market_error + (" — показаны последние данные" if self.markets else ""))
        try:
            self.rates_note.configure(text=("⚠ " + note) if note else "")
        except (tk.TclError, AttributeError):
            pass

    def _unflash(self, w):
        try:
            w.configure(fg=self.t["fg"])
        except tk.TclError:
            pass

    def draw_spark(self, c, values, col):
        t = self.t
        c.delete("all")
        W, H = self.px(74), self.px(34)
        if len(values) < 2:
            c.create_line(2, H / 2, W - 2, H / 2, fill=t["line"], dash=(2, 3))
            return
        pts, _, _ = scale_points(values, 3, 4, W - 4, H - 4)
        flat = [v for p in pts for v in p]
        c.create_line(flat, fill=mix(t["card"], col, 0.25), width=5, smooth=True)
        c.create_line(flat, fill=col, width=1.6, smooth=True)
        x, y = pts[-1]
        c.create_oval(x - 2, y - 2, x + 2, y + 2, fill=col, outline="")

    def open_chart(self, cid, tf=None):
        if tf:
            self.cfg["tf"] = tf
            self._mark_period()
        self.cfg["chart_coin"] = cid
        self.chart = None
        self.view = [0.0, 1.0]
        self.save()
        self.show_tab("chart")

    # --- график
    def update_chart_live(self):
        if self.chart and self.tab == "chart":
            self.draw_chart()

    def draw_chart(self):
        c = self.canvas
        t = self.t
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        cur, days = self.cur_of(self.cfg["chart_coin"]), self.cfg["tf"]
        self._hover_items = []
        if w < 60 or h < 50:
            return
        if not self.chart:
            c.create_text(w / 2, h / 2, text=self.chart_error or "Загрузка графика…",
                          fill=t["down"] if self.chart_error else t["dim"], font=self.F("Consolas", 10))
            self.chart_info.configure(text="")
            self.chart_sub.configure(text="")
            self.chart_sub2.configure(text="")
            return
        data = list(self.chart[1])
        m = self.markets.get(self.cfg["chart_coin"])
        if m and m.get("current_price") and self.cfg["source"] != "coingecko":
            tt, o, hi_, lo_, _ = data[-1]                     # последняя свеча живая
            p = m["current_price"]
            data[-1] = (tt, o, max(hi_, p), min(lo_, p), p)
        n_all = len(data)
        va, vb = self.view
        i0 = int(va * n_all)
        i1 = min(n_all, max(i0 + 2, math.ceil(vb * n_all)))
        data = data[max(0, min(i0, n_all - 2)):i1]
        left, right, top, bottom = self.px(8), self.px(74), self.px(12), self.px(22)
        x0, x1, y0, y1 = left, w - right, top, h - bottom
        self._plot = (x0, x1)
        candles = self.cfg["chart_type"] == "candles"
        if candles:
            data = merge_candles(data, max(5, int((x1 - x0) / 4)))
        lo = min(d[3] for d in data)
        hi = max(d[2] for d in data)
        span = (hi - lo) or (abs(hi) * 0.01 or 1.0)

        def Y(v):
            return y1 - (y1 - y0) * (v - lo) / span

        closes = [d[4] for d in data]
        col = t["up"] if closes[-1] >= data[0][1] else t["down"]
        for i in range(4):
            y = y0 + (y1 - y0) * i / 3
            c.create_line(x0, y, x1, y, fill=t["line"], dash=(1, 4))
            c.create_text(x1 + 6, y, text=fmt_price(hi - span * i / 3, cur).replace(" ₽", ""), anchor="w",
                          fill=t["dim"], font=self.F("Consolas", 8))
        n = len(data)
        if candles:
            slot = (x1 - x0) / n
            bw = max(1, slot * 0.68)
            for i, (tm, o, hh, ll, cl) in enumerate(data):
                x = x0 + slot * (i + 0.5)
                cc = t["up"] if cl >= o else t["down"]
                c.create_line(x, Y(hh), x, Y(ll), fill=cc, width=1)
                yt, yb = Y(max(o, cl)), Y(min(o, cl))
                c.create_rectangle(x - bw / 2, yt, x + bw / 2, max(yb, yt + 1), fill=cc, outline=cc)
                label = (f"{chart_date(tm, days)}\nO {fmt_price(o, cur)}\nH {fmt_price(hh, cur)}\n"
                         f"L {fmt_price(ll, cur)}\nC {fmt_price(cl, cur)}")
                self._hover_items.append((x, Y(cl), label))
        else:
            pts = [(x0 + (x1 - x0) * (i / (n - 1) if n > 1 else 0.5), Y(d[4])) for i, d in enumerate(data)]
            flat = [v for p in pts for v in p]
            c.create_polygon(flat + [pts[-1][0], y1, pts[0][0], y1], fill=mix(t["card"], col, 0.16), outline="")
            c.create_line(flat, fill=mix(t["card"], col, 0.15), width=9)      # неоновое свечение
            c.create_line(flat, fill=mix(t["card"], col, 0.4), width=5)
            c.create_line(flat, fill=col, width=2)
            lx, ly = pts[-1]
            c.create_oval(lx - 4, ly - 4, lx + 4, ly + 4, fill=col, outline=mix(t["card"], col, 0.4), width=3)
            for (x, y), d in zip(pts, data):
                self._hover_items.append((x, y, f"{fmt_price(d[4], cur)}\n{chart_date(d[0], days)}"))
        c.create_text(left, h - self.px(8), text=chart_date(data[0][0], days), anchor="w", fill=t["dim"], font=self.F("Consolas", 8))
        c.create_text(x1, h - self.px(8), text=chart_date(data[-1][0], days), anchor="e", fill=t["dim"], font=self.F("Consolas", 8))
        if vb - va < 0.999:
            c.create_text(x0 + 4, y0 + 2, text=f"×{1 / (vb - va):.1f} · двойной клик — сброс", anchor="nw",
                          fill=t["accent"], font=self.F("Consolas", 8))
        base = data[0][1]
        change = (closes[-1] / base - 1) * 100 if base else 0
        mk = self.markets.get(self.cfg["chart_coin"]) or {}
        p24 = mk.get("price_change_percentage_24h")
        col24 = t["dim"] if p24 is None else t["up"] if p24 >= 0 else t["down"]
        self.chart_info.configure(text=f"{self.sym(self.cfg['chart_coin'])}  {fmt_price(closes[-1], cur)}", fg=col)
        self.chart_sub.configure(text=f"24ч {fmt_pct(p24)}   ▲ {fmt_price(mk.get('high_24h'), cur)}   ▼ {fmt_price(mk.get('low_24h'), cur)}", fg=col24)
        self.chart_sub2.configure(text=f"На графике {fmt_pct(change)}   ▲ {fmt_price(hi, cur)}   ▼ {fmt_price(lo, cur)}", fg=t["dim"])

    def _styled_menu(self, parent=None):
        t = self.t
        return tk.Menu(parent or self.root, tearoff=0, bg=t["card"], fg=t["fg"], activebackground=t["accent"],
                       activeforeground=t["bg"], font=("Consolas", 10))

    def _add_tf_entries(self, menu, command, current=None):
        """Все таймфреймы двумя колонками."""
        half = (len(ALL_TIMEFRAMES) + 1) // 2
        for i, (text, tf) in enumerate(ALL_TIMEFRAMES):
            menu.add_command(label=("● " if tf == current else "   ") + text, command=lambda k=tf: command(k),
                             columnbreak=(1 if i == half else 0))

    def _chart_menu(self, e, at_widget=None):
        """Меню у курсора мыши: много таймфреймов, тип графика, сброс масштаба."""
        m = self._styled_menu()
        self._add_tf_entries(m, self.set_tf, self.cfg["tf"])
        m.add_separator()
        m.add_command(label=("● " if self.cfg["chart_type"] == "candles" else "   ") + "Свечи", command=lambda: self.set_chart_type("candles"))
        m.add_command(label=("● " if self.cfg["chart_type"] == "line" else "   ") + "Линия", command=lambda: self.set_chart_type("line"))
        m.add_command(label="   Сбросить масштаб", command=lambda: self._view_reset(None))
        m.tk_popup(e.x_root, e.y_root)

    def _row_menu(self, e, key):
        m = self._styled_menu()
        m.add_command(label=self.sym(key), state="disabled")
        sub = self._styled_menu(m)
        self._add_tf_entries(sub, lambda tf, k=key: self.open_chart(k, tf), self.cfg["tf"])
        m.add_cascade(label="График на таймфрейме ▸", menu=sub)
        m.add_command(label="Открыть график", command=lambda: self.open_chart(key))
        m.add_separator()
        m.add_command(label="Убрать из виджета", command=lambda: self.remove_coin(key))
        m.tk_popup(e.x_root, e.y_root)

    def remove_coin(self, key):
        coins = self.cfg["coins"]
        if key not in coins or len(coins) <= 1:
            return
        coins.remove(key)
        self.save()
        self.markets = {k: v for k, v in self.markets.items() if k in coins}
        self.rows_sig = None
        self.render_rates()
        if self.coins_win is not None:
            self.render_coin_list()

    def _chart_wheel(self, e):
        if not self.chart:
            return
        x0, x1 = self._plot
        frac = max(0.0, min(1.0, (e.x - x0) / max(1, x1 - x0)))
        a, b = zoom_view(self.view[0], self.view[1], frac, 0.8 if e.delta > 0 else 1.25, len(self.chart[1]))
        self.view = [a, b]
        self.canvas.delete("hover")
        self.draw_chart()

    def _pan_start(self, e):
        self._pan = (e.x, tuple(self.view))

    def _pan_move(self, e):
        if not self._pan or not self.chart:
            return
        x0, x1 = self._plot
        sx, (a, b) = self._pan
        shift = -(e.x - sx) / max(1, x1 - x0) * (b - a)
        self.view = list(pan_view(a, b, shift))
        self.canvas.delete("hover")
        self.draw_chart()

    def _view_reset(self, e):
        self.view = [0.0, 1.0]
        self.draw_chart()

    def _chart_hover(self, e):
        items = getattr(self, "_hover_items", None)
        if not self.chart or not items:
            return
        c, t = self.canvas, self.t
        x, y, label = min(items, key=lambda it: abs(it[0] - e.x))
        c.delete("hover")
        c.create_line(x, 4, x, c.winfo_height() - self.px(20), fill=t["accent"], dash=(2, 3), tags="hover")
        c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=t["fg"], outline=t["accent"], width=2, tags="hover")
        tx = x + 10 if x < c.winfo_width() * 0.6 else x - 10
        tid = c.create_text(tx, max(self.px(40), min(y, c.winfo_height() - self.px(50))), text=label,
                            anchor="w" if tx > x else "e", fill=t["fg"], font=self.F("Consolas", 9, "bold"), tags="hover")
        bx = c.bbox(tid)
        if bx:
            r = c.create_rectangle(bx[0] - 5, bx[1] - 3, bx[2] + 5, bx[3] + 3, fill=t["bg"], outline=t["accent"], tags="hover")
            c.tag_lower(r, tid)

    # --- новости
    def _news_width(self, w):
        for lbl in self.news_labels:
            try:
                lbl.configure(wraplength=max(120, w - 40))
            except tk.TclError:
                pass

    def render_news(self):
        t = self.t
        sf = self.news_sf
        sf.clear()
        self.news_labels = []
        if not self.news:
            tk.Label(sf.inner, text=self.news_error or "Загрузка новостей…", bg=t["bg"], fg=t["dim"],
                     font=self.F("Segoe UI", 10)).pack(pady=20)
            return
        wrap = max(120, (sf.canvas.winfo_width() or 320) - 40)
        for n in self.news:
            row = tk.Frame(sf.inner, bg=t["card"], cursor="hand2", highlightthickness=1, highlightbackground=t["line"])
            row.pack(fill="x", pady=3, padx=2)
            lbl = tk.Label(row, text=n["title"], bg=t["card"], fg=t["fg"], font=self.F("Segoe UI", 10), anchor="w",
                           justify="left", wraplength=wrap)
            lbl.pack(fill="x", padx=10, pady=(7, 0))
            self.news_labels.append(lbl)
            tk.Label(row, text=f"{n['source']} · {ago(n['ts'])}", bg=t["card"], fg=t["accent2"], font=self.F("Consolas", 8),
                     anchor="w").pack(fill="x", padx=10, pady=(0, 6))
            bind_tree(row, "<Button-1>", lambda e, u=n["link"]: webbrowser.open(u))
            row.bind("<Enter>", lambda e, w=row: w.configure(highlightbackground=t["accent"]))
            row.bind("<Leave>", lambda e, w=row: w.configure(highlightbackground=t["line"]))
        if self.news_error:
            tk.Label(sf.inner, text="⚠ " + self.news_error, bg=t["bg"], fg=t["down"], font=self.F("Segoe UI", 8)).pack(pady=4)

    # --- окно: перетаскивание, меню, размер
    def _drag_start(self, e):
        self._dx, self._dy = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        self.root.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    def _resize_drag(self, e):
        # уголок меняет масштаб всего окна, пропорции сохраняются
        self._resizing = True
        self._pending_scale = clamp_scale(max(e.x_root - self.root.winfo_x(),
                                              (e.y_root - self.root.winfo_y()) * BASE_W / BASE_H) / BASE_W)
        self.root.geometry(f"{round(BASE_W * self._pending_scale)}x{round(BASE_H * self._pending_scale)}")

    def _menu(self, e):
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label="Настройки…", command=self.open_settings)
        m.add_command(label="Монеты и пары…", command=self.open_coins)
        m.add_command(label="Оформление…", command=self.open_look)
        m.add_command(label="♥ Связь и поддержка…", command=self.open_about)
        if self.update_info:
            m.add_command(label=f"⬆ Обновить до {self.update_info['version']}", command=self.open_update)
        m.add_separator()
        m.add_command(label="Обновить", command=self.refresh_all)
        m.add_command(label=("✓ " if self.cfg["fng"] else "") + "Индекс страха и жадности", command=self.toggle_fng)
        if self.strip_on:
            m.add_command(label="⤢ Обычное окно", command=lambda: self.set_strip("off"))
            m.add_command(label="Прижать вверх" if self.cfg["strip"] == "bottom" else "Прижать вниз",
                          command=lambda: self.set_strip("top" if self.cfg["strip"] == "bottom" else "bottom"))
            m.add_command(label=("✓ " if self.cfg["strip_full"] else "") + "На всю ширину экрана", command=self.toggle_strip_full)
            m.add_command(label="Показать все монеты (авто-ширина)", command=lambda: self.set_strip_width(None))
            m.add_command(label=("✓ " if self.cfg["strip_snap"] else "") + "Прилипать к краю экрана", command=self.toggle_strip_snap)
            m.add_command(label=("✓ " if self.cfg["strip_over"] else "") + "Поверх панели задач (у края экрана)", command=self.toggle_strip_over)
            m.add_command(label="Крупнее  (колесо вверх)", command=lambda: self.set_strip_fs(self.cfg["strip_fs"] + 2))
            m.add_command(label="Мельче  (колесо вниз)", command=lambda: self.set_strip_fs(self.cfg["strip_fs"] - 2))
        else:
            m.add_command(label="Свернуть/развернуть", command=self.toggle_compact)
            m.add_command(label="━ Полоса сверху", command=lambda: self.set_strip("top"))
            m.add_command(label="━ Полоса снизу", command=lambda: self.set_strip("bottom"))
        m.add_separator()
        m.add_command(label="Закрыть", command=self.close)
        m.tk_popup(e.x_root, e.y_root)

    # --- плоская полоса у края экрана
    def set_strip(self, mode):
        if mode not in STRIP_MODES:
            mode = "off"
        if not self.strip_on:
            self.cfg["x"], self.cfg["y"] = self.root.winfo_x(), self.root.winfo_y()
        self.cfg["strip"] = mode
        self.cfg["strip_y"] = None
        self.win_pos = {}
        if mode == "off":
            sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            x = self.cfg["x"] if self.cfg["x"] is not None else max(0, sw - self.win_w() - 20)
            x, y = clamp_window(int(x), int(self.cfg["y"]), self.win_w(), self.win_h(), sw, sh)
            self.root.geometry(f"{self.win_w()}x{self.win_h()}+{x}+{y}")
        self.save()
        self.build_ui()
        if getattr(self, "strip_var", None) is not None:
            self.strip_var.set(STRIP_MODES[mode])
        if mode != "off":
            self.refresh_markets_now()

    def refresh_markets_now(self):
        if not self.inflight:
            self.refresh_markets()

    def toggle_strip_full(self):
        self.cfg["strip_full"] = not self.cfg["strip_full"]
        self.save()
        if getattr(self, "strip_full_var", None) is not None:
            self.strip_full_var.set(self.cfg["strip_full"])
        if self.strip_on:
            self.place_strip()

    def _set_strip_option(self, label):
        self.set_strip(next((k for k, v in STRIP_MODES.items() if v == label), "off"))

    def strip_fs(self):
        return max(STRIP_FS_MIN, min(STRIP_FS_MAX, int(self.cfg["strip_fs"])))

    def strip_area(self):
        if self.cfg["strip_over"]:
            return (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        return work_area(self.root)

    def set_strip_fs(self, v):
        v = max(STRIP_FS_MIN, min(STRIP_FS_MAX, int(float(v))))
        if v == self.cfg["strip_fs"]:
            return
        self.cfg["strip_fs"] = v
        self.save()
        if getattr(self, "strip_fs_var", None) is not None:
            self.strip_fs_var.set(v)
        if self.strip_on:
            self.build_ui()

    def _strip_fs_slider(self, v):
        if self._scale_job:
            self.root.after_cancel(self._scale_job)
        self._scale_job = self.root.after(250, lambda: self.set_strip_fs(v))

    def _strip_wheel(self, e):
        self.set_strip_fs(self.cfg["strip_fs"] + (2 if e.delta > 0 else -2))

    # --- обновления, связь, поддержка
    def has_links(self):
        return bool(self.links.get("contact") or self.links.get("donate") or self.links.get("donate_url"))

    def update_tick(self):
        self.check_updates()
        self.root.after(UPDATE_EVERY * 1000, self.update_tick)

    def check_updates(self, manual=False):
        if not UPDATE_URL:
            if manual and self.about_status is not None:
                self._about_msg("Автор ещё не указал адрес обновлений (UPDATE_URL).")
            return
        if manual or self.cfg["update_check"]:
            self._about_msg("Проверяю…") if manual else None
            self.bg("update", fetch_update, UPDATE_URL, key="manual" if manual else "auto")

    def _about_msg(self, text):
        try:
            if self.about_status is not None:
                self.about_status.configure(text=text)
        except tk.TclError:
            pass

    def on_update(self, key, data, err, took):
        manual = key == "manual"
        if err:
            if manual:
                self._about_msg("Не удалось проверить: " + self.err_text(err))
            return
        had = self.has_links()
        self.links.update(clean_links(data))
        newer = is_newer(data["version"], VERSION)
        if newer:
            fresh = self.update_info is None or self.update_info.get("version") != data["version"]
            self.update_info = data
            if fresh or had != self.has_links():
                self.build_ui()
            if self.cfg["update_seen"] != data["version"] or manual:
                self.cfg["update_seen"] = data["version"]
                self.save()
                self.open_update()
            self._about_msg(f"Доступна версия {data['version']}")
        else:
            gone = self.update_info is not None
            self.update_info = None
            if gone or had != self.has_links():
                self.build_ui()
            self._about_msg(f"У вас последняя версия ({VERSION})")

    def open_update(self):
        info = self.update_info
        if not info:
            return
        win = self._new_win("update_win", "Доступно обновление")
        if win is None:
            return
        t = self.t
        bg, fg, dim, card = t["bg"], t["fg"], t["dim"], t["card"]
        tk.Label(win, text=f"Вышла новая версия {info['version']}", bg=bg, fg=t["accent"], font=("Segoe UI", 13, "bold")).pack(padx=16, pady=(14, 2), anchor="w")
        tk.Label(win, text=f"Сейчас у вас {VERSION}", bg=bg, fg=dim, font=("Segoe UI", 9)).pack(padx=16, anchor="w")
        notes = str(info.get("notes", ""))[:600]
        if notes:
            tk.Label(win, text="Что нового:\n" + notes, bg=bg, fg=fg, font=("Segoe UI", 9), justify="left", anchor="w",
                     wraplength=360).pack(fill="x", padx=16, pady=(10, 0))
        self.update_msg = tk.Label(win, text="", bg=bg, fg=dim, font=("Segoe UI", 9), wraplength=360, justify="left", anchor="w")
        self.update_msg.pack(fill="x", padx=16, pady=(8, 0))
        frozen = bool(getattr(sys, "frozen", False))
        label = "Открыть страницу загрузки" if frozen else "Обновить сейчас"
        tk.Button(win, text=label, command=self.do_update, bg=t["accent"], fg=t["bg"], bd=0, pady=7, cursor="hand2",
                  font=("Segoe UI", 10, "bold")).pack(fill="x", padx=16, pady=(12, 4))
        tk.Button(win, text="Позже", command=lambda: self._close_win("update_win"), bg=card, fg=fg, bd=0, pady=5,
                  cursor="hand2").pack(fill="x", padx=16, pady=(0, 14))
        self._show_win("update_win", 400)

    def _update_msg(self, text, error=False):
        try:
            self.update_msg.configure(text=text, fg=self.t["down"] if error else self.t["dim"])
        except (tk.TclError, AttributeError):
            pass

    def do_update(self):
        info = self.update_info
        if not info or self._updating:
            return
        if getattr(sys, "frozen", False):
            webbrowser.open(str(info.get("site") or info.get("url") or ""))
            return
        self._updating = True
        self._update_msg("Скачиваю и проверяю файл…")
        self.bg("download", download_update, info)

    def on_download(self, key, data, err, took):
        self._updating = False
        if err:
            self._update_msg("Не удалось обновить: " + (str(err) if isinstance(err, ValueError) else self.err_text(err)), True)
            return
        try:
            install_update(data, os.path.abspath(__file__))
        except OSError as e:
            self._update_msg(f"Не удалось записать файл: {e}", True)
            return
        self._update_msg("Готово, перезапускаю…")
        try:
            restart_self()
        except OSError as e:
            self._update_msg(f"Файл обновлён, запустите виджет заново ({e})", True)
            return
        self.root.after(300, self.close)

    def open_about(self):
        win = self._new_win("about_win", "Связь и поддержка")
        if win is None:
            return
        t = self.t
        bg, fg, dim, card, acc = t["bg"], t["fg"], t["dim"], t["card"], t["accent"]
        tk.Label(win, text="₿ Crypto Widget", bg=bg, fg=acc, font=("Consolas", 14, "bold")).pack(padx=16, pady=(14, 0), anchor="w")
        tk.Label(win, text=f"Версия {VERSION}", bg=bg, fg=dim, font=("Segoe UI", 9)).pack(padx=16, anchor="w")
        row = tk.Frame(win, bg=bg)
        row.pack(fill="x", padx=16, pady=(8, 0))
        tk.Button(row, text="Проверить обновления", command=lambda: self.check_updates(manual=True), bg=card, fg=fg, bd=0,
                  padx=10, pady=4, cursor="hand2").pack(side="left")
        self.about_status = tk.Label(row, text="", bg=bg, fg=dim, font=("Segoe UI", 9), wraplength=220, justify="left")
        self.about_status.pack(side="left", padx=8)
        if self.update_info:
            self.about_status.configure(text=f"Доступна версия {self.update_info['version']}")
        lk = self.links
        if lk.get("contact"):
            tk.Button(win, text="💬  Написать автору", command=lambda: webbrowser.open(lk["contact"]), bg=card, fg=fg, bd=0, pady=7,
                      cursor="hand2").pack(fill="x", padx=16, pady=(12, 0))
        if lk.get("donate_url") or lk.get("donate"):
            tk.Label(win, text="♥  ПОДДЕРЖАТЬ АВТОРА", bg=bg, fg=acc, font=("Consolas", 9, "bold"), anchor="w").pack(fill="x", padx=16, pady=(14, 2))
            if lk.get("donate_url"):
                tk.Button(win, text="Открыть страницу пожертвований", command=lambda: webbrowser.open(lk["donate_url"]), bg=acc, fg=bg,
                          bd=0, pady=6, cursor="hand2", font=("Segoe UI", 9, "bold")).pack(fill="x", padx=16, pady=(0, 4))
            for name, addr in lk.get("donate", []):
                fr = tk.Frame(win, bg=bg)
                fr.pack(fill="x", padx=16, pady=2)
                tk.Label(fr, text=name, bg=bg, fg=fg, font=("Segoe UI", 9, "bold"), anchor="w").pack(anchor="w")
                line = tk.Frame(fr, bg=bg)
                line.pack(fill="x")
                e = tk.Entry(line, bg=card, fg=fg, bd=0, font=("Consolas", 9), readonlybackground=card)
                e.insert(0, addr)
                e.configure(state="readonly")
                e.pack(side="left", fill="x", expand=True, ipady=3)
                tk.Button(line, text="Копировать", command=lambda a=addr: self._copy(a), bg=card, fg=fg, bd=0, padx=8,
                          cursor="hand2").pack(side="left", padx=(4, 0))
        if not (lk.get("contact") or lk.get("donate") or lk.get("donate_url")):
            tk.Label(win, text="Контакты автора пока не указаны.", bg=bg, fg=dim, font=("Segoe UI", 9)).pack(padx=16, pady=(12, 0), anchor="w")
        tk.Button(win, text="Закрыть", command=lambda: self._close_win("about_win"), bg=card, fg=fg, bd=0, pady=5,
                  cursor="hand2").pack(fill="x", padx=16, pady=(14, 14))
        self._show_win("about_win", 420)

    def _copy(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self._about_msg("Скопировано")

    def toggle_fng(self):
        self.cfg["fng"] = not self.cfg["fng"]
        self.save()
        if getattr(self, "fng_var", None) is not None:
            self.fng_var.set(self.cfg["fng"])
        self.build_ui()
        self.refresh_fng()

    def toggle_strip_snap(self):
        self.cfg["strip_snap"] = not self.cfg["strip_snap"]
        self.save()
        if self.strip_on:
            self.place_strip()

    def toggle_strip_over(self):
        self.cfg["strip_over"] = not self.cfg["strip_over"]
        self.save()
        if self.strip_on:
            self.place_strip()

    def build_strip(self):
        t, fs = self.t, self.strip_fs()
        self.strip_rows, self.strip_cells, self._strip_shown = {}, [], -1
        for w in (self.header, self.statusbar, self.tabbar, self.body, self.glow):
            w.pack_forget()
        self.grip.place_forget()
        self.glow.pack(fill="x", side="bottom" if self.cfg["strip"] == "top" else "top")
        sf = self.strip_frame = tk.Frame(self.shell, bg=t["bg"])
        sf.pack(fill="both", expand=True)

        # правый край: ручка «потянуть и укоротить» и кнопки
        edge = tk.Label(sf, text="┃", bg=t["bg"], fg=t["accent"], font=("Consolas", fs, "bold"), cursor="sb_h_double_arrow", padx=2)
        edge.pack(side="right")
        edge.bind("<B1-Motion>", self._strip_resize_move)
        edge.bind("<ButtonRelease-1>", lambda e: self.save())
        edge.bind("<Double-Button-1>", lambda e: self.set_strip_width(None))
        btns = tk.Frame(sf, bg=t["bg"])
        btns.pack(side="right", padx=(2, 2))
        items = [("✕", self.close), ("⚙", self.open_settings), ("⤢", lambda: self.set_strip("off"))]
        if self.has_links():
            items.append(("♥", self.open_about))
        if self.update_info:
            items.append(("⬆", self.open_update))
        for text, cmd in items:
            rest = t["accent"] if text == "⬆" else t["dim"]
            b = tk.Label(btns, text=text, bg=t["bg"], fg=rest, font=("Segoe UI", max(9, fs - 2)), cursor="hand2", padx=4)
            b.pack(side="right")
            b.bind("<Button-1>", lambda e, c=cmd: c())
            b.bind("<Enter>", lambda e, w=b: w.configure(fg=t["accent"]))
            b.bind("<Leave>", lambda e, w=b, r=rest: w.configure(fg=r))
        self.strip_warn = tk.Label(btns, text="", bg=t["bg"], fg=t["down"], font=("Segoe UI", max(9, fs - 2)))
        self.strip_warn.pack(side="right")

        body = tk.Frame(sf, bg=t["bg"])
        body.pack(side="left", fill="both", expand=True)
        handle = tk.Label(body, text="₿", bg=t["bg"], fg=t["accent"], font=("Consolas", fs, "bold"), padx=6)
        handle.pack(side="left", pady=2)
        self._strip_fixed = (handle, btns, edge)
        self.fng_row = None
        if self.cfg["fng"]:                                     # индекс страха и жадности — первым, перед биткоином
            cell = tk.Frame(body, bg=t["bg"])
            # только крупная цифра, примерно 1 см × 0,5 см: красная — страх, зелёная — эйфория
            price = tk.Label(cell, text="—", bg=t["bg"], fg=t["dim"], font=("Consolas", fs + 2, "bold"), anchor="center", width=3, padx=0)
            price.pack(side="left")
            self.fng_row = {"sym": None, "price": price, "pct": None, "w": 3, "solo": True}
            self.strip_cells.append((None, cell, self.fng_row))
        for n, cid in enumerate(self.cfg["coins"]):
            sep = tk.Frame(body, bg=t["line"], width=1) if (n or self.fng_row) else None
            cell = tk.Frame(body, bg=t["bg"])
            sym = tk.Label(cell, text=self.sym(cid), bg=t["bg"], fg=t["accent"], font=("Consolas", max(9, fs - 1), "bold"))
            price = tk.Label(cell, text="…", bg=t["bg"], fg=t["fg"], font=("Consolas", fs, "bold"), anchor="e")
            pct = tk.Label(cell, text="", bg=t["bg"], fg=t["dim"], font=("Consolas", max(8, fs - 3), "bold"))
            sym.pack(side="left")
            price.pack(side="left", padx=(5, 3))
            pct.pack(side="left")
            self.strip_rows[cid] = {"sym": sym, "price": price, "pct": pct, "w": 1}
            self.strip_cells.append((sep, cell, self.strip_rows[cid]))
        self.layout_strip()
        bind_tree(body, "<ButtonPress-1>", self._strip_drag_start)
        bind_tree(body, "<B1-Motion>", self._strip_drag_move)
        bind_tree(body, "<ButtonRelease-1>", self._strip_drag_end)
        bind_tree(sf, "<Button-3>", self._menu)
        bind_tree(sf, "<MouseWheel>", self._strip_wheel)
        bind_tree(body, "<Double-Button-1>", lambda e: self.set_strip("off"))
        self.update_fng()
        self.update_strip()
        self.place_strip()

    def _strip_target(self):
        """Заданная ширина полосы или None (тогда по содержимому)."""
        area = self.strip_area()
        aw = area[2] - area[0]
        if self.cfg["strip_full"]:
            return aw
        return min(self.cfg["strip_w"], aw) if self.cfg["strip_w"] else None

    def _strip_fixed_w(self):
        return sum(w.winfo_reqwidth() for w in self._strip_fixed) + 2

    def layout_strip(self):
        """Показывает столько монет, сколько влезает в ширину; остальные по очереди скрываются."""
        if not self.strip_cells:
            return
        try:
            self.root.update_idletasks()
            target = self._strip_target()
            fs = self.strip_fs()
            shown = len(self.strip_cells)
            if target is not None:
                avail = target - 2 - self._strip_fixed_w()
                used, shown = 0, 0
                for n, (sep, cell, row) in enumerate(self.strip_cells):
                    if row.get("solo"):
                        wc = row["price"].winfo_reqwidth() + 8 + (1 if n else 0)
                    else:
                        wc = (row["sym"].winfo_reqwidth() + row["price"].winfo_reqwidth() + row["pct"].winfo_reqwidth()
                              + 8 + fs + (1 if n else 0))
                    if used + wc > avail:
                        break
                    used += wc
                    shown += 1
            if shown == self._strip_shown:
                return
            self._strip_shown = shown
            full = self.cfg["strip_full"]
            for sep, cell, _ in self.strip_cells:
                if sep is not None:
                    sep.pack_forget()
                cell.pack_forget()
            for n, (sep, cell, _) in enumerate(self.strip_cells[:shown]):
                if sep is not None:
                    sep.pack(side="left", fill="y", pady=4)
                solo = self.strip_cells[n][2].get("solo")
                cell.pack(side="left", padx=(4, 4) if solo else (fs // 2, fs // 2), pady=2, expand=full)
        except tk.TclError:
            pass

    def set_strip_width(self, w):
        self.cfg["strip_w"] = None if w is None else int(w)
        if w is None:
            self.cfg["strip_full"] = False
            if getattr(self, "strip_full_var", None) is not None:
                self.strip_full_var.set(False)
        self.save()
        if self.strip_on:
            self.place_strip()

    def _strip_resize_move(self, e):
        """Тянем правый край полосы: чем короче, тем меньше монет остаётся."""
        area = self.strip_area()
        w = max(self._strip_fixed_w() + 2, min(e.x_root - self.root.winfo_x() + 3, area[2] - area[0]))
        self.cfg["strip_full"] = False
        if getattr(self, "strip_full_var", None) is not None:
            self.strip_full_var.set(False)
        self.cfg["strip_w"] = int(w)
        self.place_strip()

    def update_strip(self):
        if not self.strip_on or not self.strip_rows:
            return
        t = self.t
        for cid, row in self.strip_rows.items():
            m = self.markets.get(cid)
            try:
                row["sym"].configure(text=self.sym(cid))
                if not m:
                    row["price"].configure(text="—", fg=t["dim"])
                    row["pct"].configure(text=("нет пары" if self.markets else ""), fg=t["dim"])
                    continue
                price, pct = m.get("current_price"), m.get("price_change_percentage_24h")
                txt = fmt_price(price, self.cur_of(cid))
                row["w"] = max(row["w"], len(txt))          # ширина только растёт: полоса не «дёргается»
                fg = t["fg"]
                old = self.prev.get(cid)
                if old is not None and price is not None and price != old:
                    fg = t["up"] if price > old else t["down"]
                    self.root.after(450, lambda w=row["price"]: self._unflash(w))
                row["price"].configure(text=txt, width=row["w"], fg=fg)
                row["pct"].configure(text=fmt_pct(pct), fg=t["dim"] if pct is None else t["up"] if pct >= 0 else t["down"])
            except tk.TclError:
                continue
        try:
            self.strip_warn.configure(text="⚠" if self.market_error else "")
        except (tk.TclError, AttributeError):
            pass
        self.fit_strip()

    def _strip_req_size(self):
        self.root.update_idletasks()
        return self.shell.winfo_reqwidth() + 2, self.shell.winfo_reqheight() + 2

    def fit_strip(self):
        try:
            req = self._strip_req_size()
        except tk.TclError:
            return
        if req != self._strip_req:
            self.place_strip()

    def place_strip(self):
        try:
            self.layout_strip()
            w, h = self._strip_req = self._strip_req_size()
            target = self._strip_target()
            if target is not None:
                w = max(target, self._strip_fixed_w() + 2)
        except tk.TclError:
            return
        x, y, w, h = strip_geometry(self.strip_area(), w, h, self.cfg["strip"], self.cfg["strip_x"], self.cfg["strip_full"],
                                     None if self.cfg["strip_snap"] else self.cfg["strip_y"])
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _strip_drag_start(self, e):
        self._dx, self._dy = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()
        self._strip_moved = False

    def _strip_drag_move(self, e):
        self._strip_moved = True
        self.root.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    def _strip_drag_end(self, e):
        """Отпустили: полоса остаётся где оставили (или прилипает к краю, если включено «прилипать»)."""
        if not getattr(self, "_strip_moved", False):
            return
        self._strip_moved = False
        area = self.strip_area()
        pos = strip_pos_for(self.root.winfo_y(), self.root.winfo_height(), area)
        self.cfg["strip_x"] = self.root.winfo_x()
        self.cfg["strip_y"] = None if self.cfg["strip_snap"] else self.root.winfo_y()
        if pos != self.cfg["strip"]:
            self.cfg["strip"] = pos
            self.win_pos = {}
            self.save()
            self.build_ui()
        else:
            self.save()
            self.place_strip()

    def toggle_compact(self):
        if self.cfg["compact"]:
            self.cfg["compact"] = False
            self.root.geometry(f"{self.win_w()}x{self.win_h()}")
            self.statusbar.pack(fill="x", padx=10, pady=(6, 0), after=self.glow)
            self.tabbar.pack(fill="x", padx=10, pady=(6, 0), after=self.statusbar)
            self.body.pack(fill="both", expand=True, padx=8, pady=(4, 8))
            self.grip.place(relx=1.0, rely=1.0, anchor="se")
        else:
            self.cfg["compact"] = True
            for w in (self.statusbar, self.tabbar, self.body):
                w.pack_forget()
            self.grip.place_forget()
            self.root.geometry(f"{self.win_w()}x{self.win_h()}")
        self.save()

    # --- окна настроек (каждое отдельное и по размеру содержимого, влезает в экран)
    def tool_wins(self):
        return [w for w in (self.settings_win, self.look_win, self.coins_win, self.update_win, self.about_win) if w is not None]

    def _win_open(self, attr):
        w = getattr(self, attr)
        try:
            return w is not None and bool(w.winfo_exists())
        except tk.TclError:
            return False

    def _new_win(self, attr, title):
        """Создаёт пустое окно или поднимает уже открытое (тогда возвращает None)."""
        if self._win_open(attr):
            getattr(self, attr).lift()
            return None
        win = tk.Toplevel(self.root)
        setattr(self, attr, win)
        win.withdraw()
        win.title(title)
        win.configure(bg=self.t["bg"])
        win.attributes("-topmost", True)
        win.protocol("WM_DELETE_WINDOW", lambda a=attr: self._close_win(a))
        return win

    def _show_win(self, attr, width, height=None):
        """Подгоняет окно под содержимое, ставит рядом с виджетом и целиком на экран."""
        win = getattr(self, attr)
        win.update_idletasks()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        h = min(height or win.winfo_reqheight() + 8, sh - 110)
        if attr in self.win_pos:
            x, y = clamp_window(*self.win_pos[attr], width, h, sw, sh)
        else:
            others = sum(1 for a in ("settings_win", "look_win", "coins_win", "update_win", "about_win") if a != attr and self._win_open(a))
            rect = (self.root.winfo_x(), self.root.winfo_y(), self.root.winfo_width(), self.root.winfo_height())
            x, y = window_pos(rect, (width, h), (sw, sh), self.cfg["strip"], shift=30 * others)
        win.geometry(f"{width}x{h}+{x}+{y}")
        win.deiconify()
        win.lift()

    def _close_win(self, attr):
        win = getattr(self, attr)
        if win is None:
            return
        try:
            self.win_pos[attr] = (win.winfo_x(), win.winfo_y())
            if attr == "coins_win":
                self._last_search = self.search_var.get()
            elif attr == "about_win":
                self.about_status = None
            win.destroy()
        except tk.TclError:
            pass
        setattr(self, attr, None)

    def _close_settings(self):
        self._close_win("settings_win")

    def _widgets_for(self, win):
        t = self.t
        bg, fg, dim, card, acc = t["bg"], t["fg"], t["dim"], t["card"], t["accent"]

        def section(text):
            tk.Label(win, text=text, bg=bg, fg=acc, font=("Consolas", 9, "bold"), anchor="w").pack(fill="x", padx=14, pady=(10, 2))

        def option(parent, var, choices, command):
            om = tk.OptionMenu(parent, var, *choices, command=command)
            om.configure(bg=card, fg=fg, activebackground=t["hover"], activeforeground=fg, highlightthickness=1,
                         highlightbackground=t["line"], bd=0)
            om["menu"].configure(bg=card, fg=fg, activebackground=acc, activeforeground=bg)
            if LANG == "en":       # в кнопке показываем перевод выбранного значения, сама переменная остаётся прежней
                mirror = tk.StringVar(value=T(var.get()))
                var.trace_add("write", lambda *a: mirror.set(T(var.get())))
                om.configure(textvariable=mirror)
                om._mirror = mirror
            return om

        def line(label):
            fr = tk.Frame(win, bg=bg)
            fr.pack(fill="x", padx=14, pady=1)
            tk.Label(fr, text=label, bg=bg, fg=fg, font=("Segoe UI", 9), anchor="w").pack(side="left")
            return fr

        def check(text, var, cmd):
            tk.Checkbutton(win, text=text, variable=var, command=cmd, bg=bg, fg=fg, selectcolor=card,
                           activebackground=bg, activeforeground=fg, anchor="w").pack(fill="x", padx=12)

        def button(text, cmd):
            return tk.Button(win, text=text, command=cmd, bg=card, fg=fg, bd=0, pady=6, activebackground=t["hover"],
                             activeforeground=fg, cursor="hand2")

        return section, option, line, check, button

    def open_settings(self):
        win = self._new_win("settings_win", "Настройки Crypto Widget")
        if win is None:
            return
        t = self.t
        bg, fg, dim, card = t["bg"], t["fg"], t["dim"], t["card"]
        section, option, line, check, button = self._widgets_for(win)

        section("ИСТОЧНИК ДАННЫХ")
        self.source_var = tk.StringVar(value=SOURCES[self.cfg["source"]])
        fr = line("Откуда брать курсы")
        option(fr, self.source_var, list(SOURCES.values()), self._pick_source).pack(side="right")
        self.source_hint = tk.Label(win, text=SOURCE_INFO[self.cfg["source"]], bg=bg, fg=dim, font=("Segoe UI", 8),
                                    anchor="w", wraplength=340, justify="left")
        self.source_hint.pack(fill="x", padx=14)
        self.ref_var = tk.StringVar(value=str(self.cfg["interval"]))
        fr = line("Обновлять каждые (сек)")
        option(fr, self.ref_var, [str(x) for x in INTERVAL_CHOICES], self._set_interval).pack(side="right")
        self.cur_var = tk.StringVar(value=self.cfg["currency"].upper())
        fr = line("Валюта")
        option(fr, self.cur_var, [c.upper() for c in CURRENCIES], self._set_currency).pack(side="right")

        section("ОКНО")
        self.strip_var = tk.StringVar(value=STRIP_MODES[self.cfg["strip"]])
        fr = line("Вид окна")
        option(fr, self.strip_var, list(STRIP_MODES.values()), self._set_strip_option).pack(side="right")
        tk.Label(win, text="Полоса — плоская строка с курсами. Перетащите её мышью куда угодно: останется там, где отпустите.",
                 bg=bg, fg=dim, font=("Segoe UI", 8), anchor="w", wraplength=340, justify="left").pack(fill="x", padx=14)
        self.strip_full_var = tk.BooleanVar(value=bool(self.cfg["strip_full"]))
        check("Полоса на всю ширину экрана", self.strip_full_var, self.toggle_strip_full_from_var)
        self.news_var = tk.StringVar(value=NEWS_LANGS.get(self.cfg["news_lang"], "Все"))
        fr = line("Язык новостей")
        option(fr, self.news_var, list(NEWS_LANGS.values()), self._set_news_lang).pack(side="right")
        self.lang_var = tk.StringVar(value=LANG_CHOICES[self.cfg["lang"]])
        fr = line("Язык / Language")
        option(fr, self.lang_var, list(LANG_CHOICES.values()), self._set_lang_option).pack(side="right")
        self.top_var = tk.BooleanVar(value=bool(self.cfg["topmost"]))
        self.auto_var = tk.BooleanVar(value=autostart_enabled())
        self.fng_var = tk.BooleanVar(value=bool(self.cfg["fng"]))
        check("Индекс страха и жадности (F&G)", self.fng_var, lambda: self.toggle_fng() if bool(self.fng_var.get()) != bool(self.cfg["fng"]) else None)
        self.upd_var = tk.BooleanVar(value=bool(self.cfg["update_check"]))
        check("Проверять обновления", self.upd_var, lambda: self.cfg.update(update_check=bool(self.upd_var.get())) or self.save())
        check("Поверх всех окон", self.top_var, self._set_topmost)
        check("Запускать вместе с Windows", self.auto_var, self._set_autostart)

        section("ЕЩЁ")
        button("🎨  Оформление: цвета, размер, прозрачность…", self.open_look).pack(fill="x", padx=14, pady=2)
        button(f"🪙  Монеты и пары ({len(self.cfg['coins'])} из {MAX_COINS})…", self.open_coins).pack(fill="x", padx=14, pady=2)
        button("♥  Связь и поддержка…", self.open_about).pack(fill="x", padx=14, pady=2)
        button("Готово", lambda: self._close_win("settings_win")).pack(fill="x", padx=14, pady=(8, 10))
        self._show_win("settings_win", 390)

    def toggle_strip_full_from_var(self):
        if bool(self.strip_full_var.get()) != bool(self.cfg["strip_full"]):
            self.toggle_strip_full()

    def open_look(self):
        win = self._new_win("look_win", "Оформление")
        if win is None:
            return
        t = self.t
        bg, fg, card = t["bg"], t["fg"], t["card"]
        section, option, line, check, button = self._widgets_for(win)
        section("ТЕМА")
        sw = tk.Frame(win, bg=bg)
        sw.pack(fill="x", padx=14)
        for key, p in PRESETS.items():
            b = tk.Label(sw, text=p["title"], bg=p["bg"], fg=p["accent"], font=("Consolas", 9, "bold"), cursor="hand2",
                         padx=6, pady=3, highlightthickness=1, highlightbackground=p["accent"])
            b.pack(side="left", padx=2)
            b.bind("<Button-1>", lambda e, k=key: self._set_theme(k))
        fr = tk.Frame(win, bg=bg)
        fr.pack(fill="x", padx=14, pady=(6, 0))
        for text, cmd in (("Свой фон…", self._pick_bg), ("Свой неон…", self._pick_accent), ("Сброс", self._reset_colors)):
            tk.Button(fr, text=text, command=cmd, bg=card, fg=fg, bd=0, padx=8, activebackground=t["hover"],
                      activeforeground=fg).pack(side="left", padx=(0, 6))
        section("РАЗМЕР И ПРОЗРАЧНОСТЬ")
        self.scale_var = tk.DoubleVar(value=round(self.scale * 100))
        fr = line("Размер (%)")
        tk.Scale(fr, from_=round(SCALE_MIN * 100), to=round(SCALE_MAX * 100), resolution=5, orient="horizontal",
                 variable=self.scale_var, bg=bg, fg=fg, troughcolor=card, highlightthickness=0,
                 command=self._scale_slider, length=200).pack(side="right")
        self.alpha_var = tk.DoubleVar(value=float(self.cfg["alpha"]) * 100)
        fr = line("Прозрачность (цифры тоже)")
        tk.Scale(fr, from_=50, to=100, orient="horizontal", variable=self.alpha_var, bg=bg, fg=fg, troughcolor=card,
                 highlightthickness=0, command=self._set_alpha, length=200).pack(side="right")
        self.strip_fs_var = tk.DoubleVar(value=self.cfg["strip_fs"])
        fr = line("Размер полосы")
        tk.Scale(fr, from_=STRIP_FS_MIN, to=STRIP_FS_MAX, orient="horizontal", variable=self.strip_fs_var, bg=bg, fg=fg,
                 troughcolor=card, highlightthickness=0, command=self._strip_fs_slider, length=200).pack(side="right")
        self.strip_over_var = tk.BooleanVar(value=bool(self.cfg["strip_over"]))
        check("Полоса поверх панели задач (на самом краю экрана)", self.strip_over_var,
              lambda: self.toggle_strip_over() if bool(self.strip_over_var.get()) != bool(self.cfg["strip_over"]) else None)
        button("Готово", lambda: self._close_win("look_win")).pack(fill="x", padx=14, pady=(10, 10))
        self._show_win("look_win", 380)

    def open_coins(self):
        win = self._new_win("coins_win", "Монеты и пары")
        if win is None:
            return
        t = self.t
        bg, fg, dim, card = t["bg"], t["fg"], t["dim"], t["card"]
        tk.Label(win, text="Введите тикер (xrp, sol…) или пару (xrp/btc). У каждой монеты есть пары USDT, BTC и ETH; любые монеты ищутся на CoinGecko.",
                 bg=bg, fg=dim, font=("Segoe UI", 8), anchor="w", wraplength=360, justify="left").pack(fill="x", padx=14, pady=(10, 4))
        self.search_var = tk.StringVar(value=self._last_search)
        self.search_var.trace_add("write", lambda *a: self._on_search_text())
        tk.Entry(win, textvariable=self.search_var, bg=card, fg=fg, insertbackground=fg, bd=0,
                 font=("Segoe UI", 11)).pack(fill="x", padx=14, ipady=5)
        tk.Button(win, text="Готово", command=lambda: self._close_win("coins_win"), bg=card, fg=fg, bd=0, pady=6,
                  activebackground=t["hover"], activeforeground=fg, cursor="hand2").pack(side="bottom", fill="x", padx=14, pady=(4, 10))
        self.coin_sf = ScrollFrame(win, bg, scrollbar=True)
        self.coin_sf.pack(fill="both", expand=True, padx=10, pady=(8, 4))
        self.render_coin_list()
        sh = self.root.winfo_screenheight()
        self._show_win("coins_win", 420, min(640, sh - 110))
        if not self.top_coins:
            self.bg("top", fetch_top)

    def _coin_title(self):
        if self._win_open("coins_win"):
            self.coins_win.title(f"Монеты и пары: выбрано {len(self.cfg['coins'])} из {MAX_COINS}")

    def _on_search_text(self):
        self.render_coin_list()
        if self._search_job:
            self.root.after_cancel(self._search_job)
        base = self.search_var.get().strip().lower().split("/")[0].strip()
        if len(base) >= 2:
            self._search_job = self.root.after(500, lambda: self.bg("search", fetch_search, base, key=base))
        else:
            self.search_results = []

    def _pick_source(self, label):
        key = next((k for k, v in SOURCES.items() if v == label), "binance")
        self.source_hint.configure(text=SOURCE_INFO[key])
        self.set_source(key)

    def _set_interval(self, v):
        self.cfg["interval"] = int(v)
        self.save()

    def _set_alpha(self, v):
        self.cfg["alpha"] = max(0.5, min(1.0, float(v) / 100))
        self.root.attributes("-alpha", self.cfg["alpha"])
        self.save()

    def _restyle(self):
        self.save()
        reopen = [(a, f) for a, f in (("settings_win", self.open_settings), ("look_win", self.open_look),
                                      ("coins_win", self.open_coins), ("about_win", self.open_about)) if self._win_open(a)]
        for a, _ in reopen:
            self._close_win(a)
        self.build_ui()
        for _, f in reopen:
            f()

    def _set_theme(self, key):
        self.cfg["theme"] = key
        self.cfg["bg_custom"] = self.cfg["accent_custom"] = None
        self._restyle()

    def _pick_bg(self):
        c = colorchooser.askcolor(color=self.t["bg"], title="Цвет фона", parent=self.look_win)[1]
        if c:
            self.cfg["bg_custom"] = c
            self._restyle()

    def _pick_accent(self):
        c = colorchooser.askcolor(color=self.t["accent"], title="Цвет неона", parent=self.look_win)[1]
        if c:
            self.cfg["accent_custom"] = c
            self._restyle()

    def _reset_colors(self):
        self.cfg["bg_custom"] = self.cfg["accent_custom"] = None
        self._restyle()

    def _set_currency(self, v):
        self.cfg["currency"] = v.lower()
        self.save()
        self.market_error = ""
        self.markets, self.hist, self.chart = {}, {}, None
        self.rows_sig = None
        self.render_rates()
        self.ensure_fx()
        if not self.inflight:
            self.refresh_markets()
        if self.tab == "chart":
            self.refresh_chart()

    def _set_lang_option(self, label):
        key = next((k for k, v in LANG_CHOICES.items() if v == label), "auto")
        if key == self.cfg["lang"]:
            return
        self.cfg["lang"] = key
        self.save()
        set_lang(key)

        def rebuild():
            for a in ("settings_win", "look_win", "coins_win", "update_win", "about_win"):
                self._close_win(a)
            self.build_ui()
            self.open_settings()
        self.root.after(60, rebuild)

    def _set_news_lang(self, label):
        self.cfg["news_lang"] = next((k for k, v in NEWS_LANGS.items() if v == label), "all")
        self.save()
        self.news = []
        self.render_news()
        self.refresh_news()

    def _set_topmost(self):
        self.cfg["topmost"] = bool(self.top_var.get())
        self.root.attributes("-topmost", self.cfg["topmost"])
        self.save()

    def _set_autostart(self):
        try:
            if not set_autostart(bool(self.auto_var.get())):
                raise OSError("автозапуск работает только в Windows")
        except Exception as e:
            self.auto_var.set(False)
            messagebox.showerror("Crypto Widget", f"Не удалось изменить автозапуск: {e}", parent=self.settings_win)

    def render_coin_list(self):
        if not self._win_open("coins_win"):
            return
        self._coin_title()
        t = self.t
        sf = self.coin_sf
        sf.clear()
        q = self.search_var.get().strip().lower()
        base_q = q.split("/")[0].strip()
        pool, seen = [], set()
        for cid, s_, n in list(self.search_results if base_q else []) + list(self.top_coins or FALLBACK_COINS):
            if cid not in seen:
                seen.add(cid)
                pool.append((cid, s_, n))
        for key in self.cfg["coins"]:
            cid = parse_key(key)[0]
            if cid not in seen:
                seen.add(cid)
                pool.append((cid, self.names.get(cid, (cid[:5], cid))[0], self.names.get(cid, (cid, cid))[1]))
        if base_q:
            pool = [c for c in pool if base_q in c[1].lower() or base_q in c[2].lower() or base_q in c[0]]
            pool.sort(key=lambda c: (c[1].lower() != base_q, not c[1].lower().startswith(base_q)))   # точное совпадение тикера — первым
        else:
            chosen = {parse_key(k)[0] for k in self.cfg["coins"]}
            pool.sort(key=lambda c: c[0] not in chosen)
        if not pool:
            tk.Label(sf.inner, text="Ничего не найдено", bg=t["bg"], fg=t["dim"]).pack(pady=8)
        for cid, s_, n in pool[:60]:
            row = tk.Frame(sf.inner, bg=t["bg"])
            row.pack(fill="x", pady=1)
            tk.Label(row, text=f"{s_.upper()}  {n[:16]}", bg=t["bg"], fg=t["fg"], anchor="w",
                     font=("Segoe UI", 9)).pack(side="left", padx=(4, 0))
            for quote, label in reversed(((None, "USDT"), ("btc", "BTC"), ("eth", "ETH"))):
                if (quote == "btc" and cid == "bitcoin") or (quote == "eth" and cid == "ethereum"):
                    continue
                key = pair_key(cid, quote)
                var = tk.BooleanVar(value=key in self.cfg["coins"])
                tk.Checkbutton(row, text=label, variable=var,
                               command=lambda k=key, c=cid, v=var, s_=s_, n=n: self._toggle_key(k, c, v, s_, n),
                               bg=t["bg"], fg=t["accent"] if quote else t["fg"], selectcolor=t["card"],
                               activebackground=t["bg"], activeforeground=t["fg"], font=("Consolas", 9, "bold")).pack(side="right")

    def _toggle_key(self, key, cid, var, symbol, name):
        coins = self.cfg["coins"]
        if var.get():
            if len(coins) >= MAX_COINS:
                var.set(False)
                messagebox.showinfo("Crypto Widget", f"Не больше {MAX_COINS} монет и пар.", parent=self.coins_win)
                return
            if key not in coins:
                coins.append(key)
            self.names[cid] = (symbol, name)
            self.cfg["names"][cid] = [symbol, name]
        else:
            if len(coins) <= 1:
                var.set(True)
                return
            coins.remove(key)
        self.save()
        self.markets = {k: v for k, v in self.markets.items() if k in coins}
        self.render_rates()
        self._coin_title()
        if self.coin_job:
            self.root.after_cancel(self.coin_job)
        self.coin_job = self.root.after(500, self._refresh_after_coins)

    def _refresh_after_coins(self):
        self.coin_job = None
        if not self.inflight:
            self.refresh_markets()

    def run(self):
        self.root.mainloop()


def main():
    try:
        CryptoWidget().run()
    except Exception as e:
        log = os.path.join(HOME, "crypto_widget_error.log")
        try:
            with open(log, "a", encoding="utf-8") as f:
                import traceback
                f.write(traceback.format_exc() + "\n")
        except OSError:
            pass
        try:
            messagebox.showerror("Crypto Widget", f"Ошибка запуска: {e}\nПодробности: {log}")
        except Exception:
            pass


if __name__ == "__main__":
    main()
