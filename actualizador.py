import json
import urllib.request
import urllib.error
import urllib.parse
import hashlib
import os
import re
import base64
import zipfile
import shutil
import io
import subprocess
import tempfile
import time
from datetime import datetime, timezone

APPS = [
    {
        "id": "pldmgr", 
        "author": "itsPLK", 
        "api": "https://api.github.com/repos/itsPLK/ps5-payload-manager/releases",
        "source": "https://github.com/itsPLK/ps5-payload-manager/releases",
        "category": "Utilidades y Herramientas",
        "description": "Un panel moderno basado en web para administrar, importar y cargar automáticamente payloads en tu PS5."
    },
    {
        "id": "ShadowMountPlus", 
        "author": "drakmor", 
        "api": "https://api.github.com/repos/drakmor/ShadowMountPlus/releases",
        "source": "https://github.com/drakmor/ShadowMountPlus/releases",
        "category": "Utilidades y Herramientas",
        "description": "Un payload de 'Auto-Montaje' en segundo plano y totalmente automatizado para consolas PlayStation 5 con Jailbreak.",
        "extract_file": "shadowmountplus.elf"
    },
    {
        "id": "ftpsrv", 
        "author": "ps5-payload-dev", 
        "api": "https://api.github.com/repos/ps5-payload-dev/ftpsrv/releases",
        "source": "https://github.com/ps5-payload-dev/ftpsrv/releases",
        "category": "Redes y Servidores",
        "description": "Un servidor FTP sencillo para la PS5."
    },
    {
        "id": "kstuff-ng",
        "author": "EchoStretch",
        "api": "https://api.github.com/repos/EchoStretch/kstuff-ng/releases",
        "source": "https://github.com/EchoStretch/kstuff-ng/releases",
        "category": "Sistema y Jailbreak",
        "description": "kstuff de nueva generación para firmware 1.00 a 14.42, con soporte FPKG integrado.",
        # En la v1.06 había dos ficheros: kstuff.elf (1.00–13.60) y kstuff-14xx.elf (14.xx). Desde
        # la v1.07 es uno solo, kstuff.elf, que vale de 1.00 a 14.42.
        "asset_name": "kstuff.elf"
    },
    # elf-arsenal desactivado: solo se publica en git.etawen.dev, cuyo filtro anti-robots
    # impide que la PS5 lo descargue. Para volver a publicarlo, quita las '#'.
    # {
    #     "id": "elf-arsenal", 
    #     "author": "soniciso", 
    #     "api": "https://git.etawen.dev/api/v1/repos/soniciso/elf-arsenal/releases",
    #     "source": "https://git.etawen.dev/soniciso/elf-arsenal/releases",
    #     "category": "Utilidades y Herramientas",
    #     "description": "Varios payloads ELF empaquetados juntos.",
    #     # git.etawen.dev a ratos no deja descargar a programas: se sirve una copia desde hosted/mirror/.
    #     "mirror": True
    # },
    {
        "id": "garlic-savemgr", 
        "author": "earthonion", 
        # Se coge de GitHub: git.etawen.dev tiene un filtro anti-robots que impide
        # descargarlo a la PS5 y al Action. El autor publica lo mismo en ambos sitios.
        "api": "https://api.github.com/repos/earthonion/garlic-savemgr/releases",
        "source": "https://github.com/earthonion/garlic-savemgr/releases",
        "category": "Utilidades y Herramientas",
        "description": "Descifrado/cifrado/exploración de partidas guardadas de PS5 con interfaz web integrada."
    },
    {
        "id": "Lapy-JB-Daemon", 
        "author": "itsPLK", 
        "api": "https://api.github.com/repos/itsPLK/PS5-Lapy-JB-Daemon/releases",
        "source": "https://github.com/itsPLK/PS5-Lapy-JB-Daemon/releases",
        "category": "Sistema y Jailbreak",
        "description": "Demonio de jailbreak homebrew independiente para PS5. Imita la API de jailbreak bajo demanda de etaHEN."
    },
    {
        "id": "game-compressor", 
        "author": "juma-sayeh", 
        "api": "https://api.github.com/repos/juma-sayeh/PS5-Game-Compressor/releases",
        "source": "https://github.com/juma-sayeh/PS5-Game-Compressor/releases",
        "category": "Utilidades y Herramientas",
        "description": "Comprime juegos de PS5 fácilmente."
    },
    {
        "id": "nanoDNS", 
        "author": "drakmor", 
        "api": "https://api.github.com/repos/drakmor/nanoDNS/releases",
        "source": "https://github.com/drakmor/nanoDNS/releases",
        "category": "Redes y Servidores",
        "description": "Un servidor DNS diminuto, rápido y seguro."
    },
    {
        "id": "PS5-AutoupdaterPM", 
        "author": "cacharrearconjuan", 
        "api": "https://api.github.com/repos/cacharrearconjuan/PS5-AutoupdaterPM/releases",
        "source": "https://github.com/cacharrearconjuan/PS5-AutoupdaterPM/releases",
        "category": "Utilidades y Herramientas",
        "description": "Payload para la descarga y actualización automática del Payload Manager en PS5."
    },
    # pegasus-dl quitado del catálogo el 26/12/2026. Para volver a publicarlo, quita las '#'.
    # {
    #     "id": "pegasus-dl",
    #     "author": "pegasus-ps5",
    #     "api": "https://api.github.com/repos/pegasus-ps5/pegasus-dl/releases",
    #     "source": "https://github.com/pegasus-ps5/pegasus-dl/releases",
    #     "category": "Utilidades y Herramientas",
    #     "description": "Herramienta de descarga pegasus-dl para PS5."
    # },
    {
        "id": "ps5-webkit-autoloader", 
        "author": "itsPLK", 
        "api": "https://api.github.com/repos/itsPLK/ps5-webkit-autoloader/releases",
        "source": "https://github.com/itsPLK/ps5-webkit-autoloader/releases",
        "category": "Sistema y Jailbreak",
        "description": "Cargador automático para PS5 basado en el exploit WebKit."
    },
    {
        "id": "Common-FPS-for-PS5", 
        "author": "porhe911", 
        "api": "https://api.github.com/repos/porhe911/Common-FPS-for-PS5/releases",
        "source": "https://github.com/porhe911/Common-FPS-for-PS5/releases",
        "category": "Utilidades y Herramientas",
        "description": "Parches y utilidades de desbloqueo de tasa de frames (FPS) para PS5."
    },
    {
        "id": "onionHEN", 
        "author": "aydencharles", 
        "api": "https://api.github.com/repos/aydencharles/onionHEN/releases",
        "source": "https://github.com/aydencharles/onionHEN/releases",
        "category": "Sistema y Jailbreak",
        "description": "Homebrew Enabler (onionHEN) para PlayStation 5."
    },
    {
        "id": "elfldr", 
        "author": "ps5-payload-dev", 
        "api": "https://api.github.com/repos/ps5-payload-dev/elfldr/releases",
        "source": "https://github.com/ps5-payload-dev/elfldr/releases",
        "category": "Sistema y Jailbreak",
        "description": "Cargador de payloads para PS5 a través del puerto 9021."
    },
    {
        "id": "ps5-pkg-manager", 
        "author": "itsPLK", 
        "api": "https://api.github.com/repos/itsPLK/ps5-pkg-manager/releases",
        "source": "https://github.com/itsPLK/ps5-pkg-manager/releases",
        "category": "Utilidades y Herramientas",
        "description": "Gestor de paquetes (PKG) para PlayStation 5."
    },
    {
        "id": "ps5-patchdl",
        "author": "knutwurst",
        "api": "https://api.github.com/repos/knutwurst/ps5-patchdl/releases",
        "source": "https://github.com/knutwurst/ps5-patchdl/releases",
        "category": "Utilidades y Herramientas",
        "description": "Busca, descarga e instala las actualizaciones oficiales de tus juegos de PS5 desde el navegador.",
        # El repo publica el .elf junto a un .zip de código; asset_suffix fuerza el .elf.
        "asset_suffix": ".elf"
    },
    {
        "id": "ps5upload",
        "author": "phantomptr",
        "api": "https://api.github.com/repos/phantomptr/ps5upload/releases",
        "source": "https://github.com/phantomptr/ps5upload/releases",
        "category": "Utilidades y Herramientas",
        "description": "Helper de PS5 Upload: se usa con su app de PC o móvil para pasar juegos y homebrew a la PS5 más rápido.",
        # La release trae ps5upload-<ver>.elf junto a muchos .zip de la app (PS5Upload-*.zip);
        # asset_suffix fuerza el .elf. Sin allow_prerelease: el autor solo marca como
        # 'Latest' las versiones ya probadas en consola.
        "asset_suffix": ".elf"
    },
    {
        "id": "web-file-mgr",
        "author": "owendswang",
        "api": "https://api.github.com/repos/owendswang/ps5-web-file-manager/releases",
        "source": "https://github.com/owendswang/ps5-web-file-manager/releases",
        "category": "Utilidades y Herramientas",
        "description": "Gestor de archivos para PS5 con interfaz web.",
        # La release trae 2 .elf (web-file-mgr-*.elf y el helper wfm-7zip-helper.elf);
        # cogemos siempre el que empieza por 'web-file-mgr'.
        "asset_prefix": "web-file-mgr"
    },
    {
        "id": "ps4mount",
        "author": "gasb07",
        "api": "https://api.github.com/repos/gasb07/ps4mount/releases",
        "source": "https://github.com/gasb07/ps4mount/releases",
        "category": "Utilidades y Herramientas",
        "description": "Monta y carga juegos de PS4 en la PS5.",
        # El único payload se llama 'ps4mount.elf'. Con asset_prefix saltamos la regla
        # general que evita los nombres con 'ps4', solo para este repo.
        "asset_prefix": "ps4mount"
    },
    {
        "id": "LZ4-Game-Compressor",
        "author": "gameboy829",
        "api": "https://api.github.com/repos/gameboy829/PS5-LZ4-Game-Compressor/releases",
        "source": "https://github.com/gameboy829/PS5-LZ4-Game-Compressor/releases",
        "category": "Utilidades y Herramientas",
        "description": "Compresor de juegos de PS5 con LZ4.",
        # Todas sus versiones son prerelease (no hay 'latest'); con allow_prerelease
        # cogemos la prerelease más reciente, solo para este repo.
        "allow_prerelease": True,
        "asset_prefix": "LZ4-Game-Compressor"
    }
]

