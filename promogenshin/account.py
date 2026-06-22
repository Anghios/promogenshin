"""Login en HoYoverse y redención automática de códigos vía genshin.py.

genshin.py es asíncrono; aquí exponemos envoltorios síncronos (`asyncio.run`)
pensados para llamarse desde un hilo de trabajo de la GUI, nunca desde el hilo
de Tkinter (bloquean hasta terminar, y el login puede abrir el navegador para
resolver el captcha).
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Callable, Optional

# `genshin` se importa de forma perezosa dentro de las funciones para no
# penalizar el arranque de la GUI ni obligar a tenerlo instalado salvo que se
# use el auto-redeem.

# Cooldown entre canjes para no chocar con el rate limit del endpoint de regalos.
_REDEEM_DELAY_S = 6


class LoginError(Exception):
    """Fallo de login (credenciales inválidas, cuenta inexistente, etc.)."""


@dataclass
class Account:
    cookies: dict[str, str]
    uid: int
    nickname: str
    server: str = ""

    def to_dict(self) -> dict:
        return {
            "cookies": self.cookies,
            "uid": self.uid,
            "nickname": self.nickname,
            "server": self.server,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Account":
        return cls(
            cookies=data["cookies"],
            uid=int(data["uid"]),
            nickname=data.get("nickname", ""),
            server=data.get("server", ""),
        )


def _cookies_from_result(result) -> dict[str, str]:
    return {k: str(v) for k, v in result.model_dump().items() if v}


async def _login_async(email: str, password: str, *, port: int) -> Account:
    import genshin

    client = genshin.Client(game=genshin.Game.GENSHIN)
    try:
        result = await client.login_with_password(email, password, port=port)
    except genshin.errors.GenshinException as exc:  # credenciales, etc.
        raise LoginError(str(exc)) from exc

    cookies = _cookies_from_result(result)

    # Buscamos la cuenta de Genshin para sacar el UID.
    accounts = await client.get_game_accounts()
    gi = [a for a in accounts if "hk4e" in (a.game_biz or "")]
    if not gi:
        raise LoginError(
            "El login funcionó, pero esta cuenta no tiene ningún personaje de "
            "Genshin Impact asociado en HoYoLAB."
        )
    # Si hay varias, nos quedamos con la de mayor nivel (la principal).
    best = max(gi, key=lambda a: a.level or 0)
    return Account(
        cookies=cookies,
        uid=int(best.uid),
        nickname=best.nickname or "",
        server=best.server_name or best.server or "",
    )


def login(email: str, password: str, *, port: int = 5000) -> Account:
    """Login bloqueante. Abre el navegador para el captcha si hace falta."""
    return asyncio.run(_login_async(email, password, port=port))


# Resultado de un intento de canje: (codigo, ok, mensaje).
RedeemCallback = Callable[[str, bool, str], None]


async def _redeem_all_async(
    account: Account, codes: list[str], progress: Optional[RedeemCallback]
) -> dict[str, tuple[bool, str]]:
    import genshin

    client = genshin.Client(account.cookies, game=genshin.Game.GENSHIN)
    results: dict[str, tuple[bool, str]] = {}

    for i, code in enumerate(codes):
        try:
            await client.redeem_code(code, uid=account.uid)
            ok, msg = True, "Canjeado correctamente"
        except genshin.errors.RedemptionClaimed:
            ok, msg = True, "Ya estaba canjeado"
        except genshin.errors.RedemptionInvalid:
            ok, msg = False, "Código inválido o no aplicable"
        except genshin.errors.RedemptionCooldown:
            ok, msg = False, "Rate limit (espera y reintenta)"
        except genshin.errors.GenshinException as exc:
            ok, msg = False, str(exc)

        results[code] = (ok, msg)
        if progress:
            progress(code, ok, msg)

        if i < len(codes) - 1:
            await asyncio.sleep(_REDEEM_DELAY_S)

    return results


def redeem_all(
    account: Account, codes: list[str], progress: Optional[RedeemCallback] = None
) -> dict[str, tuple[bool, str]]:
    """Canjea todos los códigos para la cuenta. Bloqueante (llamar en un hilo)."""
    return asyncio.run(_redeem_all_async(account, codes, progress))
