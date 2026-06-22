# Promogenshin

Bot de escritorio para **descubrir y redimir códigos promocionales de Genshin Impact**.

## Estado actual (v0.2)

- ✅ Descarga de códigos activos desde [crimsonwitch.com](https://www.crimsonwitch.com/codes/Genshin_Impact)
  (con recompensas, caducidad, bloqueo por región y códigos alternativos).
- ✅ GUI con CustomTkinter: lista de códigos, copiar al portapapeles y
  **abrir el enlace oficial pre-rellenado** (sin credenciales).
- ✅ **Auto-redeem opcional:** login email+contraseña de HoYoverse (vía
  [genshin.py](https://github.com/seriaati/genshin.py)). Botones "Canjear en mi
  cuenta" por código y "Canjear todos". Solo se guarda el **token cifrado**
  (clave en el Administrador de credenciales de Windows), nunca la contraseña.

## Instalación

```bash
pip install -r requirements.txt
```

## Uso

```bash
python app.py
```

## Modelo de autenticación (decidido)

El QR login **no existe** para cuentas globales de Genshin (solo para la app
china Miyoushe), así que el bot usa un enfoque **híbrido**:

1. **Sin credenciales (todos):** botón "Redimir" que abre el enlace oficial
   `https://genshin.hoyoverse.com/en/gift?code=...`. Funciona incluso con
   cuentas de Google/Apple.
2. **Auto-redeem opcional (avanzado):** login email+contraseña de HoYoverse →
   se guarda **solo el token** (`stoken`, renovable), nunca la contraseña.
   Limitaciones: requiere resolver el captcha geetest y no funciona con cuentas
   de terceros (Google/Apple/etc.).

## Estructura

```
promogenshin/
  models.py    # Code, Reward
  fetcher.py   # descarga + parseo del JSON RSC de crimsonwitch
  redeem.py    # redención por enlace oficial (sin credenciales)
  account.py   # login + auto-redeem vía genshin.py
  storage.py   # guardado cifrado del token (Fernet + keyring)
  gui.py       # interfaz CustomTkinter
app.py         # punto de entrada
```

## Nota sobre el intérprete de Python

En esta máquina conviven dos Python (3.13 y 3.14). Las dependencias están
instaladas en el **3.14**, que es el que usa el lanzador `py`. Por eso ejecuta
siempre con:

```
py .\app.py
```

(Recomendado: crear un `venv` para evitar ambigüedad — ver issues.)
