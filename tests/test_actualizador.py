import builtins
import hashlib
import io
import json
import os
import tempfile
import unittest
import urllib.error
import zipfile
from unittest import mock

import actualizador as act


class _FakeResp:
    def __init__(self, data, content_type="application/json"):
        self._buf = io.BytesIO(data if isinstance(data, bytes) else data.encode("utf-8"))
        self.headers = {"Content-Type": content_type}

    def read(self, n=-1):
        return self._buf.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class TestUtilidades(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(act.slug("ShadowMountPlus"), "shadowmountplus")
        self.assertEqual(act.slug("PS5-AutoupdaterPM"), "ps5-autoupdaterpm")
        self.assertEqual(act.slug("  mi..payload_v1.0! "), "mi.-payload_v1.0")
        self.assertEqual(act.slug("LZ4 / Game Compressor"), "lz4-game-compressor")

    def test_version_desde_nombre(self):
        self.assertEqual(act._version_desde_nombre("kstuff1.13-fpkg-dr-test8-rest.elf"), "1.13-fpkg-dr-test8-rest")
        self.assertEqual(act._version_desde_nombre("payload_v2.0.1.bin"), "2.0.1")
        self.assertEqual(act._version_desde_nombre("sin_version.elf"), "sin_version")

    def test_orden_natural(self):
        nombres = ["kstuff-test10.elf", "kstuff-test2.elf", "kstuff-test9.elf", "kstuff-test1.elf"]
        self.assertEqual(
            sorted(nombres, key=act._orden_natural),
            ["kstuff-test1.elf", "kstuff-test2.elf", "kstuff-test9.elf", "kstuff-test10.elf"],
        )

    def test_extraer_ejecutables_validos(self):
        self.assertEqual(act.extraer_ejecutables_validos({"draft": True, "tag_name": "v1.0", "assets": []}), [])
        self.assertEqual(
            act.extraer_ejecutables_validos({
                "tag_name": "v1.0-alpha1",
                "assets": [{"name": "app.elf", "browser_download_url": "https://example.com/app.elf"}],
            }),
            [],
        )
        release = {
            "draft": False,
            "tag_name": "v1.2.3",
            "assets": [
                {"name": "app.elf", "browser_download_url": "https://example.com/app.elf"},
                {"name": "app.bin", "browser_download_url": "https://example.com/app.bin"},
                {"name": "app.zip", "browser_download_url": "https://example.com/app.zip"},
                {"name": "install_me.elf", "browser_download_url": "https://example.com/install_me.elf"},
                {"name": "installer_ps5.elf", "browser_download_url": "https://example.com/installer_ps5.elf"},
                {"name": "readme.txt", "browser_download_url": "https://example.com/readme.txt"},
            ],
        }
        nombres = [e["nombre"] for e in act.extraer_ejecutables_validos(release)]
        self.assertEqual(nombres, ["app.elf", "app.bin", "app.zip", "installer_ps5.elf"])

    def test_iconos_del_arbol(self):
        rutas = [
            "README.md",
            "sub/assets/icon0.png",
            "extra/icon.png",
            "assets/screenshot_icon.png",
            "assets/badge_logo.svg",
            "assets/icon0.png",
            "icon0.png",
            "img/my_logo.png",
            "logo.png",
        ]
        self.assertEqual(
            act.iconos_del_arbol(rutas),
            ["icon0.png", "assets/icon0.png", "logo.png", "img/my_logo.png"],
        )


class TestSeguridadYLimites(unittest.TestCase):
    def test_api_json_limite_10mb(self):
        with mock.patch("urllib.request.urlopen", return_value=_FakeResp(b"x" * (act.MAX_JSON_BYTES + 1))):
            with self.assertRaises(ValueError):
                act._api_json("https://api.github.com/repos/u/r", {})

    def test_leer_limite_10mb(self):
        with mock.patch("urllib.request.urlopen", return_value=_FakeResp(b"x" * (act.MAX_JSON_BYTES + 1))):
            with self.assertRaises(ValueError):
                act._leer("https://example.com/grande.png")
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp.write(b"x" * (act.MAX_JSON_BYTES + 1))
            ruta = tmp.name
        try:
            with self.assertRaises(ValueError):
                act._leer(ruta)
        finally:
            os.remove(ruta)

    def test_pillow_sin_autoinstalacion(self):
        real_import = builtins.__import__

        def fake_import(name, *args, **kwargs):
            if name == "PIL":
                raise ImportError("no PIL")
            return real_import(name, *args, **kwargs)

        with mock.patch("builtins.__import__", side_effect=fake_import), \
                mock.patch("subprocess.check_call") as m_sub:
            with self.assertRaises(ImportError):
                act._pillow()
            m_sub.assert_not_called()

    def test_escribir_json_atomico(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ruta = os.path.join(tmpdir, "payloads.json")
            act._escribir_json_atomico(ruta, {"ok": True, "texto": "ñ"})
            self.assertFalse(os.path.exists(ruta + ".tmp"))
            with open(ruta, encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"ok": True, "texto": "ñ"})

    def test_token_no_se_envia_fuera_de_api_github(self):
        enviadas = []

        def fake_urlopen(req, timeout=None):
            enviadas.append((req.full_url, req.get_header("Authorization"), timeout))
            return _FakeResp(json.dumps([]))

        app = {
            "id": "demo",
            "api": "https://git.etawen.dev/api/v1/repos/u/demo/releases",
            "source": "https://git.etawen.dev/u/demo/releases",
        }
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "secreto-123"}), \
                mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            act.obtener_datos_api(app)

        self.assertEqual(len(enviadas), 1)
        self.assertIsNone(enviadas[0][1])
        self.assertEqual(enviadas[0][2], 20)

    def test_token_si_se_envia_a_api_github_con_timeouts(self):
        llamadas = []

        def fake_urlopen(req, timeout=None):
            llamadas.append((req.full_url, req.get_header("Authorization"), timeout))
            if req.full_url.endswith("/latest"):
                raise urllib.error.HTTPError(req.full_url, 404, "not found", {}, io.BytesIO(b""))
            return _FakeResp(json.dumps([]))

        app = {
            "id": "demo",
            "api": "https://api.github.com/repos/u/demo/releases",
            "source": "https://github.com/u/demo/releases",
        }
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok-gh"}), \
                mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            act.obtener_datos_api(app)

        self.assertEqual(len(llamadas), 2)
        for _url, auth, timeout in llamadas:
            self.assertEqual(auth, "Bearer tok-gh")
            self.assertEqual(timeout, 20)

    def test_rechaza_url_descarga_no_https(self):
        releases = [{
            "tag_name": "v1.0",
            "published_at": "2026-12-01T00:00:00Z",
            "assets": [{"name": "demo.elf", "browser_download_url": "http://example.com/demo.elf"}],
        }]
        app = {
            "id": "demo",
            "api": "https://api.github.com/repos/u/demo/releases",
            "source": "https://github.com/u/demo/releases",
        }
        solicitadas = []

        def fake_urlopen(req, timeout=None):
            solicitadas.append(req.full_url)
            if req.full_url.endswith("/latest"):
                raise urllib.error.HTTPError(req.full_url, 404, "not found", {}, io.BytesIO(b""))
            return _FakeResp(json.dumps(releases))

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            v, nombre, url, _fecha, checksum, iconos = act.obtener_datos_api(app)

        self.assertEqual(v, "v1.0")
        self.assertEqual(nombre, "demo.elf")
        self.assertEqual(url, "http://example.com/demo.elf")
        self.assertEqual(checksum, "")
        self.assertEqual(iconos, [])
        self.assertFalse(any(u.startswith("http://") for u in solicitadas))

    def test_descarga_directa_valida_elf_y_limite(self):
        releases = [{
            "tag_name": "v1.0",
            "published_at": "2026-12-01T00:00:00Z",
            "assets": [{"name": "demo.elf", "browser_download_url": "https://example.com/demo.elf"}],
        }]
        app = {
            "id": "demo",
            "api": "https://api.github.com/repos/u/demo/releases",
            "source": "https://github.com/u/demo/releases",
        }

        def fake_urlopen_malo(req, timeout=None):
            if req.full_url.endswith("/latest"):
                raise urllib.error.HTTPError(req.full_url, 404, "not found", {}, io.BytesIO(b""))
            if req.full_url == app["api"]:
                return _FakeResp(json.dumps(releases))
            return _FakeResp(b"<html>no elf</html>")

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen_malo), \
                mock.patch("time.sleep"), \
                mock.patch.object(act, "candidatos_icono", return_value=[]):
            _v, _n, _u, _f, checksum, _ic = act.obtener_datos_api(app)
        self.assertEqual(checksum, "")

        def fake_urlopen_grande(req, timeout=None):
            if req.full_url.endswith("/latest"):
                raise urllib.error.HTTPError(req.full_url, 404, "not found", {}, io.BytesIO(b""))
            if req.full_url == app["api"]:
                return _FakeResp(json.dumps(releases))
            return _FakeResp(b"\x7fELF" + b"0" * act.MAX_PAYLOAD_BYTES)

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen_grande), \
                mock.patch("time.sleep"), \
                mock.patch.object(act, "candidatos_icono", return_value=[]):
            _v, _n, _u, _f, checksum, _ic = act.obtener_datos_api(app)
        self.assertEqual(checksum, "")


