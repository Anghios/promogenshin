"""Descarga y parseo de los códigos desde crimsonwitch.com.

La página es una app Next.js: los códigos NO están como HTML plano, sino
embebidos como JSON dentro del payload de React Server Components
(`self.__next_f.push([1, "...."])`). Extraemos esos literales de cadena JS,
los decodificamos con `json.loads` (que respeta todo el escapado) y de ahí
sacamos los objetos de código.
"""

from __future__ import annotations

import json
import re
from datetime import datetime

import requests

from .models import Code, Reward

CODES_URL = "https://www.crimsonwitch.com/codes/Genshin_Impact"

_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

# Captura el literal de cadena JS dentro de self.__next_f.push([1, "...."]).
_NEXT_F_RE = re.compile(
    r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', re.DOTALL
)


def fetch_html(url: str = CODES_URL, *, timeout: int = 20) -> str:
    """Descarga el HTML crudo con un User-Agent de navegador (la web bloquea bots)."""
    resp = requests.get(url, headers={"User-Agent": _USER_AGENT}, timeout=timeout)
    resp.raise_for_status()
    return resp.text


def _decoded_rsc_chunks(html: str) -> list[str]:
    """Devuelve el texto decodificado de cada push de RSC."""
    chunks: list[str] = []
    for match in _NEXT_F_RE.finditer(html):
        try:
            # match.group(1) es un literal JSON de cadena; json.loads lo desescapa.
            chunks.append(json.loads(match.group(1)))
        except json.JSONDecodeError:
            continue
    return chunks


def _iter_json_objects(text: str, start_token: str = '{"id":'):
    """Itera objetos JSON balanceados que empiezan por `start_token` dentro de `text`."""
    idx = 0
    while True:
        idx = text.find(start_token, idx)
        if idx == -1:
            return
        depth = 0
        in_str = False
        escape = False
        for end in range(idx, len(text)):
            ch = text[end]
            if escape:
                escape = False
                continue
            if ch == "\\":
                escape = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    yield text[idx : end + 1]
                    idx = end + 1
                    break
        else:
            return  # objeto sin cerrar; abortamos


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        # Formato ISO con offset, p. ej. 2026-07-31T14:59:59+00:00
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _to_code(obj: dict) -> Code | None:
    """Convierte un dict del JSON en un Code, o None si no es un código válido."""
    code = obj.get("code")
    if not code or "rewards" not in obj:
        return None

    rewards = [
        Reward(item=r["item"], qty=int(r.get("qty", 1)))
        for r in obj.get("rewards") or []
        if isinstance(r, dict) and r.get("item")
    ]

    variants_raw = obj.get("code_variants")
    if isinstance(variants_raw, str):
        variants = [v.strip() for v in variants_raw.split(",") if v.strip()]
    elif isinstance(variants_raw, list):
        variants = [str(v).strip() for v in variants_raw if str(v).strip()]
    else:
        variants = []

    return Code(
        code=code,
        rewards=rewards,
        variants=variants,
        expires=_parse_dt(obj.get("expires")),
        added=_parse_dt(obj.get("added")),
        region_locked=obj.get("region_locked"),
        source_id=obj.get("id"),
    )


def parse_codes(html: str) -> list[Code]:
    """Extrae todos los códigos del HTML de crimsonwitch."""
    seen: set[str] = set()
    codes: list[Code] = []
    for chunk in _decoded_rsc_chunks(html):
        if '"code"' not in chunk:
            continue
        for raw_obj in _iter_json_objects(chunk):
            try:
                obj = json.loads(raw_obj)
            except json.JSONDecodeError:
                continue
            code = _to_code(obj)
            if code and code.code not in seen:
                seen.add(code.code)
                codes.append(code)
    return codes


def fetch_codes(url: str = CODES_URL, *, include_expired: bool = False) -> list[Code]:
    """Descarga y parsea los códigos. Por defecto omite los caducados."""
    codes = parse_codes(fetch_html(url))
    if not include_expired:
        codes = [c for c in codes if not c.is_expired]
    return codes


if __name__ == "__main__":  # prueba manual rápida
    found = fetch_codes(include_expired=True)
    print(f"{len(found)} códigos encontrados:\n")
    for c in found:
        flags = []
        if c.is_expired:
            flags.append("CADUCADO")
        if c.region_locked:
            flags.append(f"región={c.region_locked}")
        if c.variants:
            flags.append(f"variantes={c.variants}")
        tag = f"  [{', '.join(flags)}]" if flags else ""
        print(f"- {c.code}: {c.rewards_summary}{tag}")
