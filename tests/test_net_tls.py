# test_net_tls.py — NC1 (v0.20.4): secure connections, offline against local fixture servers   ### NEW v0.20.4 NC1 ###
# Cases 1–15 of the plan (NC1 section, part 8) + the guard scan. Fixtures: tls_fixtures\ (test-only certificates).
import ast
import http.server
import logging
import os
import socket
import ssl
import sys
import threading
import urllib.error
import urllib.request

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import net_tls  # noqa: E402

FIX = os.path.join(HERE, "tls_fixtures")


def F(name):
    return os.path.join(FIX, name)


def pem(name):
    return open(F(name + ".pem"), encoding="ascii").read()


# ── fixture servers ──────────────────────────────────────────────────────────────────────────────────────────────
class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.requests.append(self.path)
        body = b"ok"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class _Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass


def _serve(tmp_path, leaf, chain=()):
    """An HTTPS server on 127.0.0.1 presenting *leaf* (+ *chain*); returns (server, port)."""
    cert = tmp_path / f"srv_{leaf}_{'_'.join(chain)}.pem"
    cert.write_text(pem(leaf) + "".join(pem(c) for c in chain), encoding="ascii")
    sctx = net_tls._SSLContext(ssl.PROTOCOL_TLS_SERVER)
    sctx.load_cert_chain(str(cert), F(leaf + ".key") if os.path.exists(F(leaf + ".key")) else F("inter.key"))
    srv = _Server(("127.0.0.1", 0), _Handler)
    srv.requests = []
    srv.socket = sctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


@pytest.fixture
def servers(tmp_path):
    made = []

    def make(leaf, chain=()):
        s, port = _serve(tmp_path, leaf, chain)
        made.append(s)
        return s, port
    yield make
    for s in made:
        s.shutdown()
        s.server_close()


def ctx_with(*names, flags=ssl.VERIFY_X509_TRUSTED_FIRST):
    """A client context trusting exactly *names* (like a store); flags as OpenSSL's default."""
    c = net_tls._SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    net_tls._cfg(c, "verify_flags", flags)
    for n in names:
        c.load_verify_locations(cadata=pem(n))
    return c


def layer_b_with(*names):
    """The real layer-B builder (strict flags), without certifi and the system store, plus *names*."""
    b, _info = net_tls.build_layer_b(None, use_system=False)
    for n in names:
        b.load_verify_locations(cadata=pem(n))
    return b


@pytest.fixture(autouse=True)
def clean():
    net_tls._reset_for_tests()
    yield
    net_tls._reset_for_tests()


class Counter:
    """Wraps urllib.request.urlopen: counts calls per context and checks every context is verified."""

    def __init__(self, monkeypatch):
        self.calls = []
        self.real = urllib.request.urlopen
        monkeypatch.setattr(urllib.request, "urlopen", self)

    def __call__(self, req, *a, **kw):
        ctx = kw.get("context")
        if ctx is not None:
            assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname is True
        self.calls.append(ctx)
        return self.real(req, *a, **kw)


def get(url, timeout=5):
    with net_tls.open_url(urllib.request.Request(url), timeout=timeout) as r:
        return r.read()


# ── cases ────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_01_c1_stale_intermediate_falls_back_to_b(servers, monkeypatch, caplog):
    srv, port = servers("leaf_ok", ("inter_new",))
    a = ctx_with("root_r", "inter_old")                               # the stale expired copy in "the CA store"
    b = layer_b_with("root_r")
    net_tls._reset_for_tests(layer_a=a, layer_b=b)
    cnt = Counter(monkeypatch)
    caplog.set_level(logging.INFO, logger="MediaClinic")
    assert get(f"https://127.0.0.1:{port}/ok") == b"ok"
    assert cnt.calls == [a, b]
    assert net_tls._HOST_LAYER.get("127.0.0.1") == "B", (net_tls.tls_status(), caplog.text[-1500:])
    st = net_tls.tls_status()["hosts"]["127.0.0.1"]
    assert st.startswith("B (A said: 10 "), st
    warns = [r for r in caplog.records if r.levelno == logging.WARNING and "TLS 127.0.0.1" in r.getMessage()]
    assert len(warns) == 1 and "OS verifier refused (10" in warns[0].getMessage()


def test_02_c2_missing_root(servers, monkeypatch):
    srv, port = servers("leaf_ok", ("inter_new",))
    a = ctx_with("root_r2")                                           # R missing from "the ROOT store"
    b = layer_b_with("root_r")
    net_tls._reset_for_tests(layer_a=a, layer_b=b)
    cnt = Counter(monkeypatch)
    assert get(f"https://127.0.0.1:{port}/ok") == b"ok"
    assert cnt.calls == [a, b]
    assert net_tls.tls_status()["hosts"]["127.0.0.1"].startswith("B (A said: 20 ")