class TestCacheYZip(unittest.TestCase):
    def test_cache_por_version_evita_descarga_e_iconos(self):
        releases = [{
            "tag_name": "v2.0",
            "published_at": "2026-12-10T00:00:00Z",
            "assets": [{"name": "demo.elf", "browser_download_url": "https://example.com/demo.elf"}],
        }]
        app = {
            "id": "Demo-App",
            "api": "https://api.github.com/repos/u/demo/releases",
            "source": "https://github.com/u/demo/releases",
        }
        prev_payloads = {
            "demo-app": {
                "id": "demo-app",
                "version": "v2.0",
                "filename": "demo.elf",
                "source_direct": "https://example.com/demo.elf",
                "checksum": "abc123",
                "icon_key": "ic1",
            }
        }
        prev_iconos = {"ic1": "data:image/png;base64,AAAA"}

        llamadas = []

        def fake_urlopen(req, timeout=None):
            llamadas.append(req.full_url)
            if req.full_url.endswith("/latest"):
                return _FakeResp(json.dumps({"tag_name": "v2.0"}))
            if req.full_url == app["api"]:
                return _FakeResp(json.dumps(releases))
            raise AssertionError(f"Descarga inesperada: {req.full_url}")

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen), \
                mock.patch.object(act, "candidatos_icono", side_effect=AssertionError("No debe consultar iconos")):
            res = act.obtener_datos_api(app, prev_payloads, prev_iconos)

        self.assertEqual(res, ("v2.0", "demo.elf", "https://example.com/demo.elf", "2026-12-10", "abc123", None))
        self.assertEqual(len(llamadas), 2)

    def test_cache_no_se_usa_para_mirror(self):
        releases = [{
            "tag_name": "v2.0",
            "published_at": "2026-12-10T00:00:00Z",
            "assets": [{"name": "demo.elf", "browser_download_url": "https://example.com/demo.elf"}],
        }]
        app = {
            "id": "Demo-App",
            "api": "https://api.github.com/repos/u/demo/releases",
            "source": "https://github.com/u/demo/releases",
            "mirror": True,
        }
        prev_payloads = {
            "demo-app": {
                "id": "demo-app",
                "version": "v2.0",
                "filename": "demo.elf",
                "source_direct": "https://example.com/demo.elf",
                "checksum": "abc123",
                "icon_key": "ic1",
            }
        }
        prev_iconos = {"ic1": "data:image/png;base64,AAAA"}
        elf = b"\x7fELFdemo"

        def fake_urlopen(req, timeout=None):
            if req.full_url.endswith("/latest"):
                return _FakeResp(json.dumps({"tag_name": "v2.0"}))
            if req.full_url == app["api"]:
                return _FakeResp(json.dumps(releases))
            return _FakeResp(elf)

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen), \
                mock.patch.object(act, "guardar_copia", return_value="https://mirror/demo.elf") as m_mirror, \
                mock.patch.object(act, "candidatos_icono", return_value=[]) as m_ic:
            v, _n, url, _f, checksum, iconos = act.obtener_datos_api(app, prev_payloads, prev_iconos)

        self.assertEqual(v, "v2.0")
        self.assertEqual(url, "https://mirror/demo.elf")
        self.assertEqual(checksum, hashlib.sha256(elf).hexdigest())
        self.assertEqual(iconos, [])
        m_mirror.assert_called_once()
        m_ic.assert_called_once()

    def test_extraer_de_zip_prioriza_extract_file_y_valida_elf(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            zip_path = os.path.join(tmpdir, "pkg.zip")
            dest = os.path.join(tmpdir, "hosted")
            elf_main = b"\x7fELFprincipal"
            elf_otro = b"\x7fELFotro"
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.writestr("sub/otro.elf", elf_otro)
                zf.writestr("sub/ShadowMountPlus.elf", elf_main)

            nombre, checksum = act._extraer_de_zip(zip_path, extract_file="shadowmountplus.elf", destino_dir=dest)
            self.assertEqual(nombre, "ShadowMountPlus.elf")
            self.assertEqual(checksum, hashlib.sha256(elf_main).hexdigest())
            self.assertTrue(os.path.isfile(os.path.join(dest, "ShadowMountPlus.elf")))

            # Fallback al primer .elf/.bin si no se indica extract_file
            dest2 = os.path.join(tmpdir, "hosted2")
            nombre2, _ = act._extraer_de_zip(zip_path, destino_dir=dest2)
            self.assertEqual(nombre2, "otro.elf")

    def test_extraer_de_zip_rechaza_no_elf_y_limite(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            zip_bad = os.path.join(tmpdir, "bad.zip")
            with zipfile.ZipFile(zip_bad, "w") as zf:
                zf.writestr("malo.elf", b"no es un elf")
            with self.assertRaises(ValueError):
                act._extraer_de_zip(zip_bad, destino_dir=os.path.join(tmpdir, "out"))

            zip_big = os.path.join(tmpdir, "big.zip")
            with zipfile.ZipFile(zip_big, "w") as zf:
                zf.writestr("grande.elf", b"\x7fELF123456")
            with mock.patch.object(act, "MAX_PAYLOAD_BYTES", 5):
                with self.assertRaises(ValueError):
                    act._extraer_de_zip(zip_big, destino_dir=os.path.join(tmpdir, "out2"))

            zip_bin_empty = os.path.join(tmpdir, "empty.zip")
            with zipfile.ZipFile(zip_bin_empty, "w") as zf:
                zf.writestr("vacio.bin", b"")
            with self.assertRaises(ValueError):
                act._extraer_de_zip(zip_bin_empty, destino_dir=os.path.join(tmpdir, "out3"))

    def test_obtener_datos_api_zip_usa_timeout_y_tempdir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cwd = os.getcwd()
            os.chdir(tmpdir)
            try:
                buf = io.BytesIO()
                elf = b"\x7fELFzipok"
                with zipfile.ZipFile(buf, "w") as zf:
                    zf.writestr("extra.elf", b"\x7fELFextra")
                    zf.writestr("dir/ShadowMountPlus.elf", elf)
                zip_bytes = buf.getvalue()

                releases = [{
                    "tag_name": "v3.0",
                    "published_at": "2026-12-20T00:00:00Z",
                    "assets": [{"name": "release.zip", "browser_download_url": "https://example.com/release.zip"}],
                }]
                app = {
                    "id": "ShadowMountPlus",
                    "api": "https://api.github.com/repos/u/sm/releases",
                    "source": "https://github.com/u/sm/releases",
                    "extract_file": "shadowmountplus.elf",
                }
                timeouts = []

                def fake_urlopen(req, timeout=None):
                    timeouts.append((req.full_url, timeout))
                    if req.full_url.endswith("/latest"):
                        return _FakeResp(json.dumps({"tag_name": "v3.0"}))
                    if req.full_url == app["api"]:
                        return _FakeResp(json.dumps(releases))
                    return _FakeResp(zip_bytes, content_type="application/zip")

                with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen), \
                        mock.patch.object(act, "candidatos_icono", return_value=[]):
                    v, nombre, url, fecha, checksum, iconos = act.obtener_datos_api(app)

                self.assertEqual(v, "v3.0")
                self.assertEqual(nombre, "ShadowMountPlus.elf")
                self.assertEqual(url, f"{act.BASE_URL}/{act.HOSTED_FOLDER}/ShadowMountPlus.elf")
                self.assertEqual(fecha, "2026-12-20")
                self.assertEqual(checksum, hashlib.sha256(elf).hexdigest())
                self.assertEqual(iconos, [])
                self.assertFalse(os.path.exists("temp.zip"))
                self.assertTrue(os.path.isfile(os.path.join(act.HOSTED_FOLDER, "ShadowMountPlus.elf")))
                self.assertEqual(timeouts[-1], ("https://example.com/release.zip", 20))
            finally:
                os.chdir(cwd)

    def test_main_reutiliza_icon_key_en_cache_sin_pillow(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cwd = os.getcwd()
            os.chdir(tmpdir)
            try:
                app = {
                    "id": "demo",
                    "author": "u",
                    "api": "https://api.github.com/repos/u/demo/releases",
                    "source": "https://github.com/u/demo/releases",
                    "category": "Utilidades y Herramientas",
                    "description": "Demo",
                }
                prev_payload = {
                    "id": "demo",
                    "name": "demo",
                    "filename": "demo.elf",
                    "url": "https://example.com/demo.elf",
                    "source": app["source"],
                    "source_direct": "https://example.com/demo.elf",
                    "author": "u",
                    "description": "Demo",
                    "last_update": "2026-12-10",
                    "version": "v1.0",
                    "category": "Utilidades y Herramientas",
                    "checksum": "abc123",
                    "icon_key": "clave-icono",
                }
                with open("payloads.json", "w", encoding="utf-8") as f:
                    json.dump({"name": "X", "last_updated": "2026-12-10 00:00:00", "payloads": [prev_payload]}, f)
                with open("icons.json", "w", encoding="utf-8") as f:
                    json.dump({"icons": {"clave-icono": "data:image/png;base64,AAAA"}}, f)

                with mock.patch.object(act, "APPS", [app]), \
                        mock.patch.object(act, "HOSTED_PAYLOADS", []), \
                        mock.patch.object(
                            act,
                            "obtener_datos_api",
                            return_value=("v1.0", "demo.elf", "https://example.com/demo.elf", "2026-12-10", "abc123", None),
                        ), \
                        mock.patch.object(act, "convertir_icono_a_data_uri", side_effect=AssertionError("No debe usar Pillow")):
                    act.main()

                with open("payloads.json", encoding="utf-8") as f:
                    salida = json.load(f)
                with open("icons.json", encoding="utf-8") as f:
                    iconos = json.load(f)
                self.assertEqual(salida["payloads"][0]["icon_key"], "clave-icono")
                self.assertEqual(iconos["icons"], {"clave-icono": "data:image/png;base64,AAAA"})
                self.assertEqual(salida["last_updated"], "2026-12-10 00:00:00")
            finally:
                os.chdir(cwd)


class TestCatalogo1442(unittest.TestCase):
    def _app(self):
        return {
            "id": "demo-14",
            "name": "Demo 14.xx",
            "author": "u",
            "api": "https://api.github.com/repos/u/demo/releases",
            "source": "https://github.com/u/demo/releases",
        }

    def _urlopen(self, elf_bytes):
        release = [{
            "tag_name": "v2.0", "draft": False, "prerelease": False,
            "published_at": "2026-12-25T00:00:00Z",
            "assets": [{"name": "demo.elf", "browser_download_url": "https://github.com/u/demo/releases/download/v2.0/demo.elf"}],
        }]

        def fake(req, timeout=None):
            url = req.full_url
            if url.endswith("/latest"):
                return _FakeResp(json.dumps(release[0]))
            if url.endswith("/releases"):
                return _FakeResp(json.dumps(release))
            return _FakeResp(elf_bytes, "application/octet-stream")
        return fake

    def test_descarta_payload_sin_firma_1442(self):
        elf = b"\x7fELF" + b"\x00" * 64 + bytes.fromhex("00002314")  # solo hasta 14.23
        with mock.patch("urllib.request.urlopen", side_effect=self._urlopen(elf)), \
                mock.patch.object(act, "candidatos_icono", return_value=[]):
            res = act.obtener_datos_api(self._app(), firma_fw=act.FIRMA_FW_1442)
        self.assertEqual(res, (None, None, None, None, None, None))

    def test_acepta_payload_con_firma_1442(self):
        elf = b"\x7fELF" + b"\x00" * 64 + act.FIRMA_FW_1442
        with mock.patch("urllib.request.urlopen", side_effect=self._urlopen(elf)), \
                mock.patch.object(act, "candidatos_icono", return_value=[]):
            v, nombre, _u, _f, checksum, _ic = act.obtener_datos_api(self._app(), firma_fw=act.FIRMA_FW_1442)
        self.assertEqual((v, nombre), ("v2.0", "demo.elf"))
        self.assertEqual(checksum, hashlib.sha256(elf).hexdigest())

    def test_sin_firma_no_se_comprueba(self):
        elf = b"\x7fELF" + b"\x00" * 64
        with mock.patch("urllib.request.urlopen", side_effect=self._urlopen(elf)), \
                mock.patch.object(act, "candidatos_icono", return_value=[]):
            v, _n, _u, _f, checksum, _ic = act.obtener_datos_api(self._app())
        self.assertEqual(v, "v2.0")
        self.assertTrue(checksum)

    def test_generar_catalogo_aparte_usa_name_y_su_icons(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cwd = os.getcwd()
            os.chdir(tmpdir)
            try:
                with open("payloads.json", "w", encoding="utf-8") as f:
                    f.write('{"intacto": true}')
                with mock.patch.object(
                    act, "obtener_datos_api",
                    return_value=("v2.0", "demo.elf", "https://example.com/demo.elf", "2026-12-25", "abc", []),
                ) as m:
                    act.generar_catalogo([self._app()], [], "payloads_14.42.json", "icons_14.42.json",
                                         "Repo 14.42", firma_fw=act.FIRMA_FW_1442)
                self.assertEqual(m.call_args.kwargs.get("firma_fw"), act.FIRMA_FW_1442)
                with open("payloads_14.42.json", encoding="utf-8") as f:
                    salida = json.load(f)
                self.assertEqual(salida["icons_url"], "icons_14.42.json")
                self.assertEqual(salida["name"], "Repo 14.42")
                self.assertEqual(salida["payloads"][0]["id"], "demo-14")
                self.assertEqual(salida["payloads"][0]["name"], "Demo 14.xx")
                self.assertTrue(os.path.exists("icons_14.42.json"))
                with open("payloads.json", encoding="utf-8") as f:
                    self.assertEqual(f.read(), '{"intacto": true}')
            finally:
                os.chdir(cwd)

    def test_asset_name_exacto_y_estricto(self):
        assets = ["kstuff-14xx.elf", "kstuff-14xx.elf.sha256", "kstuff.elf", "kstuff.elf.sha256"]
        release = [{"tag_name": "v1.06", "draft": False, "prerelease": False,
                    "published_at": "2026-12-26T00:00:00Z",
                    "assets": [{"name": a, "browser_download_url": "https://github.com/E/k/releases/download/v1.06/" + a}
                               for a in assets]}]
        elf = b"\x7fELF" + b"\x00" * 64

        def fake(req, timeout=None):
            url = req.full_url
            if url.endswith("/latest"):
                return _FakeResp(json.dumps(release[0]))
            if url.endswith("/releases"):
                return _FakeResp(json.dumps(release))
            return _FakeResp(elf, "application/octet-stream")

        app = dict(self._app(), api="https://api.github.com/repos/E/k/releases")
        with mock.patch("urllib.request.urlopen", side_effect=fake), \
                mock.patch.object(act, "candidatos_icono", return_value=[]):
            for nombre in ("kstuff.elf", "kstuff-14xx.elf"):
                res = act.obtener_datos_api(dict(app, asset_name=nombre))
                self.assertEqual(res[1], nombre)
            res = act.obtener_datos_api(dict(app, asset_name="no-existe.elf"))
            self.assertEqual(res, (None, None, None, None, None, None))
            # Con una lista, el primero de ella que traiga la release, sea cual sea el orden en que vengan
            lista = {a["id"]: a for a in act.APPS_1442}["kstuff-ng-14xx"]["asset_name"]
            self.assertEqual(act.obtener_datos_api(dict(app, asset_name=lista))[1], "kstuff-14xx.elf")
            # v1.07: un solo fichero para todos los firmwares
            release[0].update(tag_name="v1.07", assets=release[0]["assets"][2:])
            self.assertEqual(act.obtener_datos_api(dict(app, asset_name=lista))[:2], ("v1.07", "kstuff.elf"))
            # ...pero en el catálogo de 14.42 solo entra si de verdad trae la 14.42
            firma = act.FIRMA_FW_1442
            self.assertIsNone(act.obtener_datos_api(dict(app, asset_name=lista), firma_fw=firma)[0])
            elf += firma
            self.assertEqual(act.obtener_datos_api(dict(app, asset_name=lista), firma_fw=firma)[0], "v1.07")
        kstuff = {a["id"]: a for a in act.APPS}["kstuff-ng"]
        self.assertEqual(kstuff["asset_name"], "kstuff.elf")

    def test_pegasus_fuera_y_ids_1442_unicos(self):
        self.assertNotIn("pegasus-dl", [a["id"] for a in act.APPS])
        ids = [act.slug(a["id"]) for a in act.APPS_1442]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(a["api"].startswith("https://api.github.com/repos/") for a in act.APPS_1442))


if __name__ == "__main__":
    unittest.main()