# --- Catálogo aparte para firmware 14.00–14.42: payloads_14.42.json (+ icons_14.42.json) ---
# No toca payloads.json. Cada payload descargado se comprueba antes de publicarlo: tiene que
# llevar dentro la tabla de firmware de la 14.42 del SDK de PS5 (sin ella, el payload no
# arranca en la 14.42). Si una versión nueva no la trae, se mantiene la última que sí la traía;
# y si nunca la ha traído, ese payload no aparece hasta que el autor publique una que valga.
# "name" es el nombre que se ve en el Payload Manager; los ids van distintos de los de
# payloads.json cuando es otro payload (otro fork), para que no se mezclen si alguien tiene
# los dos repositorios añadidos.
APPS_1442 = [
    {
        "id": "elnino-autoloader-eymenhuda",
        "name": "ElNino autoloader (eymenhuda)",
        "author": "eymenhuda",
        "api": "https://api.github.com/repos/eymenhuda/elnino-autoloader/releases",
        "source": "https://github.com/eymenhuda/elnino-autoloader/releases",
        "category": "Sistema y Jailbreak",
        "description": "Autoloader sin conexión para 14.00–14.42: instala un icono en la pantalla de inicio que lanza el jailbreak ElNino y después tus payloads de autoload.txt (o el Payload Manager que lleva dentro).",
        "asset_prefix": "eymenhuda-elninoautoloader",
        # El autor resube el .elf a la misma release (mismo nombre y versión) cada vez que
        # cambia algo: se descarga siempre para que el checksum no se quede viejo.
        "sin_cache": True
    },
    {
        "id": "elnino-autoloader-amrly02",
        "name": "ElNino autoloader (amrly02)",
        "author": "amrly02",
        "api": "https://api.github.com/repos/amrly02/elnino-autoloader/releases",
        "source": "https://github.com/amrly02/elnino-autoloader/releases",
        "category": "Sistema y Jailbreak",
        "description": "Autoloader de ElNino para 14.00–14.42: guarda el jailbreak en la consola para usarlo sin conexión y carga tus payloads de autoload.txt.",
        "asset_prefix": "elnino-autoloader-installer"
    },
    {
        "id": "kstuff-ng-14xx",
        "name": "kstuff-ng",
        # Desde el 27/12/2026, el kstuff-ng oficial (antes era el fork de Fenix46). Se
        # mantiene el id para que quien ya lo tenga vea la actualización.
        "author": "EchoStretch",
        "api": "https://api.github.com/repos/EchoStretch/kstuff-ng/releases",
        "source": "https://github.com/EchoStretch/kstuff-ng/releases",
        "category": "Sistema y Jailbreak",
        "description": "kstuff-ng oficial, compatible con firmware 1.00 a 14.42, con soporte FPKG.",
        # Desde la v1.07 hay un solo fichero para todo (kstuff.elf). Si el autor volviera a
        # separarlos, se coge antes el de 14.xx. Siempre se comprueba que trae la 14.42.
        "asset_name": ["kstuff-14xx.elf", "kstuff.elf"]
    },
    # kstuff-ng fastrace quitado del catálogo el 27/12/2026. Para volver a publicarlo, quita las '#'.
    # {
    #     "id": "kstuff-ng-fastrace",
    #     "name": "kstuff-ng fastrace",
    #     "author": "eymenhuda",
    #     "api": "https://api.github.com/repos/eymenhuda/kstuff-ng-fastrace/releases",
    #     "source": "https://github.com/eymenhuda/kstuff-ng-fastrace/releases",
    #     "category": "Sistema y Jailbreak",
    #     "description": "kstuff-ng 14.xx más rápido: instala los parches FPKG en unos 20 s en vez de unos 50. Probado en 14.00–14.42.",
    #     "asset_suffix": ".elf"
    # },
    {
        "id": "ShadowMountPlus-14xx",
        "name": "ShadowMountPlus 14.xx",
        "author": "Fenix46",
        "api": "https://api.github.com/repos/Fenix46/ShadowMountPlus-14.23/releases",
        "source": "https://github.com/Fenix46/ShadowMountPlus-14.23/releases",
        "category": "Utilidades y Herramientas",
        "description": "ShadowMountPlus con soporte de firmware 14.00–14.42: monta automáticamente en segundo plano los juegos en imagen.",
        # La release trae el .elf suelto y un .zip con todo; se coge el .elf. Si algún día
        # solo viniera el .zip, se extrae a una carpeta propia para no pisar otros ficheros.
        "asset_suffix": ".elf",
        "extract_file": "shadowmountplus.elf",
        "extract_dir": "hosted/fw14xx"
    },
    {
        "id": "nexHEN",
        "name": "nexHEN",
        "author": "ItsJokerZz",
        "api": "https://api.github.com/repos/ItsJokerZz/nexHEN/releases",
        "source": "https://github.com/ItsJokerZz/nexHEN/releases",
        "category": "Sistema y Jailbreak",
        "description": "Homebrew Enabler (HEN) con su propio menú (nexHEN Toolbox), con soporte completo de 14.00 a 14.42.",
        # La release trae nexHEN-PS5.elf y nexHEN-PS4.elf: se fuerza el de PS5.
        "asset_prefix": "nexHEN-PS5"
    },
    {
        "id": "nanoDNS",
        "author": "drakmor",
        "api": "https://api.github.com/repos/drakmor/nanoDNS/releases",
        "source": "https://github.com/drakmor/nanoDNS/releases",
        "category": "Redes y Servidores",
        "description": "Un servidor DNS diminuto, rápido y seguro."
    },
    {
        "id": "ftpsrv-ng",
        "name": "ftpsrv (drakmor)",
        "author": "drakmor",
        "api": "https://api.github.com/repos/drakmor/ftpsrv/releases",
        "source": "https://github.com/drakmor/ftpsrv/releases",
        "category": "Redes y Servidores",
        "description": "Servidor FTP para la PS5 (versión de drakmor, con soporte de 14.40 y 14.42).",
        # Publica ftpsrv-ps5.elf y ftpsrv-ps4.elf, y siempre como prerelease.
        "asset_prefix": "ftpsrv-ps5",
        "allow_prerelease": True
    },
]
# Firma de la 14.42 en la tabla de firmware del SDK de PS5 (0x14420000 en little-endian).
FIRMA_FW_1442 = bytes.fromhex("00004214")