def test_03_both_fine_uses_a_only(servers, monkeypatch, caplog):
    srv, port = servers("leaf_ok", ("inter_new",))
    a, b = ctx_with("root_r"), layer_b_with("root_r")
    net_tls._reset_for_tests(layer_a=a, layer_b=b)
    cnt = Counter(monkeypatch)
    caplog.set_level(logging.INFO, logger="MediaClinic")
    assert get(f"https://127.0.0.1:{port}/ok") == b"ok"
    assert cnt.calls == [a]
    assert net_tls.tls_status()["hosts"]["127.0.0.1"] == "A"
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


def test_04_expired_leaf_both_fail(servers, monkeypatch):
    srv, port = servers("leaf_expired", ("inter_new",))
    a, b = ctx_with("root_r"), layer_b_with("root_r")
    net_tls._reset_for_tests(layer_a=a, layer_b=b)
    cnt = Counter(monkeypatch)
    with pytest.raises(urllib.error.URLError) as ei:
        get(f"https://127.0.0.1:{port}/ok")
    assert cnt.calls == [a, b]                                         # no third attempt
    assert getattr(ei.value.reason, "mc_tls_detail", None) == "expired_unsure"   # nothing verified yet
    # another host verified OK this session → the site's certificate
    ok_srv, ok_port = servers("leaf_ok", ("inter_new",))
    assert get(f"https://localhost:{ok_port}/ok") == b"ok"
    with pytest.raises(urllib.error.URLError) as ei:
        get(f"https://127.0.0.1:{port}/ok")
    assert ei.value.reason.mc_tls_detail == "server_expired"
    assert net_tls.last_cert_failure("127.0.0.1")["detail"] == "server_expired"
    assert srv.requests == []


def test_05_wrong_host(servers):
    srv, port = servers("leaf_wrong", ("inter_new",))
    net_tls._reset_for_tests(layer_a=ctx_with("root_r"), layer_b=layer_b_with("root_r"))
    with pytest.raises(urllib.error.URLError) as ei:
        get(f"https://127.0.0.1:{port}/ok")
    assert ei.value.reason.verify_code in (62, 64)          # 64: IP address mismatch
    assert ei.value.reason.mc_tls_detail == "hostname"


def test_06_self_signed_is_intercepted_with_issuer(servers):
    srv, port = servers("leaf_self")
    net_tls._reset_for_tests(layer_a=ctx_with("root_r"), layer_b=layer_b_with("root_r"))
    with pytest.raises(urllib.error.URLError) as ei:
        get(f"https://127.0.0.1:{port}/ok")
    assert ei.value.reason.mc_tls_detail == "intercepted"
    assert ei.value.reason.mc_tls_issuer == "Fake Antivirus"
    f = net_tls.last_cert_failure("127.0.0.1")
    assert f["issuer"] == "Fake Antivirus" and f["a"] and f["b"]
    assert srv.requests == []                                          # the peek sent no request


def test_06b_unknown_root_is_intercepted(servers):
    srv, port = servers("leaf_r2", ("root_r2",))                       # the antivirus sends its root with the leaf
    net_tls._reset_for_tests(layer_a=ctx_with("root_r"), layer_b=layer_b_with("root_r"))
    with pytest.raises(urllib.error.URLError) as ei:
        get(f"https://127.0.0.1:{port}/ok")
    if sys.version_info >= (3, 13):                                    # the whole presented chain is readable
        assert ei.value.reason.mc_tls_detail == "intercepted"
        assert ei.value.reason.mc_tls_issuer == "Fake Antivirus"
    else:                                                              # 3.10-3.12 read the leaf only: nothing named
        assert ei.value.reason.mc_tls_detail == "certificate" and ei.value.reason.mc_tls_issuer is None


def test_06c_leaf_alone_names_nothing(servers):
    """A leaf without its chain: the issuer is an intermediate or an unknown root — never named (review 2026-12-09)."""
    srv, port = servers("leaf_r2")
    net_tls._reset_for_tests(layer_a=ctx_with("root_r"), layer_b=layer_b_with("root_r"))
    with pytest.raises(urllib.error.URLError) as ei:
        get(f"https://127.0.0.1:{port}/ok")
    assert ei.value.reason.mc_tls_detail == "certificate" and ei.value.reason.mc_tls_issuer is None


