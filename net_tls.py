# net_tls.py — secure connections (HTTPS) that work on every PC                 ### NEW v0.20.4 NC1 ###
#
# The only way MediaClinic opens an http(s) URL: open_url(req, timeout). Every request is fully verified.
#
# Why (tester reports 2026-12-06 / 08): Python's default context trusts the Windows "CA" (intermediate) store. Many
# PCs still hold an old, EXPIRED Let's Encrypt cross-certificate ("ISRG Root X2" issued by "ISRG Root X1", until
# 2025-09-15); OpenSSL picks it over the valid copy the server sends and fails with "certificate has expired" for
# OMDb and fanart.tv (cause C1). Other PCs lack "ISRG Root X1" in the ROOT store (cause C2).
#
# Two layers:
#   A  the operating system's verifier (truststore: Windows' CryptoAPI chain engine, macOS Security framework, the
#      Linux system store) — fetches missing roots on demand, ignores stale cached intermediates, trusts company /
#      antivirus roots. Tried first.
#   B  roots only, built by hand: certifi (Mozilla's list) + the Windows ROOT store (server-auth roots; never the
#      "CA" store) or the system roots on Linux / macOS. Strict flags, the same on every Python version.
# A certificate verification failure on one layer is retried ONCE on the other; a host that needed B uses B first
# for the rest of the session. Never a third attempt, never an unverified connection. When both fail, the cause is
# worked out from B's OpenSSL code (and, for an unknown issuer, the chain the server presented, read by
# _peek_presented_chain: the only place with CERT_NONE, which reads certificates and sends no request).
#
# Pure: no Tk, no app imports. Optional packages: truststore, certifi (missing → fewer layers, logged once).
# The log names the HOST only, never the URL (URLs carry API keys).

import logging
import socket
import ssl
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request

log = logging.getLogger("MediaClinic")

SERVER_AUTH_OID = "1.3.6.1.5.5.7.3.1"
FLAGS_B = ssl.VERIFY_X509_TRUSTED_FIRST | ssl.VERIFY_X509_PARTIAL_CHAIN | ssl.VERIFY_X509_STRICT   # 557088
CERT_DETAILS = ("clock", "server_expired", "expired_unsure", "hostname", "intercepted", "certificate")
_ISSUER_CODES = (2, 18, 19, 20, 21)    # unable to get issuer / self-signed leaf / self-signed in chain / local issuer /
#                                        unable to verify the first certificate
PEEK_TIMEOUT = 5.0

_LOCK = threading.RLock()
_STATE = {}            # built contexts and package info (see _contexts)
_HOST_LAYER = {}       # host -> "B" when B is used first for it
_VERIFIED_OK = set()   # hosts verified OK this session (any layer)
_HOST_STATUS = {}      # host -> text for Diagnostic Info
_FAILURES = {}         # host -> dict (last failure of both layers)
_WARNED = set()        # hosts whose A→B fallback was logged
_PEEKED = {}           # (host, port) -> chain list | None
_INJECTED = {}         # tests: {"A": ctx, "B": ctx}


# ── the two layers ───────────────────────────────────────────────────────────────────────────────────────────────
def _real_ssl_context_class():
    """Python's own ssl.SSLContext, also when a package replaced it for the whole process (pip-system-certs and
    truststore.inject_into_ssl() set ssl.SSLContext to truststore's class: layer B would then not be roots-only)."""
    c = ssl.SSLContext
    if c.__module__ == "ssl":
        return c
    try:
        import _ssl
        for k in _ssl._SSLContext.__subclasses__():
            if k.__module__ == "ssl" and k.__name__ == "SSLContext":
                return k
    except Exception:                                                    # pragma: no cover
        pass
    return c


_SSLContext = _real_ssl_context_class()
SSL_PATCHED = ssl.SSLContext is not _SSLContext          # True when another package replaced ssl.SSLContext


def _cfg(ctx, name, value):
    """Set minimum_version / verify_flags / verify_mode on *ctx* through the C base class: ssl.py's own setters look
    up the global name ssl.SSLContext, which recurses forever when a package replaced it (SSL_PATCHED)."""
    import _ssl
    getattr(_ssl._SSLContext, name).__set__(ctx, value)


def _import_optional(name):
    try:
        mod = __import__(name)
        return mod if mod is not None else None
    except Exception:
        return None


