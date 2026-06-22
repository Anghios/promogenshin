"""Redención de códigos.

De momento implementa la vía SIN credenciales (abrir el enlace oficial
pre-rellenado), que funciona para cualquier cuenta. El auto-redeem por
token/cookies se añadirá encima en `account.py`.
"""

from __future__ import annotations

import webbrowser

from .models import Code


def open_redeem_page(code: Code | str) -> None:
    """Abre en el navegador la página oficial con el código ya rellenado."""
    url = code.redeem_url if isinstance(code, Code) else (
        f"{Code.REDEEM_BASE}{code}"
    )
    webbrowser.open(url)