def test_07_interception_root_trusted_by_a(servers, monkeypatch):
    srv, port = servers("leaf_r2")
    a, b = ctx_with("root_r2"), layer_b_with("root_r")
    net_tls._reset_for_tests(layer_a=a, layer_b=b)
    cnt = Counter(monkeypatch)
    assert get(f"https://127.0.0.1:{port}/ok") == b"ok"
    assert cnt.calls == [a]


def test_08_not_a_certificate_error_no_retry(monkeypatch):
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()                                                          # nothing listens there
    a, b = ctx_with("root_r"), layer_b_with("root_r")
    net_tls._reset_for_tests(layer_a=a, layer_b=b)
    cnt = Counter(monkeypatch)
    with pytest.raises(urllib.error.URLError) as ei:
        get(f"https://127.0.0.1:{port}/ok", timeout=3)
    assert not isinstance(ei.value.reason, ssl.SSLCertVerificationError)
    assert cnt.calls == [a]


def test_08b_http_error_is_an_answer(servers, monkeypatch, tmp_path):
    srv, port = servers("leaf_ok", ("inter_new",))
    a, b = ctx_with("root_r"), layer_b_with("root_r")
    net_tls._reset_for_tests(layer_a=a, layer_b=b)
    cnt = Counter(monkeypatch)

    def nf(self):
        self.send_error(404)
    monkeypatch.setattr(_Handler, "do_GET", nf)
    with pytest.raises(urllib.error.HTTPError) as ei:
        get(f"https://127.0.0.1:{port}/missing")
    assert ei.value.code == 404 and cnt.calls == [a]


def test_08c_http_error_after_fallback_still_remembers_b(servers, monkeypatch, caplog):
    """Live check 2026-12-09: Validate with a key gets 401 through layer B — the host must still be remembered."""
    srv, port = servers("leaf_ok", ("inter_new",))
    a, b = ctx_with("root_r", "inter_old"), layer_b_with("root_r")
    net_tls._reset_for_tests(layer_a=a, layer_b=b)
    cnt = Counter(monkeypatch)
    caplog.set_level(logging.INFO, logger="MediaClinic")

    def unauth(self):
        self.send_error(401)
    monkeypatch.setattr(_Handler, "do_GET", unauth)
    for _ in range(3):
        with pytest.raises(urllib.error.HTTPError) as ei:
            get(f"https://127.0.0.1:{port}/ok")
        assert ei.value.code == 401
    assert cnt.calls == [a, b, b, b]
    assert net_tls._HOST_LAYER.get("127.0.0.1") == "B"
    assert len([r for r in caplog.records if r.levelno == logging.WARNING]) == 1


def test_09_host_memory(servers, monkeypatch):
    srv, port = servers("leaf_ok", ("inter_new",))
    a, b = ctx_with("root_r", "inter_old"), layer_b_with("root_r")
    net_tls._reset_for_tests(layer_a=a, layer_b=b)
    cnt = Counter(monkeypatch)
    for _ in range(51):
        assert get(f"https://127.0.0.1:{port}/ok") == b"ok"
    assert cnt.calls.count(a) == 1 and cnt.calls.count(b) == 51


def test_10_no_query_string_in_log_or_status(servers, caplog):
    caplog.set_level(logging.DEBUG, logger="MediaClinic")
    srv, port = servers("leaf_ok", ("inter_new",))
    bad, bport = servers("leaf_expired", ("inter_new",))
    net_tls._reset_for_tests(layer_a=ctx_with("root_r", "inter_old"), layer_b=layer_b_with("root_r"))
    assert get(f"https://127.0.0.1:{port}/ok?api_key=SECRET1") == b"ok"
    with pytest.raises(urllib.error.URLError):
        get(f"https://127.0.0.1:{bport}/ok?apikey=SECRET2")
    text = caplog.text + "\n".join(net_tls.tls_status_lines()) + repr(net_tls.last_cert_failure("127.0.0.1"))
    assert "SECRET" not in text and "api_key" not in text and "/ok" not in text


def test_11_production_contexts_are_verified_and_never_load_the_ca_store():
    a, b = net_tls._contexts()
    for c in (a, b):
        assert c.verify_mode == ssl.CERT_REQUIRED and c.check_hostname is True
    assert b.verify_flags & net_tls.FLAGS_B == net_tls.FLAGS_B
    if sys.platform == "win32":
        allowed = set(net_tls._root_store_ders())
        try:
            import certifi
            allowed |= set(ssl.PEM_cert_to_DER_cert("-----BEGIN CERTIFICATE-----" + blk.split("-----END")[0] +
                                                    "-----END CERTIFICATE-----\n")
                           for blk in open(certifi.where(), encoding="ascii").read().split(
                               "-----BEGIN CERTIFICATE-----")[1:])
        except ImportError:
            pass
        ca_only = {der for der, enc, _t in ssl.enum_certificates("CA") if enc == "x509_asn"} - allowed
        in_b = set(b.get_ca_certs(binary_form=True))
        assert not (ca_only & in_b), "a certificate of the Windows CA store is in layer B"


