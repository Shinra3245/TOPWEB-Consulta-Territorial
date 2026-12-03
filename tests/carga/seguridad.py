"""Controles de seguridad compartidos por los scripts de carga y respaldo (T13).

- Las bases y la API del ensayo deben ser LOCALES (loopback) antes de enviar tokens o credenciales.
- Las URL con clave viajan por variables de entorno, nunca por argv (visible en `ps`), y nunca se imprimen.
- Una base con datos previos (usuarios o localidades) se rechaza: el ensayo solo usa bases recién creadas y vacías.
"""
import ipaddress
import os
import sys
from urllib.parse import urlparse


class EntornoNoSeguro(SystemExit):
    pass


def _fallar(mensaje: str):
    raise EntornoNoSeguro(f"ERROR de seguridad del ensayo: {mensaje}")


def host_es_local(host) -> bool:
    if not host:
        return False
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def exigir_url_local(url: str, que: str, esquemas=("postgresql", "postgresql+psycopg", "postgres")) -> str:
    """Devuelve la URL si apunta a loopback; si no, aborta SIN imprimirla (puede llevar clave)."""
    try:
        u = urlparse(url)
        host, esquema = u.hostname, u.scheme
    except ValueError:
        _fallar(f"{que}: no es una URL válida.")
    if esquema not in esquemas:
        _fallar(f"{que}: esquema no admitido.")
    if not host_es_local(host):
        _fallar(f"{que}: el host no es local (loopback); no se envían credenciales ni tokens.")
    return url


def exigir_base_http_local(base: str) -> str:
    u = urlparse(base)
    if u.scheme != "http" or not host_es_local(u.hostname):
        _fallar("la API del ensayo debe ser http://localhost o loopback; no se envían tokens a otro destino.")
    return base


def url_desde_entorno(nombre: str, que: str) -> str:
    """Lee una URL con clave de una variable de entorno; falla sin mostrar su valor."""
    valor = os.environ.get(nombre, "")
    if not valor:
        _fallar(f"falta la variable de entorno {nombre} ({que}).")
    return exigir_url_local(valor, que)


def rechazar_urls_en_argv(argv=None):
    """Una URL con clave en argv quedaría visible para otros procesos del equipo: se rechaza."""
    for a in (argv if argv is not None else sys.argv[1:]):
        if "://" in a:
            _fallar("las URL de base no se aceptan por argumentos; usa variables de entorno.")


def exigir_base_vacia(conexion) -> None:
    """La base del ensayo debe ser nueva: sin usuarios ni localidades previos (no se reutilizan bases existentes)."""
    from sqlalchemy import text

    for tabla in ("usuarios", "localidades"):
        if conexion.execute(text(f"select count(*) from {tabla}")).scalar():
            _fallar(f"la base ya contiene datos en {tabla}; el ensayo solo usa bases recién creadas y vacías.")