def _root_store_ders():
    """Windows: DER of every ROOT-store certificate trusted for server authentication (never the "CA" store)."""
    out = []
    if sys.platform != "win32":
        return out
    try:
        entries = ssl.enum_certificates("ROOT")
    except Exception as e:                                               # pragma: no cover - Windows API failure
        log.warning(f"TLS: the Windows ROOT store could not be read ({type(e).__name__})")
        return out
    for der, enc, trust in entries:
        if enc != "x509_asn":
            continue
        if trust is True or (isinstance(trust, (set, frozenset)) and SERVER_AUTH_OID in trust):
            out.append(der)
    return out


def build_layer_b(certifi_mod=None, use_system=True):
    """Layer B: certifi + the Windows ROOT store (or the system roots), strict flags. Returns (ctx, info)."""
    ctx = _SSLContext(ssl.PROTOCOL_TLS_CLIENT)          # check_hostname True, CERT_REQUIRED
    _cfg(ctx, "minimum_version", ssl.TLSVersion.TLSv1_2)
    _cfg(ctx, "verify_flags", FLAGS_B)
    info = {"certifi": None, "root_store": 0, "skipped": 0, "system": False}
    if certifi_mod is not None:
        try:
            ctx.load_verify_locations(cafile=certifi_mod.where())
            info["certifi"] = getattr(certifi_mod, "__version__", "?")
        except Exception as e:
            log.warning(f"TLS: the certifi bundle could not be loaded ({type(e).__name__})")
    if use_system:
        if sys.platform == "win32":
            for der in _root_store_ders():
                try:
                    ctx.load_verify_locations(cadata=der)
                    info["root_store"] += 1
                except (ssl.SSLError, ValueError):
                    info["skipped"] += 1
            if info["skipped"]:
                log.info(f"TLS: {info['skipped']} Windows ROOT certificate(s) skipped (not readable)")
        else:
            try:
                ctx.set_default_verify_paths()
                info["system"] = True
            except Exception:                                            # pragma: no cover
                pass
    return ctx, info


def _contexts():
    """(layer A for this thread, layer B). Built on the first network use; A is B when no OS verifier is available.
    Layer A is one context PER THREAD: truststore changes its inner context during each handshake, and pip's
    vendored copy (0.10.4, which pip-system-certs installs process-wide) accepted an untrusted chain when 8 threads
    shared one context (measured 2026-12-09); truststore 0.10.5 holds a lock through every handshake instead, which
    would serialize the parallel poster downloads. One context per thread avoids both. Layer B (plain OpenSSL) is
    shared."""
    with _LOCK:
        if "B" not in _STATE:
            _build_state()
        b, factory, shared = _STATE["B"], _STATE["A_factory"], _STATE.get("A_shared")
    if shared is not None:
        return shared, b
    if factory is None:
        return b, b
    a = getattr(_TLOCAL, "a", None)
    if a is None or getattr(_TLOCAL, "gen", None) != _STATE.get("gen"):
        a = factory(ssl.PROTOCOL_TLS_CLIENT)
        _TLOCAL.a, _TLOCAL.gen = a, _STATE.get("gen")
    return a, b


_TLOCAL = threading.local()
_GEN = [0]


def _build_state():
    """Called under _LOCK: layer B, the layer-A factory, the log lines."""
    certifi_mod = _import_optional("certifi")
    if "B" in _INJECTED:
        b, binfo = _INJECTED["B"], {"certifi": None, "root_store": 0, "skipped": 0, "system": False,
                                    "injected": True}
    else:
        b, binfo = build_layer_b(certifi_mod)
    ts, factory, shared = None, None, None
    if "A" in _INJECTED:
        shared = _INJECTED["A"]
    elif SSL_PATCHED:
        # another package replaced ssl.SSLContext for the whole process (pip-system-certs: pip's truststore).
        # Importing truststore again would subclass the replaced class and recurse; the replaced class IS an OS
        # verifier, so it is layer A (one context per thread, see _contexts).
        factory = ssl.SSLContext
        ts = sys.modules.get(ssl.SSLContext.__module__.rsplit("._api", 1)[0])
        log.info(f"TLS: ssl.SSLContext is replaced by {ssl.SSLContext.__module__} (another package); "
                 "it is used as the OS verifier")
    else:
        ts = _import_optional("truststore")
        if ts is not None:
            try:
                ts.SSLContext(ssl.PROTOCOL_TLS_CLIENT)               # starts? (a broken install fails here)
                factory = ts.SSLContext
            except Exception as e:
                log.warning(f"TLS: the OS verifier could not start ({type(e).__name__}: {e})")
                ts = None
    _GEN[0] += 1
    _STATE.update(B=b, A_factory=factory, A_shared=shared, b_info=binfo, gen=_GEN[0],
                  truststore=getattr(ts, "__version__", None) if ts else None,
                  certifi=binfo.get("certifi") or (getattr(certifi_mod, "__version__", None)
                                                   if certifi_mod and binfo.get("injected") else None))
    log.info("TLS: " + layers_text())
    if factory is None and shared is None:
        log.info("TLS: the OS verifier (truststore) is not available — one layer (bundled / system roots)")
    if binfo.get("certifi") is None and not binfo.get("injected"):
        log.info("TLS: certifi is not available — system roots only")