# --- Payloads alojados en carpetas de hosted/ (no vienen de releases de GitHub) ---
# Cada uno vive en su propia carpeta hosted/<folder>/. Para ACTUALIZAR no se toca el
# código: solo dejas el nuevo .elf (y, si quieres, un icono .png/.jpg/.svg) en esa
# carpeta. El script coge el .elf más reciente, saca la versión de su nombre, calcula
# el checksum SHA-256 y usa la imagen de la carpeta como icono. Si dejas varios .elf,
# coge el de versión más alta (orden natural: test10 > test9). Se añaden al final.
HOSTED_PAYLOADS = [
    # Desactivados el 30/11/2026: sustituidos por kstuff-ng. Sus ficheros siguen en
    # hosted/kstuff_fpkg/; para volver a publicarlos, quita las '#' de estas líneas.
    # {
    #     # Se mantiene el id "kstuff-fpkg" para que quien ya lo tenga instalado siga recibiendo actualizaciones.
    #     "id": "kstuff-fpkg",
    #     "name": "kstuff (FPKG) hasta 11.60",
    #     "folder": "kstuff_fpkg/Hasta11.60",   # carpeta dentro de hosted/
    #     "author": "comunidad",
    #     "category": "Sistema y Jailbreak",
    #     "description": "kstuff para firmware HASTA 11.60. Necesario para poder lanzar FPKG (juegos en formato PKG).",
    # },
    # {
    #     "id": "kstuff-fpkg-12",
    #     "name": "kstuff (FPKG) desde 12.00",
    #     "folder": "kstuff_fpkg/Desde12.00",   # carpeta dentro de hosted/
    #     "author": "comunidad",
    #     "category": "Sistema y Jailbreak",
    #     "description": "kstuff para firmware 12.00 O SUPERIOR. Necesario para poder lanzar FPKG (juegos en formato PKG).",
    # },
]

# --- Formato de catálogo que entiende PS5 Payload Manager (ver CUSTOM_REPOSITORIES.md) ---
NOMBRE_REPO = "Cacharrear con Juan"
BASE_URL = "https://cacharrearconjuan.github.io/mis-payloads-ps5"
# Límites del Payload Manager: data URI PNG/JPEG/SVG, máx. 12.288 caracteres, sin WebP ni URLs
MAX_ICON_LEN = 12000

EXEC_EXTENSIONS = ('.elf', '.bin', '.zip')
IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg')
HOSTED_FOLDER = "hosted"

# Palabras que delatan que una imagen NO es el icono (badges, capturas, donaciones...)
EXCLUDE_IMAGE_KEYWORDS = (
    'shields.io', 'badge', 'workflows', 'ko-fi', 'buymeacoffee', 'paypal', 'discord',
    'star-history', 'contrib.rocks', 'sponsor', 'banner', 'screenshot', 'screen',
    'preview', 'capture', 'demo', 'donat', 'alipay', 'wechat', 'flag-', 'favicon',
    'node_modules', 'mock', 'emoji', 'sprite'
)
# Carpetas habituales de iconos además de la raíz (el icono de un subproyecto no vale)
CARPETAS_ICONO = ('assets', 'assets-app', 'asset', 'images', 'image', 'img', 'icons', 'icon',
                  'res', 'resources', 'media', 'logo', 'art', 'sce_sys', '.github', 'docs')

