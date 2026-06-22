"""Interfaz gráfica (CustomTkinter) de Promogenshin."""

from __future__ import annotations

import threading
from typing import Optional

import customtkinter as ctk

from . import __version__, storage
from .account import Account, login, redeem_all
from .fetcher import fetch_codes
from .models import Code
from .redeem import open_redeem_page

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

GOLD = "#f5c542"
MUTED = "#9aa0aa"
GREEN = "#4ade80"
RED = "#ff6b6b"


class CodeCard(ctk.CTkFrame):
    """Tarjeta con la info de un código y sus acciones."""

    def __init__(self, master, code: Code, *, on_copy, on_auto_redeem, account: bool):
        super().__init__(master, corner_radius=10, fg_color="#23262e")
        self.code = code
        self._on_copy = on_copy

        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 2))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text=code.code,
            font=ctk.CTkFont(family="Consolas", size=20, weight="bold"),
            text_color=GOLD, anchor="w",
        ).grid(row=0, column=0, sticky="w")

        if (badge := self._badges()):
            ctk.CTkLabel(
                header, text=badge, font=ctk.CTkFont(size=11),
                text_color=MUTED, anchor="e",
            ).grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            self, text=code.rewards_summary, font=ctk.CTkFont(size=13),
            text_color="#d6d9df", anchor="w", justify="left", wraplength=540,
        ).grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 10))

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 12))

        if account:
            ctk.CTkButton(
                actions, text="Canjear en mi cuenta", width=150,
                command=lambda: on_auto_redeem(code),
            ).pack(side="left")

        ctk.CTkButton(
            actions, text="Abrir enlace", width=110, fg_color="#3a3f4b",
            hover_color="#4a505e", command=lambda: open_redeem_page(code),
        ).pack(side="left", padx=(8, 0) if account else 0)

        ctk.CTkButton(
            actions, text="Copiar", width=80, fg_color="#3a3f4b",
            hover_color="#4a505e", command=self._copy,
        ).pack(side="left", padx=(8, 0))

        self.result = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=12), anchor="w"
        )
        self.result.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 10))
        self.result.grid_remove()

    def _badges(self) -> str:
        parts: list[str] = []
        if self.code.region_locked:
            parts.append(f"🌐 {self.code.region_locked}")
        if self.code.expires:
            parts.append(f"⏳ {self.code.expires.astimezone():%d/%m/%Y}")
        if self.code.variants:
            parts.append(f"alt: {', '.join(self.code.variants)}")
        return "   ".join(parts)

    def _copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.code.code)
        self._on_copy(self.code.code)

    def set_result(self, ok: bool, msg: str):
        self.result.configure(
            text=("✓ " if ok else "✗ ") + msg, text_color=GREEN if ok else RED
        )
        self.result.grid()

    def set_pending(self):
        self.result.configure(text="… canjeando", text_color=MUTED)
        self.result.grid()


class LoginDialog(ctk.CTkToplevel):
    """Diálogo de login email+contraseña de HoYoverse."""

    def __init__(self, master, on_submit):
        super().__init__(master)
        self.title("Añadir cuenta")
        self.geometry("440x360")
        self.resizable(False, False)
        self._on_submit = on_submit

        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Iniciar sesión en HoYoverse",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).grid(row=0, column=0, padx=20, pady=(20, 4), sticky="w")

        ctk.CTkLabel(
            self,
            text=("Usa el email y contraseña de tu cuenta HoYoverse.\n"
                  "No funciona con cuentas de Google/Apple/etc.\n"
                  "La contraseña NO se guarda; solo el token (cifrado)."),
            font=ctk.CTkFont(size=11), text_color=MUTED, justify="left",
        ).grid(row=1, column=0, padx=20, pady=(0, 12), sticky="w")

        self.email = ctk.CTkEntry(self, placeholder_text="email", width=380)
        self.email.grid(row=2, column=0, padx=20, pady=6)
        self.password = ctk.CTkEntry(
            self, placeholder_text="contraseña", show="•", width=380
        )
        self.password.grid(row=3, column=0, padx=20, pady=6)

        self.info = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=12), text_color=MUTED,
            wraplength=380, justify="left",
        )
        self.info.grid(row=4, column=0, padx=20, pady=(6, 6), sticky="w")

        self.submit_btn = ctk.CTkButton(self, text="Entrar", command=self._submit)
        self.submit_btn.grid(row=5, column=0, padx=20, pady=(4, 16))

        self.after(200, self.lift)
        self.email.focus()

    def _submit(self):
        email = self.email.get().strip()
        pw = self.password.get()
        if not email or not pw:
            self.set_info("Rellena email y contraseña.", error=True)
            return
        self.submit_btn.configure(state="disabled", text="Entrando…")
        self.set_info(
            "Si aparece un captcha, se abrirá tu navegador: resuélvelo y vuelve aquí."
        )
        self._on_submit(email, pw, self)

    def set_info(self, text: str, *, error: bool = False):
        self.info.configure(text=text, text_color=RED if error else MUTED)

    def reset_button(self):
        self.submit_btn.configure(state="normal", text="Entrar")


class PromogenshinApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"Promogenshin v{__version__}")
        self.geometry("680x760")
        self.minsize(580, 520)

        self.account: Optional[Account] = self._load_account()
        self.codes: list[Code] = []
        self.cards: dict[str, CodeCard] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # --- Barra superior ---
        top = ctk.CTkFrame(self, corner_radius=0, fg_color="#1a1d23")
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            top, text="Códigos de Genshin Impact",
            font=ctk.CTkFont(size=18, weight="bold"), anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=14)
        self.refresh_btn = ctk.CTkButton(
            top, text="↻ Actualizar", width=120, command=self.refresh
        )
        self.refresh_btn.grid(row=0, column=1, padx=(0, 16), pady=14)

        # --- Barra de cuenta ---
        self.account_bar = ctk.CTkFrame(self, corner_radius=0, fg_color="#202530")
        self.account_bar.grid(row=1, column=0, sticky="ew")
        self.account_bar.grid_columnconfigure(0, weight=1)
        self._build_account_bar()

        # --- Lista ---
        self.list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list_frame.grid(row=2, column=0, sticky="nsew", padx=12, pady=(8, 4))
        self.list_frame.grid_columnconfigure(0, weight=1)

        # --- Estado ---
        self.status = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=12), text_color=MUTED, anchor="w"
        )
        self.status.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 10))

        self.refresh()

    # ---------- Cuenta ----------

    def _load_account(self) -> Optional[Account]:
        data = storage.load_account()
        return Account.from_dict(data) if data else None

    def _build_account_bar(self):
        for c in self.account_bar.winfo_children():
            c.destroy()

        if self.account:
            ctk.CTkLabel(
                self.account_bar,
                text=f"✓ {self.account.nickname or 'Cuenta'}  ·  UID {self.account.uid}"
                + (f"  ·  {self.account.server}" if self.account.server else ""),
                font=ctk.CTkFont(size=13), text_color=GREEN, anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=16, pady=10)
            self.redeem_all_btn = ctk.CTkButton(
                self.account_bar, text="Canjear todos", width=130,
                command=self.redeem_all_codes,
            )
            self.redeem_all_btn.grid(row=0, column=1, padx=(0, 8), pady=10)
            ctk.CTkButton(
                self.account_bar, text="Quitar", width=70, fg_color="#3a3f4b",
                hover_color="#4a505e", command=self.logout,
            ).grid(row=0, column=2, padx=(0, 16), pady=10)
        else:
            ctk.CTkLabel(
                self.account_bar,
                text="Sin cuenta · el auto-canje está desactivado",
                font=ctk.CTkFont(size=13), text_color=MUTED, anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=16, pady=10)
            ctk.CTkButton(
                self.account_bar, text="Añadir cuenta", width=130,
                command=self.open_login,
            ).grid(row=0, column=1, padx=(0, 16), pady=10)

    def open_login(self):
        LoginDialog(self, self._do_login)

    def _do_login(self, email: str, password: str, dialog: LoginDialog):
        def worker():
            try:
                acc = login(email, password)
                self.after(0, self._login_done, acc, dialog, None)
            except Exception as exc:  # noqa: BLE001
                self.after(0, self._login_done, None, dialog, exc)

        threading.Thread(target=worker, daemon=True).start()

    def _login_done(self, acc: Optional[Account], dialog: LoginDialog, error):
        if error or acc is None:
            dialog.reset_button()
            dialog.set_info(f"No se pudo iniciar sesión: {error}", error=True)
            return
        self.account = acc
        storage.save_account(acc.to_dict())
        dialog.destroy()
        self._build_account_bar()
        self._render(self.codes, None)  # re-render para mostrar botones de canje
        self.status.configure(text=f"Cuenta añadida: {acc.nickname} (UID {acc.uid})")

    def logout(self):
        storage.clear_account()
        self.account = None
        self._build_account_bar()
        self._render(self.codes, None)
        self.status.configure(text="Cuenta eliminada")

    # ---------- Canje ----------

    def redeem_all_codes(self):
        if not self.account or not self.codes:
            return
        self.redeem_all_btn.configure(state="disabled", text="Canjeando…")
        for code in self.codes:
            if (card := self.cards.get(code.code)):
                card.set_pending()

        codes = [c.code for c in self.codes]

        def progress(code, ok, msg):
            self.after(0, self._on_redeem_progress, code, ok, msg)

        def worker():
            try:
                redeem_all(self.account, codes, progress)
            finally:
                self.after(0, self._redeem_all_done)

        threading.Thread(target=worker, daemon=True).start()

    def redeem_single(self, code: Code):
        if not self.account:
            return
        if (card := self.cards.get(code.code)):
            card.set_pending()

        def progress(c, ok, msg):
            self.after(0, self._on_redeem_progress, c, ok, msg)

        def worker():
            redeem_all(self.account, [code.code], progress)

        threading.Thread(target=worker, daemon=True).start()

    def _on_redeem_progress(self, code: str, ok: bool, msg: str):
        if (card := self.cards.get(code)):
            card.set_result(ok, msg)
        self.status.configure(text=f"{code}: {msg}")

    def _redeem_all_done(self):
        if self.account:
            self.redeem_all_btn.configure(state="normal", text="Canjear todos")
        self.status.configure(text="Canje terminado")

    # ---------- Códigos ----------

    def refresh(self):
        self.refresh_btn.configure(state="disabled", text="Cargando…")
        self.status.configure(text="Descargando códigos…")
        threading.Thread(target=self._fetch_worker, daemon=True).start()

    def _fetch_worker(self):
        try:
            codes = fetch_codes()
            self.after(0, self._render, codes, None)
        except Exception as exc:  # noqa: BLE001
            self.after(0, self._render, [], exc)

    def _render(self, codes: list[Code], error):
        self.codes = codes
        self.cards = {}
        for child in self.list_frame.winfo_children():
            child.destroy()

        if error is not None:
            ctk.CTkLabel(
                self.list_frame,
                text=f"⚠️ No se pudieron cargar los códigos:\n{error}",
                text_color=RED, justify="left",
            ).grid(row=0, column=0, sticky="w", padx=8, pady=20)
            self.status.configure(text="Error al actualizar")
        elif not codes:
            ctk.CTkLabel(
                self.list_frame, text="No hay códigos activos ahora mismo.",
                text_color=MUTED,
            ).grid(row=0, column=0, sticky="w", padx=8, pady=20)
            self.status.configure(text="0 códigos activos")
        else:
            for i, code in enumerate(codes):
                card = CodeCard(
                    self.list_frame, code,
                    on_copy=self._on_copy,
                    on_auto_redeem=self.redeem_single,
                    account=self.account is not None,
                )
                card.grid(row=i, column=0, sticky="ew", pady=6, padx=4)
                self.cards[code.code] = card
            self.status.configure(text=f"{len(codes)} códigos activos")

        self.refresh_btn.configure(state="normal", text="↻ Actualizar")

    def _on_copy(self, code: str):
        self.status.configure(text=f"Copiado: {code}")


def main():
    PromogenshinApp().mainloop()


if __name__ == "__main__":
    main()