def _single_layer():
    with _LOCK:
        if "B" not in _STATE:
            _build_state()
        return _STATE["A_factory"] is None and _STATE.get("A_shared") is None


def layers_text():
    """'OS verifier (truststore 0.10.5) + bundled roots (certifi 2026.11.20; Windows ROOT 61), OpenSSL 3.5.9'."""
    s = _STATE
    if not s:
        return "not used yet"
    parts = []
    if s.get("A_factory") is not None or s.get("A_shared") is not None:
        parts.append(f"OS verifier (truststore {s.get('truststore') or 'test'})")
    bi = s.get("b_info") or {}
    if bi.get("injected"):
        parts.append("bundled roots (test)")
    else:
        src = []
        if bi.get("certifi"):
            src.append(f"certifi {bi['certifi']}")
        if bi.get("root_store"):
            src.append(f"Windows ROOT {bi['root_store']}")
        if bi.get("system"):
            src.append("system roots")
        parts.append("bundled roots (" + ("; ".join(src) or "none") + ")")
    return " + ".join(parts) + ", " + " ".join(ssl.OPENSSL_VERSION.split()[:2])


# ── the request ──────────────────────────────────────────────────────────────────────────────────────────────────
def _cert_error(e):
    """The SSLCertVerificationError inside *e* (raised directly or as URLError.reason), else None."""
    if isinstance(e, ssl.SSLCertVerificationError):
        return e
    if isinstance(e, urllib.error.URLError) and not isinstance(e, urllib.error.HTTPError) \
            and isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
        return e.reason
    return None


def _err_text(ce):
    code = getattr(ce, "verify_code", None)
    msg = getattr(ce, "verify_message", None) or str(ce)
    return f"{code} {msg}" if code is not None else str(msg)


def open_url(req, timeout=socket._GLOBAL_DEFAULT_TIMEOUT):
    """Like urllib.request.urlopen(req, timeout=…), with the two verified layers for https. Returns the response."""
    url = req.full_url if isinstance(req, urllib.request.Request) else str(req)
    parts = urllib.parse.urlsplit(url)
    if parts.scheme.lower() != "https":
        return urllib.request.urlopen(req, timeout=timeout)
    host = (parts.hostname or "").lower()
    port = parts.port or 443
    a, b = _contexts()
    single = a is b
    with _LOCK:
        first = "B" if (single or _HOST_LAYER.get(host) == "B") else "A"
    order = [first] if single else [first, "B" if first == "A" else "A"]
    errs = {}
    for i, layer in enumerate(order):
        try:
            resp = urllib.request.urlopen(req, timeout=timeout, context=a if layer == "A" else b)
        except urllib.error.HTTPError:
            _on_success(host, layer, errs)          # the server answered (401, 404 …): TLS worked on this layer
            raise
        except Exception as e:
            ce = _cert_error(e)
            if ce is None:
                raise
            errs[layer] = ce
            if i + 1 < len(order):
                continue
            _on_failure(host, port, errs, ce, e)
            raise
        _on_success(host, layer, errs)
        return resp


def _on_success(host, layer, errs):
    with _LOCK:
        _VERIFIED_OK.add(host)
        if layer == "B" and "A" in errs:
            _HOST_LAYER[host] = "B"
            _HOST_STATUS[host] = f"B (A said: {_err_text(errs['A'])})"
            warn = host not in _WARNED
            _WARNED.add(host)
        else:
            warn = False
            if layer == "A":
                _HOST_LAYER.pop(host, None)
                _HOST_STATUS[host] = "A"
            elif _HOST_LAYER.get(host) != "B":                         # one layer (no OS verifier)
                _HOST_STATUS[host] = "B"
        _FAILURES.pop(host, None)
    if warn:
        log.warning(f"TLS {host}: OS verifier refused ({_err_text(errs['A'])}); bundled roots OK "
                    f"(certifi {_STATE.get('certifi') or '-'}), using them for this host")


