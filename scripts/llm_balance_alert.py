#!/usr/bin/env python3
"""Alerta de saldo de los proveedores del modelo (job no-agent de Hermes; no usa el LLM ni gasta saldo).

Consulta el saldo de Moonshot (Kimi, modelo principal) y el credito restante de OpenRouter (respaldo).
Imprime una alerta SOLO si alguno baja del umbral o no se puede consultar; si todo esta bien no imprime
nada y el scheduler no envia mensaje (stdout vacio = ejecucion silenciosa).

Umbrales (dolares): MIN_KIMI_USD (por defecto 5) y MIN_OPENROUTER_USD (por defecto 10). Las claves se leen de
~/.hermes/.env (KIMI_API_KEY, OPENROUTER_API_KEY) y nunca se imprimen.
Instalacion: copiar a ~/.hermes/scripts/ y crear el job con --script llm_balance_alert.py --no-agent.
"""
import json
import os
import urllib.error
import urllib.request

ENV = os.path.join(os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes")), ".env")
MIN_KIMI = float(os.environ.get("MIN_KIMI_USD", "5"))
MIN_OR = float(os.environ.get("MIN_OPENROUTER_USD", "10"))
UA = {"User-Agent": "sif-balance-alert/0.1"}


def secret(name: str) -> str:
    if os.environ.get(name):
        return os.environ[name].strip()
    try:
        for line in open(ENV, encoding="utf-8").read().splitlines():
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip().strip("\"'")
    except OSError:
        pass
    return ""


def get(url: str, key: str) -> dict:
    req = urllib.request.Request(url, headers={**UA, "Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def check() -> list[str]:
    alerts = []
    k = secret("KIMI_API_KEY")
    if not k:
        alerts.append("Kimi: no hay KIMI_API_KEY en ~/.hermes/.env")
    else:
        try:
            d = get("https://api.moonshot.ai/v1/users/me/balance", k).get("data", {})
            bal = float(d.get("available_balance", 0))
            if bal < MIN_KIMI:
                alerts.append(f"Kimi (modelo principal): saldo US${bal:.2f}, por debajo de US${MIN_KIMI:.0f}. "
                              "Recarga en https://platform.moonshot.ai (es prepago y no recarga solo).")
        except (urllib.error.URLError, ValueError, OSError) as e:
            alerts.append(f"Kimi: no se pudo consultar el saldo ({type(e).__name__}).")
    o = secret("OPENROUTER_API_KEY")
    if o:
        try:
            d = get("https://openrouter.ai/api/v1/credits", o).get("data", {})
            left = float(d.get("total_credits", 0)) - float(d.get("total_usage", 0))
            if left < MIN_OR:
                alerts.append(f"OpenRouter (respaldo): quedan US${left:.2f}, por debajo de US${MIN_OR:.0f}. "
                              "Recarga en https://openrouter.ai/settings/credits.")
        except (urllib.error.URLError, ValueError, OSError) as e:
            alerts.append(f"OpenRouter: no se pudo consultar el credito ({type(e).__name__}).")
    return alerts


if __name__ == "__main__":
    a = check()
    if a:
        print("⚠️ Saldo del modelo de Hermes\n\n" + "\n".join("• " + x for x in a) +
              "\n\nSin saldo, el job de redes de las 9:00 AM y el bot de Telegram fallan.")
