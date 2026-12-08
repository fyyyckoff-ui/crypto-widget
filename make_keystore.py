#!/usr/bin/env python3
"""Создаёт ключ подписи Android-приложения (один раз!) и печатает 4 значения для секретов GitHub.

    py make_keystore.py

Нужен пакет cryptography:  py -m pip install cryptography
Файл cryptowidget.p12 — ваш личный ключ. СОХРАНИТЕ его копию (флешка, облако)
и НИКОГДА не выкладывайте в репозиторий. Потеряете ключ — приложение нельзя будет обновлять поверх установленного.
"""
import base64
import datetime
import os
import secrets
import sys

try:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
    from cryptography.x509.oid import NameOID
except ImportError:
    print("Сначала выполните:  py -m pip install cryptography")
    sys.exit(1)

ALIAS = "cryptowidget"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cryptowidget.p12")


def make(path=OUT, password=None, alias=ALIAS):
    password = password or secrets.token_urlsafe(18)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Crypto Widget")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=365 * 30)).sign(key, hashes.SHA256()))
    data = pkcs12.serialize_key_and_certificates(
        alias.encode(), key, cert, None, serialization.BestAvailableEncryption(password.encode()))
    with open(path, "wb") as f:
        f.write(data)
    return data, password


def main():
    if os.path.exists(OUT):
        print(f"Файл {OUT} уже есть — он НЕ перезаписан (иначе вы потеряете прежний ключ).")
        print("Удалите его вручную, только если уверены, что приложение ещё нигде не опубликовано.")
        return 1
    data, pw = make()
    print(f"Ключ создан: {OUT}\nСделайте его копию и не публикуйте.\n")
    print("Добавьте в GitHub: репозиторий -> Settings -> Secrets and variables -> Actions -> New repository secret\n")
    print("Имя: ANDROID_KEYSTORE_PASSWORD\nЗначение:", pw, "\n")
    print("Имя: ANDROID_KEY_PASSWORD\nЗначение:", pw, "\n")
    print("Имя: ANDROID_KEY_ALIAS\nЗначение:", ALIAS, "\n")
    print("Имя: ANDROID_KEYSTORE_B64\nЗначение (одной строкой):\n" + base64.b64encode(data).decode())
    return 0


if __name__ == "__main__":
    sys.exit(main())