def test_12_missing_packages(servers, monkeypatch, caplog):
    srv, port = servers("leaf_ok", ("inter_new",))
    caplog.set_level(logging.INFO, logger="MediaClinic")
    monkeypatch.setitem(sys.modules, "truststore", None)               # import blocked
    monkeypatch.setattr(net_tls, "SSL_PATCHED", False)                 # (this PC: pip-system-certs patches ssl)
    net_tls._reset_for_tests(layer_b=layer_b_with("root_r"))
    a, b = net_tls._contexts()
    assert a is b
    assert get(f"https://127.0.0.1:{port}/ok") == b"ok"
    assert caplog.text.count("truststore) is not available") == 1
    caplog.clear()
    monkeypatch.setitem(sys.modules, "certifi", None)
    net_tls._reset_for_tests(layer_a=ctx_with("root_r"))
    assert get(f"https://127.0.0.1:{port}/ok") == b"ok"
    assert caplog.text.count("certifi is not available") == 1


def test_13_certificate_detail_texts_three_languages():
    import mc_i18n
    import settings_model as sm
    for lang in ("en", "pt_BR", "es"):
        cat = mc_i18n.CATALOGS[lang]
        for d in sm.CERT_DETAILS:
            for part in ("msg", "adv"):
                assert f"net.cert.{d}.{part}" in cat, (lang, d, part)
        assert "{issuer}" in cat["net.cert.intercepted.msg"] and "diag.tls" in cat
    old = mc_i18n.current()
    try:
        for lang, word in (("en", "issued by"), ("pt_BR", "emitido por"), ("es", "emitido por")):
            mc_i18n.set_language(lang)
            m, _a = sm.api_failure_text("OMDb", "offline", cause="certificate", detail=("intercepted", "Avast"))
            assert word in m and '"Avast"' in m and "OMDb" in m, m
    finally:
        mc_i18n.set_language(old)
    e = ssl.SSLCertVerificationError(1, "x")
    e.mc_tls_detail, e.mc_tls_issuer = "intercepted", "Fake Antivirus"
    assert sm.certificate_detail(e) == ("intercepted", "Fake Antivirus")
    assert sm.certificate_detail(urllib.error.URLError(e)) == ("intercepted", "Fake Antivirus")
    assert sm.certificate_detail(ValueError("x")) == (None, None)
    m, a = sm.api_failure_text("OMDb", "offline", cause="certificate", detail=("intercepted", "Fake Antivirus"))
    assert "Fake Antivirus" in m and "OMDb" in m
    m2, _ = sm.api_failure_text("OMDb", "offline", cause="certificate", detail=("expired_unsure", None))
    m3, _ = sm.api_failure_text("OMDb", "offline", cause="certificate", detail=("server_expired", None))
    assert m2 != m3


def test_13b_detail_rules():
    assert net_tls.detail_from(9, False, None) == ("clock", None)
    assert net_tls.detail_from(10, False, None) == ("expired_unsure", None)
    assert net_tls.detail_from(10, True, None) == ("server_expired", None)
    assert net_tls.detail_from(62, True, None) == ("hostname", None)
    assert net_tls.detail_from(20, True, None) == ("certificate", None)       # no chain read
    assert net_tls.detail_from(7, True, None) == ("certificate", None)
    der = ssl.PEM_cert_to_DER_cert(pem("leaf_ok"))
    assert net_tls.detail_from(20, True, [der]) == ("certificate", None)       # a leaf alone: nothing named
    inter = ssl.PEM_cert_to_DER_cert(pem("inter_new"))
    assert net_tls.detail_from(20, True, [der, inter]) == ("intercepted", "MediaClinic Test")   # top's issuer R
    selfd = ssl.PEM_cert_to_DER_cert(pem("leaf_self"))
    assert net_tls.detail_from(18, True, [selfd]) == ("intercepted", "Fake Antivirus")
    subj, iss = net_tls.cert_names(ssl.PEM_cert_to_DER_cert(pem("inter_new")))
    assert subj["CN"] == "MediaClinic Test Intermediate I" and iss["CN"] == "MediaClinic Test Root R"
    with pytest.raises(ValueError):
        net_tls.cert_names(b"\x30\x05abc")


