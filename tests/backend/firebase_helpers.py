"""Tokens Firebase SIMULADOS: firmados localmente con una clave RSA generada en la prueba.

No hay proyecto Firebase, red ni credenciales. Sirven para ejercitar la lógica de verificación
(firma, aud, iss, exp...), no para demostrar compatibilidad con los tokens reales de Google.
"""

from __future__ import annotations

import datetime as dt
import time

import jwt
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

PROJECT_ID = "proyecto-prueba-topweb"
KID = "kid-prueba-1"


def _make_key_and_cert():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "prueba-local")])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name).issuer_name(name).public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=1)).not_valid_after(now + dt.timedelta(days=1))
        .sign(key, hashes.SHA256())
    )
    return key, cert.public_bytes(serialization.Encoding.PEM).decode()


KEY, CERT_PEM = _make_key_and_cert()
OTHER_KEY, _ = _make_key_and_cert()


class FakeCertificates:
    def __init__(self, certs=None, fail=False):
        self.certs = {KID: CERT_PEM} if certs is None else certs
        self.fail = fail

    def get_certificates(self):
        from app.core.auth import AuthUnavailable

        if self.fail:
            raise AuthUnavailable("simulado")
        return self.certs


def make_token(uid="uid-1", *, key=KEY, kid=KID, alg="RS256", aud=PROJECT_ID, iss=None, exp_delta=3600,
               iat_delta=-10, extra=None, drop=()):
    now = int(time.time())
    claims = {
        "iss": iss if iss is not None else f"https://securetoken.google.com/{PROJECT_ID}",
        "aud": aud, "sub": uid, "iat": now + iat_delta, "exp": now + exp_delta, "auth_time": now - 20,
        "email": "x@example.com",
    }
    claims.update(extra or {})
    for k in drop:
        claims.pop(k, None)
    return jwt.encode(claims, key, algorithm=alg, headers={"kid": kid})