def _on_failure(host, port, errs, last_ce, exc):
    b_err = errs.get("B") or last_ce
    code = getattr(b_err, "verify_code", None)
    chain = None
    if code in _ISSUER_CODES:
        chain = _peek_presented_chain(host, port)
    with _LOCK:
        others_ok = bool(_VERIFIED_OK - {host})
    detail, issuer = detail_from(code, others_ok, chain)
    info = {"host": host, "detail": detail, "issuer": issuer,
            "a": _err_text(errs["A"]) if "A" in errs else None,
            "b": _err_text(errs["B"]) if "B" in errs else None}
    with _LOCK:
        _FAILURES[host] = info
        _HOST_STATUS[host] = f"failed: {detail}" + (f", issuer {issuer}" if issuer else "")
    for o in {id(x): x for x in (last_ce, exc, *errs.values())}.values():
        try:
            o.mc_tls_detail, o.mc_tls_issuer, o.mc_tls_host = detail, issuer, host
        except Exception:                                                # pragma: no cover
            pass
    log.error(f"TLS {host}: both verifiers refused — A: {info['a'] or '-'}; B: {info['b'] or '-'}; "
              f"issuer: {issuer or '-'}; detail: {detail}")


def detail_from(code, others_ok, chain):
    """The cause detail of a certificate failure from layer B's OpenSSL code: (detail, issuer name or None)."""
    if code == 9:
        return "clock", None
    if code == 10:
        return ("server_expired" if others_ok else "expired_unsure"), None
    if code in (62, 64):                                          # host name / IP address mismatch
        return "hostname", None
    if code in _ISSUER_CODES:
        if not chain:
            return "certificate", None
        top = chain[-1]
        try:
            subj, iss = cert_names(top)
        except ValueError:
            return "certificate", None
        self_signed = subj["der"] == iss["der"]
        if len(chain) == 1 and not self_signed:
            # the leaf alone (Python < 3.13 reads only the leaf, or the server sent no chain): its issuer is an
            # intermediate, never in a roots-only list — a missing intermediate and an antivirus certificate look
            # the same here, so nothing is named
            return "certificate", None
        name = subj if self_signed else iss                          # self-signed top: itself
        if not _is_public_root(name):
            return "intercepted", name.get("O") or name.get("CN") or None
        return "certificate", None
    return "certificate", None


def last_cert_failure(host):
    """The last failure of both layers for *host* (dict: host, detail, issuer, a, b) or None."""
    with _LOCK:
        f = _FAILURES.get((host or "").lower())
        return dict(f) if f else None


def tls_status():
    """For Diagnostic Info: {"layers": text, "hosts": {host: status}} (no URLs, no keys, no paths)."""
    with _LOCK:
        return {"layers": layers_text(), "hosts": dict(sorted(_HOST_STATUS.items()))}


def tls_status_lines():
    st = tls_status()
    return ["TLS: " + st["layers"]] + [f"  {h}: {s}" for h, s in st["hosts"].items()]


def _reset_for_tests(layer_a=None, layer_b=None):
    """Tests: inject layer contexts (None = build the real one on the next use) and clear every cache."""
    with _LOCK:
        _INJECTED.clear()
        if layer_a is not None:
            _INJECTED["A"] = layer_a
        if layer_b is not None:
            _INJECTED["B"] = layer_b
        for d in (_STATE, _HOST_LAYER, _HOST_STATUS, _FAILURES, _PEEKED, _PUBLIC_ROOTS):
            d.clear()
        _VERIFIED_OK.clear()
        _WARNED.clear()


# ── diagnosis: the chain the server presented ────────────────────────────────────────────────────────────────────
def _peek_presented_chain(host, port=443, timeout=PEEK_TIMEOUT):
    """The DER certificates the server presents (the whole chain on Python 3.13+, the leaf before), or None.
    The ONLY unverified handshake in the app: it reads certificates and closes; it sends no request and reads no
    data. Once per host and port per session, only after both layers failed. Behind a proxy or on any error: None."""
    key = (host, port)
    with _LOCK:
        if key in _PEEKED:
            return _PEEKED[key]
    chain = None
    try:
        ctx = _SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname = False
        _cfg(ctx, "verify_mode", ssl.CERT_NONE)
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ss:
                if hasattr(ss, "get_unverified_chain"):
                    chain = [bytes(c) if not hasattr(c, "public_bytes") else c.public_bytes()
                             for c in (ss.get_unverified_chain() or [])]
                if not chain:
                    leaf = ss.getpeercert(binary_form=True)
                    chain = [leaf] if leaf else None
    except Exception:
        chain = None
    with _LOCK:
        _PEEKED[key] = chain
    return chain


