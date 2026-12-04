import datetime as dt
import ipaddress
import os
import subprocess
import time
from pathlib import Path

import pytest

from dqdiff.config.models import ConnectionConfig
from dqdiff.connectors.mssql.connector import MSSQLConnector
from dqdiff.connectors.mysql.connector import MySQLConnector
from dqdiff.connectors.postgres.connector import PostgresConnector

REAL_DB = os.environ.get("DQDIFF_REAL_DB") == "1"
pytestmark = [
    pytest.mark.real_db,
    pytest.mark.skipif(not REAL_DB, reason="set DQDIFF_REAL_DB=1 to run real database tests"),
]


def _podman(*args: str, input_text: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["podman", *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        input=input_text,
    )


def _remove(name: str) -> None:
    subprocess.run(["podman", "rm", "-f", name], capture_output=True)


def _wait(description: str, probe, timeout: float = 180.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if probe():
                return
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError(f"timed out waiting for {description}")


def _certificates(directory: Path) -> None:
    pytest.importorskip("cryptography")
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    now = dt.datetime.now(dt.UTC)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "dqdiff test CA")])
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=1))
        .not_valid_after(now + dt.timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(ca_key, hashes.SHA256())
    )
    server_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    server_cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")]))
        .issuer_name(ca_name)
        .public_key(server_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(days=1))
        .not_valid_after(now + dt.timedelta(days=1))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),
            critical=False,
        )
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    (directory / "ca.crt").write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    (directory / "server.crt").write_bytes(server_cert.public_bytes(serialization.Encoding.PEM))
    (directory / "server.key").write_bytes(
        server_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )


def test_postgres_tls_verified_connection(tmp_path: Path):
    name = "dqdiff-it-postgres-tls"
    _remove(name)
    certs = tmp_path / "certs"
    certs.mkdir()
    _certificates(certs)
    command = (
        "cp /certs/ca.crt /certs/server.crt /certs/server.key /var/lib/postgresql/ && "
        "chown postgres:postgres /var/lib/postgresql/ca.crt /var/lib/postgresql/server.crt "
        "/var/lib/postgresql/server.key && "
        "chmod 600 /var/lib/postgresql/server.key && "
        "exec /usr/local/bin/docker-entrypoint.sh postgres "
        "-c ssl=on -c ssl_cert_file=/var/lib/postgresql/server.crt "
        "-c ssl_key_file=/var/lib/postgresql/server.key "
        "-c ssl_ca_file=/var/lib/postgresql/ca.crt"
    )
    try:
        _podman(
            "run",
            "-d",
            "--name",
            name,
            "-e",
            "POSTGRES_PASSWORD=secret",
            "-e",
            "POSTGRES_DB=dqdiff",
            "-p",
            "55433:5432",
            "-v",
            f"{certs}:/certs:ro",
            "--entrypoint",
            "bash",
            "docker.io/library/postgres:17-alpine",
            "-c",
            command,
        )
        _wait(
            "postgres TLS",
            lambda: _podman("exec", name, "pg_isready", "-U", "postgres", "-d", "dqdiff").returncode == 0,
        )
        connector = PostgresConnector(
            ConnectionConfig(
                type="postgres",
                options={
                    "host": "localhost",
                    "port": 55433,
                    "database": "dqdiff",
                    "user": "postgres",
                    "sslmode": "verify-full",
                    "sslrootcert": str(certs / "ca.crt"),
                },
            ),
            {"password": "secret"},
        )
        try:
            connector.connect()
            assert connector.execute_arrow("SELECT 1 AS value").read_all().to_pylist() == [{"value": 1}]
        finally:
            connector.close()

        unverified = PostgresConnector(
            ConnectionConfig(
                type="postgres",
                options={
                    "host": "localhost",
                    "port": 55433,
                    "database": "dqdiff",
                    "user": "postgres",
                    "sslmode": "verify-full",
                },
            ),
            {"password": "secret"},
        )
        with pytest.raises(Exception, match=r"root certificate|server certificate"):
            unverified.connect()
    finally:
        _remove(name)


def test_mysql_tls_verified_connection(tmp_path: Path):
    name = "dqdiff-it-mysql-tls"
    _remove(name)
    try:
        _podman(
            "run",
            "-d",
            "--name",
            name,
            "-e",
            "MYSQL_ROOT_PASSWORD=secret",
            "-e",
            "MYSQL_DATABASE=dqdiff",
            "-p",
            "53307:3306",
            "docker.io/library/mysql:8.4",
        )
        _wait(
            "mysql TLS",
            lambda: _podman("exec", name, "mysql", "-uroot", "-psecret", "-e", "SELECT 1").returncode == 0,
        )
        ca = tmp_path / "ca.pem"
        _podman("cp", f"{name}:/var/lib/mysql/ca.pem", str(ca))
        connector = MySQLConnector(
            ConnectionConfig(
                type="mysql",
                options={
                    "host": "localhost",
                    "port": 53307,
                    "database": "dqdiff",
                    "user": "root",
                    "ssl_mode": "verify_identity",
                    "ssl_ca": str(ca),
                },
            ),
            {"password": "secret"},
        )
        try:
            connector.connect()
            assert connector.execute_arrow("SELECT 1 AS value").read_all().to_pylist() == [{"value": 1}]
        finally:
            connector.close()
    finally:
        _remove(name)


def test_mssql_tls_rejects_untrusted_certificate(tmp_path: Path):
    name = "dqdiff-it-mssql-tls"
    password = "Dqdiff!Passw0rd"
    _remove(name)
    try:
        _podman(
            "run",
            "-d",
            "--name",
            name,
            "-e",
            "ACCEPT_EULA=Y",
            "-e",
            f"MSSQL_SA_PASSWORD={password}",
            "-e",
            "MSSQL_PID=Developer",
            "-p",
            "51434:1433",
            "mcr.microsoft.com/mssql/server:2022-latest",
        )

        def ready() -> bool:
            script = f"/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P '{password}' -C -Q 'SELECT 1'"
            return _podman("exec", name, "bash", "-lc", script).returncode == 0

        _wait("mssql TLS", ready, timeout=240)
        options = {
            "server": "localhost,51434",
            "database": "master",
            "user": "sa",
            "encrypt": True,
        }
        untrusted = MSSQLConnector(
            ConnectionConfig(
                type="mssql",
                options={**options, "trust_server_certificate": False},
            ),
            {"password": password},
        )
        with pytest.raises(Exception, match=r"certificate verification|self-signed"):
            untrusted.connect()

        trusted = MSSQLConnector(
            ConnectionConfig(
                type="mssql",
                options={**options, "trust_server_certificate": True},
            ),
            {"password": password},
        )
        try:
            trusted.connect()
            assert trusted.execute_arrow("SELECT 1 AS value").read_all().to_pylist() == [{"value": 1}]
        finally:
            trusted.close()
    finally:
        _remove(name)
