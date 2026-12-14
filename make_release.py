#!/usr/bin/env python3
"""Готовит папку docs/ для выкладки на GitHub Pages: виджет, version.json, веб-версия, страница скачивания.

Использование:
    py make_release.py https://ВАШ-ЛОГИН.github.io/crypto-widget  "Что нового"  [ВАШ-ЛОГИН/crypto-widget]

Флаг --android добавляет в страницу скачивания Android-блок (когда APK готов).
Третий параметр (репозиторий) можно не указывать — он берётся из адреса сайта.
Потом загрузите папку docs/ в репозиторий GitHub (Pages -> Branch main, папка /docs).
"""
import ast
import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "crypto_widget.py")
OUT = os.path.join(HERE, "docs")
OUT_ENV = os.environ.get("CW_OUT")
if OUT_ENV:
    OUT = os.path.abspath(OUT_ENV)


def constants(text):
    """Достаёт VERSION, CONTACT_URL, DONATE_URL, DONATE из начала crypto_widget.py без запуска программы."""
    found = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ("VERSION", "CONTACT_URL", "DONATE_URL", "DONATE"):
                found[node.targets[0].id] = ast.literal_eval(node.value)
    return found


def main():
    args = [a for a in sys.argv[1:] if a != "--android"]
    android = "--android" in sys.argv[1:]
    sys.argv = sys.argv[:1] + args
    if len(sys.argv) < 2 or not sys.argv[1].startswith("https://"):
        print(__doc__)
        return 1
    base = sys.argv[1].rstrip("/")
    notes = sys.argv[2] if len(sys.argv) > 2 else ""
    repo = sys.argv[3] if len(sys.argv) > 3 else ""
    if not repo:
        m = re.match(r"https://([^./]+)\.github\.io/([^/]+)", base)
        repo = f"{m.group(1)}/{m.group(2)}" if m else "ВАШ-ЛОГИН/ВАШ-РЕПОЗИТОРИЙ"
    raw = open(SRC, "rb").read()
    c = constants(raw.decode("utf-8"))
    version = c["VERSION"]
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copy(SRC, os.path.join(OUT, "crypto_widget.py"))
    manifest = {
        "version": version,
        "url": base + "/crypto_widget.py",
        "sha256": hashlib.sha256(raw).hexdigest(),
        "notes": notes,
        "site": base + "/download.html",
        "contact": c.get("CONTACT_URL", ""),
        "donate_url": c.get("DONATE_URL", ""),
        "donate": [{"name": n, "address": a} for n, a in c.get("DONATE", [])],
    }
    if android:
        manifest["android"] = {"version": version, "url": f"https://github.com/{repo}/releases/latest/download/CryptoWidget.apk"}
    with open(os.path.join(OUT, "version.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    web = os.path.join(HERE, "web")
    gsc = ""        # код подтверждения Google Search Console (необязательно): файл site_verification.txt рядом со скриптом
    gp = os.path.join(HERE, "site_verification.txt")
    if os.path.isfile(gp):
        gsc = re.sub(r"[^A-Za-z0-9_\-]", "", open(gp, encoding="utf-8").read().strip())
    pages = ["/", "/download.html", "/privacy.html"]
    with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join(f"  <url><loc>{base}{p}</loc></url>\n" for p in pages) + "</urlset>\n")
    with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")
    if os.path.isdir(web):
        h = hashlib.sha256()                       # отпечаток файлов приложения: меняется при любой правке -> браузер видит обновление
        for root, _, files in sorted(os.walk(web)):
            for name in sorted(files):
                h.update(name.encode())
                h.update(open(os.path.join(root, name), "rb").read())
        build = h.hexdigest()[:8]
        for root, _, files in os.walk(web):
            for name in files:
                src = os.path.join(root, name)
                dst = os.path.join(OUT, os.path.relpath(src, web))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                if name.endswith((".html", ".js", ".json", ".webmanifest", ".css")):
                    text = open(src, encoding="utf-8").read()
                    if name == "download.html" and not android:
                        text = re.sub(r"<!--ANDROID-->.*?<!--/ANDROID-->", "", text, flags=re.S)
                    text = text.replace("__VERSION__", version).replace("__BUILD__", build).replace("__REPO__", repo).replace("__BASE__", base)
                    if name.endswith(".html") and gsc:
                        text = text.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="google-site-verification" content="%s">' % gsc, 1)
                    open(dst, "w", encoding="utf-8").write(text)
                else:
                    shutil.copy(src, dst)
    print(f"Готово: версия {version}, папка {OUT}")
    print(f"Загрузите папку docs в репозиторий GitHub. Адрес обновлений: {base}/version.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