# A small DER reader: subject / issuer CN and O of a certificate.
_OID_CN = b"\x55\x04\x03"
_OID_O = b"\x55\x04\x0a"


def _tlv(b, i):
    """(tag, value start, value end) of the DER element at *i*."""
    if i + 2 > len(b):
        raise ValueError("short")
    tag = b[i]
    ln = b[i + 1]
    i += 2
    if ln & 0x80:
        n = ln & 0x7F
        if n == 0 or n > 4 or i + n > len(b):
            raise ValueError("length")
        ln = int.from_bytes(b[i:i + n], "big")
        i += n
    if i + ln > len(b):
        raise ValueError("overrun")
    return tag, i, i + ln


def _children(b, start, end):
    out = []
    i = start
    while i < end:
        tag, s, e = _tlv(b, i)
        out.append((tag, s, e))
        i = e
    return out


def _name(b, s, e):
    """{"CN", "O", "der"} of a DER Name."""
    res = {"der": bytes(b[s:e])}
    for tag, rs, re_ in _children(b, s, e):                       # SET
        for t2, as_, ae in _children(b, rs, re_):                 # SEQUENCE {OID, value}
            kids = _children(b, as_, ae)
            if len(kids) < 2 or kids[0][0] != 0x06:
                continue
            oid = bytes(b[kids[0][1]:kids[0][2]])
            vt, vs, ve = kids[1]
            raw = bytes(b[vs:ve])
            val = raw.decode("utf-16-be", "replace") if vt == 0x1E else raw.decode("utf-8", "replace")
            if oid == _OID_CN:
                res.setdefault("CN", val)
            elif oid == _OID_O:
                res.setdefault("O", val)
    return res


def cert_names(der):
    """(subject, issuer) of a DER certificate, each {"CN", "O", "der"}. Raises ValueError on a broken input."""
    b = memoryview(bytes(der))
    tag, s, e = _tlv(b, 0)
    if tag != 0x30:
        raise ValueError("not a certificate")
    tag, ts, te = _tlv(b, s)                                      # tbsCertificate
    kids = _children(b, ts, te)
    k = 1 if kids and kids[0][0] == 0xA0 else 0                    # [0] version
    # serial, signature algorithm, issuer, validity, subject
    if len(kids) < k + 5:
        raise ValueError("short tbs")
    _t, is_, ie = kids[k + 2]
    _t, ss, se = kids[k + 4]
    return _name(b, ss, se), _name(b, is_, ie)


_PUBLIC_ROOTS = {}


def _public_root_names():
    """{subject DER} and {(CN, O)} of the bundled roots (certifi; layer B's own list when certifi is missing)."""
    with _LOCK:
        if _PUBLIC_ROOTS:
            return _PUBLIC_ROOTS["der"], _PUBLIC_ROOTS["cno"]
    ders = []
    certifi_mod = _import_optional("certifi")
    if certifi_mod is not None:
        try:
            pem = open(certifi_mod.where(), encoding="ascii", errors="replace").read()
            for blk in pem.split("-----BEGIN CERTIFICATE-----")[1:]:
                body = blk.split("-----END CERTIFICATE-----")[0]
                ders.append(ssl.PEM_cert_to_DER_cert("-----BEGIN CERTIFICATE-----" + body +
                                                     "-----END CERTIFICATE-----\n"))
        except Exception:
            ders = []
    if not ders:
        b = _STATE.get("B")
        try:
            ders = list(b.get_ca_certs(binary_form=True)) if b is not None else []
        except Exception:
            ders = []
    der_set, cno = set(), set()
    for d in ders:
        try:
            subj, _iss = cert_names(d)
        except ValueError:
            continue
        der_set.add(subj["der"])
        cno.add((subj.get("CN"), subj.get("O")))
    with _LOCK:
        _PUBLIC_ROOTS.update(der=der_set, cno=cno)
    return der_set, cno


def _is_public_root(name):
    der_set, cno = _public_root_names()
    return name["der"] in der_set or (name.get("CN"), name.get("O")) in cno