@pytest.mark.skipif(sys.platform != "win32", reason="the real Windows verifier")
def test_14_real_truststore_falls_back_from_8_threads(servers, caplog):
    pytest.importorskip("truststore")
    srv, port = servers("leaf_ok", ("inter_new",))
    caplog.set_level(logging.INFO, logger="MediaClinic")
    net_tls._reset_for_tests(layer_b=layer_b_with("root_r"))          # A = the real truststore
    a, b = net_tls._contexts()
    assert a is not b
    res, errs = [], []

    def one():
        try:
            res.append(get(f"https://127.0.0.1:{port}/ok", timeout=20))
        except Exception as e:                                         # pragma: no cover
            errs.append(e)
    ts = [threading.Thread(target=one) for _ in range(8)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(60)
    assert errs == [] and res == [b"ok"] * 8
    assert net_tls._HOST_LAYER.get("127.0.0.1") == "B", (net_tls.tls_status(), caplog.text[-1500:])
    warns = [r for r in caplog.records if r.levelno == logging.WARNING and "TLS 127.0.0.1" in r.getMessage()]
    assert len(warns) == 1


@pytest.mark.skipif(sys.platform != "win32", reason="the real Windows verifier")
def test_14b_os_verifier_never_accepts_an_untrusted_chain_from_threads(servers):
    """Security: pip's vendored truststore 0.10.4 accepted an untrusted chain when 8 threads shared one context
    (2026-12-09). Layer A is one context per thread: every attempt must be refused (B trusts nothing here)."""
    srv, port = servers("leaf_ok", ("inter_new",))
    net_tls._reset_for_tests(layer_b=layer_b_with())
    a, b = net_tls._contexts()
    if a is b:
        pytest.skip("no OS verifier")
    ok, refused = [], []

    def one():
        try:
            ok.append(get(f"https://127.0.0.1:{port}/ok", timeout=20))
        except urllib.error.URLError as e:
            refused.append(isinstance(e.reason, ssl.SSLCertVerificationError))
    for _round in range(3):
        ts = [threading.Thread(target=one) for _ in range(8)]
        for t in ts:
            t.start()
        for t in ts:
            t.join(60)
    assert ok == [] and refused == [True] * 24
    assert srv.requests == []


def test_15_peek(servers):
    srv, port = servers("leaf_ok", ("inter_new",))
    chain = net_tls._peek_presented_chain("127.0.0.1", port)
    assert chain and net_tls.cert_names(chain[0])[0]["CN"] == "localhost"
    if sys.version_info >= (3, 13):
        assert len(chain) == 2
    assert srv.requests == []
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    closed = s.getsockname()[1]
    s.close()
    assert net_tls._peek_presented_chain("127.0.0.1", closed, timeout=2) is None


# ── guard: one network module, never unverified ──────────────────────────────────────────────────────────────────
def _app_files():
    for f in sorted(os.listdir(HERE)):
        if f.endswith(".py") and not f.startswith(("test_", "selftest_")) and f != "settings_test_harness.py":
            yield f


def test_guard_scan():
    bad = []
    for f in _app_files():
        tree = ast.parse(open(os.path.join(HERE, f), encoding="utf-8").read(), f)
        peek = set()
        if f == "net_tls.py":
            for n in ast.walk(tree):
                if isinstance(n, ast.FunctionDef) and n.name == "_peek_presented_chain":
                    peek = {id(x) for x in ast.walk(n)}
        for n in ast.walk(tree):
            name = n.attr if isinstance(n, ast.Attribute) else n.id if isinstance(n, ast.Name) else None
            if name in ("create_default_context", "load_default_certs", "_create_unverified_context"):
                bad.append((f, n.lineno, name))
            if f != "net_tls.py" and name in ("urlopen", "urlretrieve", "build_opener"):
                bad.append((f, n.lineno, name))
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                mods = [a.name for a in n.names] + ([n.module] if isinstance(n, ast.ImportFrom) and n.module else [])
                if any(m and m.startswith("http.client") for m in mods):
                    bad.append((f, n.lineno, "http.client"))
            if name == "CERT_NONE" and id(n) not in peek:
                bad.append((f, n.lineno, name))
            if isinstance(n, ast.Assign) and any(isinstance(t, ast.Attribute) and t.attr == "check_hostname"
                                                 for t in n.targets) \
                    and isinstance(n.value, ast.Constant) and n.value.value is False and id(n) not in peek:
                bad.append((f, n.lineno, "check_hostname = False"))
    assert bad == []