# Límites de lectura HTTP y de binarios/zips
MAX_JSON_BYTES = 10 * 1024 * 1024
MAX_PAYLOAD_BYTES = 64 * 1024 * 1024

def _leer_con_tope(stream, max_bytes):
    datos = stream.read(max_bytes + 1)
    if len(datos) > max_bytes:
        raise ValueError(f"respuesta supera el límite de {max_bytes} bytes")
    return datos

def _api_json(url, headers, timeout=15):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(_leer_con_tope(res, MAX_JSON_BYTES).decode())

def construir_raw_url(repo_api_url, default_branch, file_path):
    file_path = urllib.parse.quote(file_path.lstrip('/'))
    if "api.github.com/repos/" in repo_api_url:
        slug_repo = repo_api_url.split("api.github.com/repos/")[1]
        return f"https://raw.githubusercontent.com/{slug_repo}/{default_branch}/{file_path}"
    elif "/api/v1/repos/" in repo_api_url:  # Gitea / Forgejo
        base_host, slug_repo = repo_api_url.split("/api/v1/repos/")
        return f"{base_host}/{slug_repo}/raw/branch/{default_branch}/{file_path}"
    return ""

def _prioridad_icono(path):
    """0 = icon0 (estándar PS5), 1 = icon/logo, 2 = contiene icon/logo; None = no es icono."""
    path_lower = path.lower()
    nombre, ext = os.path.splitext(os.path.basename(path_lower))
    if ext not in IMAGE_EXTENSIONS or any(k in path_lower for k in EXCLUDE_IMAGE_KEYWORDS):
        return None
    if nombre == "icon0":
        return 0
    if nombre in ("icon", "logo", "app_icon", "appicon", "app-icon"):
        return 1
    if "icon" in nombre or "logo" in nombre:
        return 2
    return None

def listar_arbol(repo_api_url, default_branch, headers):
    """Rutas de todos los ficheros del repo (GitHub o Gitea)."""
    ref = default_branch
    if "/api/v1/repos/" in repo_api_url:
        # Gitea pide el SHA del commit, no el nombre de la rama
        rama = _api_json(f"{repo_api_url}/branches/{urllib.parse.quote(default_branch)}", headers)
        ref = rama["commit"]["id"]
        url = f"{repo_api_url}/git/trees/{ref}?recursive=true&per_page=10000"
    else:
        url = f"{repo_api_url}/git/trees/{urllib.parse.quote(ref)}?recursive=1"
    data = _api_json(url, headers)
    return [i["path"] for i in data.get("tree", []) if i.get("type") == "blob"]

def iconos_del_arbol(rutas):
    """Iconos del repo, mejor primero. Solo raíz o una carpeta típica (assets/, img/...):
    así no se cuela el icono de un subproyecto (p. ej. elf-arsenal/ftpsrv-src/assets/icon0.png)."""
    candidatos = []
    for path in rutas:
        prio = _prioridad_icono(path)
        if prio is None:
            continue
        carpetas = path.lower().split("/")[:-1]
        if len(carpetas) > 1 or (carpetas and carpetas[0] not in CARPETAS_ICONO):
            continue
        candidatos.append((prio, len(carpetas), path))
    return [p for _, _, p in sorted(candidatos)]

def imagenes_del_readme(texto, repo_api_url, default_branch):
    """Imágenes del README: primero las que se llaman icon/logo, luego el resto (máx. 3).
    Luego se exige que sean casi cuadradas, así una captura o un banner no cuela."""
    etiquetas = re.findall(r'<img[^>]*>', texto, re.I) + re.findall(r'!\[[^\]]*\]\([^)\s]+[^)]*\)', texto)
    con_nombre, resto = [], []
    for tag in etiquetas:
        m = re.search(r'src=["\']([^"\']+)', tag, re.I) or re.search(r'\]\(([^)\s]+)', tag)
        if not m:
            continue
        url = m.group(1).strip()
        url_lower = url.lower()
        if any(k in url_lower for k in EXCLUDE_IMAGE_KEYWORDS) or url_lower.startswith("data:"):
            continue
        if url.startswith(("http://", "https://")):
            if "github.com/" in url and "/blob/" in url:
                url = url.replace("github.com/", "raw.githubusercontent.com/").replace("/blob/", "/")
        else:
            url = construir_raw_url(repo_api_url, default_branch, re.sub(r'^\./', '', url))
        if not url:
            continue
        (con_nombre if re.search(r'icon|logo', tag, re.I) else resto).append(url)
    vistos, salida = set(), []
    for u in con_nombre + resto[:3]:
        if u not in vistos:
            vistos.add(u); salida.append(u)
    return salida

def candidatos_icono(app, headers, release=None):
    """Lista ordenada de (url, exigir_cuadrado). Orden:
       0) "icon" manual en APPS  1) imagen icon0/icon/logo subida a la release
       2) icono en el propio repo  3) logo del README  4) avatar del autor/organización."""
    if app.get("icon"):
        return [(app["icon"], False)]
    salida = []

    for asset in (release or {}).get("assets", []):
        if _prioridad_icono(asset.get("name", "")) is not None:
            salida.append((asset.get("browser_download_url", ""), True))

    repo_api_url = re.sub(r'/releases$', '', app['api'].rstrip('/'))
    default_branch, avatar = "main", ""
    try:
        repo_data = _api_json(repo_api_url, headers)
        default_branch = repo_data.get("default_branch") or "main"
        avatar = (repo_data.get("owner") or {}).get("avatar_url") or repo_data.get("avatar_url") or ""
    except Exception as e:
        print(f"    (sin datos del repo: {e})")

    rutas = []
    try:
        rutas = listar_arbol(repo_api_url, default_branch, headers)
        salida += [(construir_raw_url(repo_api_url, default_branch, p), True) for p in iconos_del_arbol(rutas)]
    except Exception as e:
        print(f"    (no se pudo listar el repo: {e})")

    readme = next((p for p in rutas if "/" not in p and p.lower().startswith("readme")
                   and p.lower().endswith((".md", ".markdown"))), None)
    if readme:
        try:
            texto = _leer(construir_raw_url(repo_api_url, default_branch, readme))[0].decode("utf-8", "ignore")
            salida += [(u, True) for u in imagenes_del_readme(texto, repo_api_url, default_branch)]
        except Exception as e:
            print(f"    (no se pudo leer el README: {e})")

    # Lo de siempre como último recurso: avatar (o identicon generado por GitHub/Gitea)
    if avatar:
        salida.append((avatar, False))
    if "github.com" in app.get("source", ""):
        salida.append((f"https://github.com/{app['author']}.png", False))
    return salida

def _leer(url_o_ruta, timeout=20):
    if url_o_ruta.startswith(("http://", "https://")):
        req = urllib.request.Request(url_o_ruta, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return _leer_con_tope(res, MAX_JSON_BYTES), res.headers.get("Content-Type", "")
    with open(url_o_ruta, "rb") as f:
        return _leer_con_tope(f, MAX_JSON_BYTES), ""

def _pillow():
    """Pillow hace falta para redimensionar PNG/JPEG/WebP."""
    try:
        from PIL import Image, ImageOps
    except ImportError as e:
        raise ImportError("Pillow no está instalado (instálalo con: pip install -r requirements.txt)") from e
    return Image, ImageOps

def _es_casi_cuadrada(ancho, alto):
    return ancho > 0 and alto > 0 and 0.75 <= ancho / alto <= 1.33

def convertir_icono_a_data_uri(icon_url, exigir_cuadrado=False):
    """Descarga una imagen y la deja como data URI PNG/JPEG/SVG <= MAX_ICON_LEN (128 px máx)."""
    if not icon_url:
        return ""
    raw, mime = (base64.b64decode(icon_url.split(",", 1)[1]), icon_url.split(";")[0][5:]) \
        if icon_url.startswith("data:image/") else _leer(icon_url)

    # SVG: se deja tal cual si cabe (no se rasteriza)
    cabeza = raw.lstrip()[:300]
    if "svg" in mime.lower() or cabeza.startswith(b"<svg") or (cabeza.startswith(b"<?xml") and b"<svg" in cabeza):
        texto = re.sub(r"\s+", " ", re.sub(r"<!--.*?-->", "", raw.decode("utf-8", "ignore"), flags=re.S)).strip()
        vb = re.search(r'viewBox=["\'][\d.\-]+[\s,]+[\d.\-]+[\s,]+([\d.]+)[\s,]+([\d.]+)', texto)
        if exigir_cuadrado and vb and not _es_casi_cuadrada(float(vb.group(1)), float(vb.group(2))):
            raise ValueError("SVG no cuadrado (banner/captura)")
        uri = "data:image/svg+xml;base64," + base64.b64encode(texto.encode()).decode()
        if len(uri) <= MAX_ICON_LEN:
            return uri
        raise ValueError("SVG demasiado grande")

    Image, ImageOps = _pillow()
    img = Image.open(io.BytesIO(raw))
    img.seek(0)  # GIF/WebP animados: primer fotograma
    if exigir_cuadrado and not _es_casi_cuadrada(*img.size):
        raise ValueError(f"no es cuadrada {img.size} (banner/captura)")
    try:
        img = ImageOps.exif_transpose(img)
    except Exception:
        pass
    img = img.convert("RGBA")
    transparente = img.getchannel("A").getextrema()[0] < 250
    if not transparente:
        img = img.convert("RGB")

    for lado in (128, 96, 80, 64, 48):
        peque = img.copy()
        peque.thumbnail((lado, lado), Image.Resampling.LANCZOS)
        intentos = [("PNG", peque, {})]
        intentos += [("PNG", peque.quantize(colors=c, method=Image.Quantize.FASTOCTREE), {}) for c in (128, 64, 32)]
        if not transparente:
            intentos += [("JPEG", peque, {"quality": q}) for q in (85, 75)]
        for formato, im, extra in intentos:
            buf = io.BytesIO()
            im.save(buf, format=formato, optimize=True, **extra)
            uri = f"data:image/{formato.lower()};base64," + base64.b64encode(buf.getvalue()).decode()
            if len(uri) <= MAX_ICON_LEN:
                return uri
    raise ValueError("no cabe en el límite de tamaño")

def slug(texto):
    """Mismo algoritmo que slot_slug() del Payload Manager, para que el id no cambie."""
    out, ultimo_guion = [], True
    for c in texto:
        if c.isascii() and c.isalnum():
            out.append(c.lower()); ultimo_guion = False
        elif c in "._" and out and out[-1] != ".":
            out.append(c); ultimo_guion = False
        elif not ultimo_guion:
            out.append("-"); ultimo_guion = True
    return "".join(out).rstrip("-")

def es_version_valida(tag_name):
    return "alpha" not in tag_name.lower()

def extraer_ejecutables_validos(release):
    if release.get("draft", False):
        return []
    tag_name = release.get("tag_name", "")
    if not es_version_valida(tag_name):
        return []
        
    ejecutables = []
    for asset in release.get("assets", []):
        nombre = asset.get("name", "")
        nombre_lower = nombre.lower()
        if not nombre_lower.endswith(EXEC_EXTENSIONS): 
            continue
        if "install" in nombre_lower and "installer_" not in nombre_lower: 
            continue
        ejecutables.append({
            "nombre": nombre,
            "url": asset.get("browser_download_url", "")
        })
    return ejecutables

def _version_desde_nombre(nombre):
    """Saca una versión legible del nombre del fichero: primer patrón tipo 1.13...
    'kstuff1.13-fpkg-dr-test8-rest.elf' -> '1.13-fpkg-dr-test8-rest'. Si no hay patrón
    de versión, usa el nombre sin extensión."""
    stem = os.path.splitext(nombre)[0]
    m = re.search(r'\d+\.\d+[\w.\-]*', stem)
    return m.group(0) if m else stem

def _orden_natural(nombre):
    """Clave de orden natural para que 'test10' quede por encima de 'test9'."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', nombre)]

def _fecha_fichero(ruta):
    """Fecha (AAAA-MM-DD) en que se subió el fichero: la del último commit de git que
    lo tocó. Si no hay git/historial, usa la fecha de modificación del fichero."""
    try:
        # 1º: primer commit en que apareció ESTE contenido exacto (por su hash de git), en
        # cualquier ruta: mover el fichero de carpeta no cambia su fecha, y un fichero nuevo
        # parecido a otro no hereda la fecha del viejo. 2º: último commit que tocó la ruta.
        blob = subprocess.run(["git", "hash-object", ruta],
                              capture_output=True, text=True, timeout=15).stdout.strip()
        if blob:
            out = subprocess.run(["git", "log", f"--find-object={blob}", "--format=%cd", "--date=short"],
                                 capture_output=True, text=True, timeout=30)
            fechas = out.stdout.split()
            if fechas:
                return fechas[-1]
        out = subprocess.run(["git", "log", "-1", "--format=%cd", "--date=short", "--", ruta],
                             capture_output=True, text=True, timeout=15)
        fecha = out.stdout.strip()
        if fecha:
            return fecha
    except Exception:
        pass
    try:
        return datetime.fromtimestamp(os.path.getmtime(ruta), timezone.utc).strftime("%Y-%m-%d")
    except OSError:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

def escanear_payload_hosted(hp):
    """Escanea hosted/<folder>/ y devuelve (filename, version, ruta_local, icono_local)
    con el .elf/.bin de versión más alta, o None si la carpeta no existe o está vacía."""
    carpeta = os.path.join(HOSTED_FOLDER, hp["folder"])
    if not os.path.isdir(carpeta):
        return None
    ejecutables = [f for f in os.listdir(carpeta) if f.lower().endswith(('.elf', '.bin'))]
    if not ejecutables:
        return None
    ejecutables.sort(key=_orden_natural)
    if len(ejecutables) > 1:
        print(f"    AVISO: {len(ejecutables)} ejecutables en {carpeta}; uso el más nuevo: {ejecutables[-1]}")
    nombre = ejecutables[-1]
    ruta = os.path.join(carpeta, nombre)
    # Icono: imagen de la carpeta (se prefiere icon0.*)
    imagenes = [f for f in os.listdir(carpeta)
                if os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS]
    imagenes.sort(key=lambda f: (0 if os.path.splitext(f)[0].lower() == "icon0" else 1, f.lower()))
    icono = os.path.join(carpeta, imagenes[0]) if imagenes else ""
    return nombre, _version_desde_nombre(nombre), ruta, icono

MIRROR_FOLDER = os.path.join(HOSTED_FOLDER, "mirror")

def guardar_copia(app, nombre, datos):
    """Guarda en hosted/mirror/<id>/ una copia del payload (borrando las versiones anteriores
    de esa carpeta) y devuelve su URL en GitHub Pages."""
    pid = slug(app['id'])
    carpeta = os.path.join(MIRROR_FOLDER, pid)
    os.makedirs(carpeta, exist_ok=True)
    for f in os.listdir(carpeta):
        if f != nombre:
            os.remove(os.path.join(carpeta, f))
    with open(os.path.join(carpeta, nombre), 'wb') as f:
        f.write(datos)
    print(f"    copia guardada en {carpeta}/{nombre}")
    return f"{BASE_URL}/{HOSTED_FOLDER}/mirror/{urllib.parse.quote(pid)}/{urllib.parse.quote(nombre)}"

def _extraer_de_zip(zip_path, extract_file=None, destino_dir=HOSTED_FOLDER):
    """Extrae el payload válido de un zip priorizando extract_file y validando tamaño, nombre y ELF."""
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        candidatos = [f for f in zip_ref.namelist() if f.lower().endswith(('.elf', '.bin'))]
        elf_in_zip = None
        if extract_file:
            objetivo = os.path.basename(extract_file).lower()
            elf_in_zip = next((f for f in candidatos if os.path.basename(f).lower() == objetivo), None)
        if not elf_in_zip and candidatos:
            elf_in_zip = candidatos[0]
        if not elf_in_zip:
            return None, ""

        info = zip_ref.getinfo(elf_in_zip)
        if info.file_size > MAX_PAYLOAD_BYTES:
            raise ValueError(f"el archivo extraído supera el límite de {MAX_PAYLOAD_BYTES} bytes")

        nuevo_nombre = os.path.basename(elf_in_zip)
        if not nuevo_nombre or nuevo_nombre in (".", ".."):
            raise ValueError(f"nombre de archivo extraído no válido: {elf_in_zip!r}")

        with zip_ref.open(elf_in_zip) as source:
            datos = _leer_con_tope(source, MAX_PAYLOAD_BYTES)
        if not datos:
            raise ValueError("archivo extraído vacío")
        if nuevo_nombre.lower().endswith('.elf') and not datos.startswith(b'\x7fELF'):
            raise ValueError("el archivo extraído no es un ELF válido")

        os.makedirs(destino_dir, exist_ok=True)
        ruta_final = os.path.join(destino_dir, nuevo_nombre)
        tmp_final = ruta_final + ".tmp"
        with open(tmp_final, 'wb') as target:
            target.write(datos)
        os.replace(tmp_final, ruta_final)
        return nuevo_nombre, hashlib.sha256(datos).hexdigest()

def _escribir_json_atomico(ruta, datos, indent=4):
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=indent, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, ruta)

def obtener_datos_api(app, anterior_payloads=None, anterior_iconos=None, firma_fw=None):
    """firma_fw: si se da (bytes), el payload descargado tiene que contenerla; si no, se
    descarta esa versión (se usa para el catálogo de la 14.42)."""
    url = app['api']
    anterior_payloads = anterior_payloads or {}
    anterior_iconos = anterior_iconos or {}
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        token = os.environ.get('GITHUB_TOKEN')
        if token and url.startswith("https://api.github.com/"):
            headers['Authorization'] = f'Bearer {token}'

        latest_tag = None
        if url.startswith("https://api.github.com/"):
            try:
                url_latest = url.rstrip('/') + "/latest"
                req_latest = urllib.request.Request(url_latest, headers=headers)
                with urllib.request.urlopen(req_latest, timeout=20) as res_latest:
                    latest_data = json.loads(_leer_con_tope(res_latest, MAX_JSON_BYTES).decode())
                    latest_tag = latest_data.get("tag_name")
            except urllib.error.HTTPError:
                pass 

        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as response:
            releases = json.loads(_leer_con_tope(response, MAX_JSON_BYTES).decode())
            if not isinstance(releases, list):
                releases = [releases]

            target_release = None
            ejecutables_finales = []

            if latest_tag:
                for r in releases:
                    if r.get("tag_name") == latest_tag:
                        exe = extraer_ejecutables_validos(r)
                        if exe:
                            target_release = r
                            ejecutables_finales = exe
                        break

            # Por defecto se prefieren versiones estables. allow_prerelease lo desactiva
            # para repos que solo publican prerelease (p. ej. LZ4-Game-Compressor): así
            # se cae directamente a la más reciente, sea prerelease o no.
            if not target_release and not app.get('allow_prerelease', False):
                for r in releases:
                    if r.get("prerelease", False):
                        continue
                    exe = extraer_ejecutables_validos(r)
                    if exe:
                        target_release = r
                        ejecutables_finales = exe
                        break

            if not target_release:
                for r in releases:
                    exe = extraer_ejecutables_validos(r)
                    if exe:
                        target_release = r
                        ejecutables_finales = exe
                        break

            if not target_release:
                return None, None, None, None, None, None

            version = target_release.get("tag_name", "Desconocida")
            last_update = target_release.get("published_at", "2026-01-01T")[:10] 
            
            elegido = None
            # asset_name: nombre exacto del fichero. Es estricto: si la release no lo trae,
            # no se coge otro (se mantiene la última versión buena). Para repos que publican
            # varios .elf parecidos, como kstuff-ng (kstuff.elf y kstuff-14xx.elf). Puede ser una
            # lista: se coge el primero de ella que traiga la release.
            nombres_exactos = app.get('asset_name')
            if nombres_exactos:
                if isinstance(nombres_exactos, str):
                    nombres_exactos = [nombres_exactos]
                por_nombre = {exe["nombre"].lower(): exe for exe in reversed(ejecutables_finales)}
                elegido = next((por_nombre[n.lower()] for n in nombres_exactos if n.lower() in por_nombre), None)
                if not elegido:
                    print(f"    AVISO: la release {version} no trae '{' ni '.join(nombres_exactos)}'; no se coge otro fichero")
                    return None, None, None, None, None, None
            # asset_prefix: elige de forma determinista el asset cuyo nombre empieza por
            # este prefijo. Útil cuando hay varios .elf (web-file-mgr trae un helper) o
            # cuando el nombre lleva 'ps4' y aun así queremos ese (ps4mount).
            prefijo = app.get('asset_prefix')
            if prefijo and not elegido:
                pref = prefijo.lower()
                for exe in ejecutables_finales:
                    if exe["nombre"].lower().startswith(pref):
                        elegido = exe
                        break
                if not elegido:
                    print(f"    AVISO: ningún asset empieza por '{prefijo}'; uso la heurística normal")
            # asset_suffix: elige el asset cuyo nombre termina por esto (p. ej. '.elf'
            # cuando el repo también publica un .zip de código como ps5-patchdl).
            sufijo = app.get('asset_suffix')
            if sufijo and not elegido:
                suf = sufijo.lower()
                for exe in ejecutables_finales:
                    if exe["nombre"].lower().endswith(suf):
                        elegido = exe
                        break
                if not elegido:
                    print(f"    AVISO: ningún asset termina por '{sufijo}'; uso la heurística normal")
            if not elegido:
                for exe in ejecutables_finales:
                    if "ps5" in exe["nombre"].lower():
                        elegido = exe
                        break
            if not elegido:
                for exe in ejecutables_finales:
                    if "ps4" not in exe["nombre"].lower():
                        elegido = exe
                        break
            if not elegido:
                elegido = ejecutables_finales[0]

            nombre_archivo = elegido["nombre"]
            url_descarga = elegido["url"]
            checksum = ""

            # Caché por versión: evita descargar binarios ni consultar árbol/README/iconos
            # cuando no ha cambiado la release ni el archivo (excluye .zip y mirror).
            prev = anterior_payloads.get(slug(app['id']))
            if (
                prev
                and not nombre_archivo.lower().endswith('.zip')
                and not app.get('mirror')
                and not app.get('sin_cache')
                and prev.get("version") == version
                and prev.get("filename") == nombre_archivo
                and prev.get("source_direct") == url_descarga
                and prev.get("checksum")
                and prev.get("icon_key") in anterior_iconos
            ):
                print("    (sin cambios: se reutilizan checksum e icono en caché)")
                return version, nombre_archivo, url_descarga, last_update, prev["checksum"], None

            if not url_descarga.startswith("https://"):
                print(f"    AVISO: URL de descarga rechazada (no es https://): {url_descarga}")
                return version, nombre_archivo, url_descarga, last_update, "", []

            if nombre_archivo.lower().endswith('.zip'):
                try:
                    with tempfile.TemporaryDirectory() as tmpdir:
                        zip_path = os.path.join(tmpdir, "payload.zip")
                        req_zip = urllib.request.Request(url_descarga, headers={'User-Agent': 'Mozilla/5.0'})
                        with urllib.request.urlopen(req_zip, timeout=20) as resp_zip:
                            zip_bytes = _leer_con_tope(resp_zip, MAX_PAYLOAD_BYTES)
                        with open(zip_path, 'wb') as out_file:
                            out_file.write(zip_bytes)

                        destino = app.get("extract_dir", HOSTED_FOLDER)
                        nuevo_nombre, checksum = _extraer_de_zip(zip_path, extract_file=app.get("extract_file"),
                                                                 destino_dir=destino)
                        if nuevo_nombre:
                            if firma_fw:
                                with open(os.path.join(destino, nuevo_nombre), "rb") as f_ext:
                                    valido = firma_fw in f_ext.read()
                                if not valido:
                                    os.remove(os.path.join(destino, nuevo_nombre))
                                    print(f"    DESCARTADO: {nuevo_nombre} ({version}) no trae soporte del firmware pedido")
                                    return None, None, None, None, None, None
                            nombre_archivo = nuevo_nombre
                            ruta_web = "/".join(urllib.parse.quote(p) for p in destino.split("/") + [nuevo_nombre])
                            url_descarga = f"{BASE_URL}/{ruta_web}"
                except Exception as e:
                    print(f"    error procesando zip: {e}")
                    checksum = ""
            else:
                datos = None
                for intento in range(3):
                    try:
                        req_file = urllib.request.Request(url_descarga, headers={'User-Agent': 'Mozilla/5.0'})
                        with urllib.request.urlopen(req_file, timeout=60) as r_file:
                            datos = _leer_con_tope(r_file, MAX_PAYLOAD_BYTES)
                        if nombre_archivo.lower().endswith('.elf') and not datos.startswith(b'\x7fELF'):
                            raise ValueError("lo descargado no es un ELF (¿página anti-robots?)")
                        if not datos:
                            raise ValueError("descarga vacía")
                        break
                    except Exception as e:
                        datos = None
                        print(f"    descarga fallida (intento {intento + 1}/3): {e}")
                        if intento < 2:
                            time.sleep(5 * (intento + 1))
                if datos and firma_fw and firma_fw not in datos:
                    print(f"    DESCARTADO: {nombre_archivo} ({version}) no trae soporte del firmware pedido")
                    return None, None, None, None, None, None
                if datos:
                    checksum = hashlib.sha256(datos).hexdigest()
                    if app.get('mirror'):
                        url_descarga = guardar_copia(app, nombre_archivo, datos)

            icono_urls = candidatos_icono(app, headers, target_release)
            return version, nombre_archivo, url_descarga, last_update, checksum, icono_urls
    except Exception:
        return None, None, None, None, None, None

def main():
    # Catálogo principal (todos los firmwares que cubre cada payload)
    generar_catalogo(APPS, HOSTED_PAYLOADS, "payloads.json", "icons.json", NOMBRE_REPO)
    # payloads_v2.json ya no se usa: si queda alguno viejo, se borra
    if os.path.exists("payloads_v2.json"):
        os.remove("payloads_v2.json")
    # Catálogo aparte para 14.00–14.42 (no toca el principal)
    # Si este fallara por lo que sea, el principal ya está escrito y se sube igual.
    print("\n=== Catálogo 14.42 ===")
    try:
        generar_catalogo(APPS_1442, [], "payloads_14.42.json", "icons_14.42.json",
                         f"{NOMBRE_REPO} (14.00–14.42)", firma_fw=FIRMA_FW_1442)
    except Exception as e:
        print(f"ERROR generando el catálogo 14.42 (el principal no se ve afectado): {e}")

def generar_catalogo(apps, hosted_payloads, salida_json, salida_iconos, nombre_repo, firma_fw=None):
    repo_data = []
    icons_catalog = {}

    # Catálogo anterior: si un payload no se puede descargar/verificar (o su repositorio no
    # responde), se mantiene su última versión verificada en vez de publicar una entrada rota.
    anterior_payloads, anterior_iconos = {}, {}
    try:
        with open(salida_json, encoding="utf-8") as f:
            anterior_payloads = {p["id"]: p for p in json.load(f).get("payloads", [])}
        with open(salida_iconos, encoding="utf-8") as f:
            anterior_iconos = json.load(f).get("icons", {})
    except (FileNotFoundError, json.JSONDecodeError, AttributeError):
        pass

    def reutilizar_anterior(pid, motivo):
        prev = anterior_payloads.get(pid)
        if not prev or not prev.get("checksum"):
            return False
        prev = dict(prev)
        if prev.get("icon_key") in anterior_iconos:
            icons_catalog[prev["icon_key"]] = anterior_iconos[prev["icon_key"]]
        else:
            prev.pop("icon_key", None)
        repo_data.append(prev)
        print(f" -> AVISO: {motivo}; se mantiene la última versión verificada ({prev.get('version')}).")
        return True

    for app in apps:
        print(f"Procesando {app['id']}...")
        pid = slug(app['id'])
        if firma_fw:
            resultado = obtener_datos_api(app, anterior_payloads, anterior_iconos, firma_fw=firma_fw)
        else:
            resultado = obtener_datos_api(app, anterior_payloads, anterior_iconos)
        version, nombre_archivo, url_descarga, last_update, checksum, icono_urls = resultado

        if version and url_descarga and not checksum and \
                reutilizar_anterior(pid, f"no se pudo descargar {nombre_archivo} para verificarlo"):
            continue
        if version and url_descarga:
            payload = {
                "id": pid,
                "name": app.get('name', app['id']),
                "filename": nombre_archivo,
                "url": url_descarga,
                "source": app['source'],
                "source_direct": url_descarga,
                "author": app.get('author', ''),
                "description": app.get('description', ''),
                "last_update": last_update,
                "version": version,
                "category": app.get('category', 'Utilidades y Herramientas'),
                "checksum": checksum,
            }

            icono = ""
            if icono_urls is None:
                # Reutilización directa de la caché por versión (sin red ni Pillow)
                prev = anterior_payloads.get(pid)
                clave_prev = prev.get("icon_key") if prev else None
                if clave_prev and clave_prev in anterior_iconos:
                    icons_catalog[clave_prev] = anterior_iconos[clave_prev]
                    payload["icon_key"] = clave_prev
                    icono = anterior_iconos[clave_prev]
            else:
                # Icono sacado del propio repositorio del payload; si no hay, el avatar de siempre.
                # Si todo falla, no se pone icon_key y el Payload Manager genera el suyo.
                for cand, cuadrado in icono_urls:
                    if not cand:
                        continue
                    try:
                        icono = convertir_icono_a_data_uri(cand, exigir_cuadrado=cuadrado)
                        print(f"    icono: {cand}")
                        break
                    except Exception as e:
                        print(f"    icono descartado ({cand}): {e}")
                if icono:
                    clave = hashlib.sha256(icono.encode()).hexdigest()
                    icons_catalog[clave] = icono
                    payload["icon_key"] = clave

            if nombre_archivo.lower().endswith('.zip') and 'extract_file' in app:
                payload["extract_file"] = app['extract_file']

            repo_data.append(payload)
            print(f" -> OK: {version} ({nombre_archivo}) {'con icono' if icono else 'SIN ICONO'}")
        elif not reutilizar_anterior(pid, "no se pudo consultar su repositorio"):
            print(f" -> ERROR: No se encontró versión válida.")

    # Payloads alojados en hosted/<folder>/: se detectan solos. Al final, debajo de todos.
    for hp in hosted_payloads:
        print(f"Procesando {hp['id']} (hosted)...")
        info = escanear_payload_hosted(hp)
        if not info:
            print(f" -> ERROR: no hay .elf/.bin en hosted/{hp['folder']}/, se omite.")
            continue
        nombre, version, ruta_local, icono_local = info
        with open(ruta_local, "rb") as f_elf:
            checksum = hashlib.sha256(f_elf.read()).hexdigest()
        url = f"{BASE_URL}/{HOSTED_FOLDER}/{urllib.parse.quote(hp['folder'])}/{urllib.parse.quote(nombre)}"

        icono = ""
        if icono_local:
            try:
                icono = convertir_icono_a_data_uri(icono_local)
                print(f"    icono: {icono_local}")
            except Exception as e:
                print(f"    icono descartado ({icono_local}): {e}")

        payload = {
            "id": slug(hp["id"]),
            "name": hp.get("name", hp["id"]),
            "filename": nombre,
            "url": url,
            "source": hp.get("source", BASE_URL),
            "source_direct": url,
            "author": hp.get("author", ""),
            "description": hp.get("description", ""),
            "last_update": _fecha_fichero(ruta_local),
            "version": version,
            "category": hp.get("category", "Utilidades y Herramientas"),
            "checksum": checksum,
        }
        if icono:
            clave = hashlib.sha256(icono.encode()).hexdigest()
            icons_catalog[clave] = icono
            payload["icon_key"] = clave

        repo_data.append(payload)
        print(f" -> OK: {version} ({nombre}) {'con icono' if icono else 'SIN ICONO'}")

    catalogo = {
        "name": nombre_repo,
        "icons_url": salida_iconos,
        "last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "payloads": repo_data,
    }
    # Si los payloads no han cambiado respecto al catálogo anterior, se conserva su
    # 'last_updated'. Así el fichero no cambia en cada ejecución y no se genera un commit
    # (ni un push) si no hay novedades reales.
    try:
        with open(salida_json, encoding="utf-8") as f:
            anterior = json.load(f)
        if anterior.get("payloads") == repo_data:
            catalogo["last_updated"] = anterior.get("last_updated", catalogo["last_updated"])
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    _escribir_json_atomico(salida_json, catalogo, indent=4)

    # Iconos con la forma {"icons": {clave: data URI}} que exige el Payload Manager
    _escribir_json_atomico(salida_iconos, {"icons": icons_catalog}, indent=1)

    sin_icono = [p["name"] for p in repo_data if "icon_key" not in p]
    print(f"\nGenerados {salida_json} y {salida_iconos} ({len(icons_catalog)} iconos).")
    if sin_icono:
        print(f"AVISO: {len(sin_icono)} payloads sin icono: {', '.join(sin_icono)}")

if __name__ == "__main__":
    main()
