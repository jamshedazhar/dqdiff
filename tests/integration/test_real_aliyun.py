import os

import pytest

from dqdiff.connectors.catalog import connector_rows

pytestmark = pytest.mark.real_aliyun


def _enabled() -> bool:
    return os.environ.get("DQDIFF_REAL_ALIYUN") == "1"


def _catalog() -> str | None:
    return os.environ.get("DQDIFF_PAIMON_CATALOG")


def test_tools_report_ready():
    if not _enabled():
        pytest.skip("set DQDIFF_REAL_ALIYUN=1 to run Aliyun validation")

    rows = connector_rows(set(), lambda name: True)
    status = {name: state for name, _, state, _ in rows}

    assert status["paimon"] == "ready"
    assert status["maxcompute"] == "ready"


def test_paimon_catalog_is_reachable():
    if not _enabled():
        pytest.skip("set DQDIFF_REAL_ALIYUN=1 to run Aliyun validation")
    catalog = _catalog()
    if not catalog:
        pytest.skip("set DQDIFF_PAIMON_CATALOG to a disposable DLF catalog")

    from dqdiff.config.models import ConnectionConfig
    from dqdiff.connectors.paimon.connector import PaimonConnector

    connector = PaimonConnector(
        ConnectionConfig(
            type="paimon",
            options={
                "region": os.environ.get("DQDIFF_PAIMON_REGION", "ap-southeast-1"),
                "catalog": catalog,
                "endpoint": os.environ.get(
                    "DQDIFF_PAIMON_ENDPOINT", "dlfnext.ap-southeast-1.aliyuncs.com"
                ),
            },
        ),
        {
            "access_key_id": os.environ["ALIBABA_CLOUD_ACCESS_KEY_ID"],
            "access_key_secret": os.environ["ALIBABA_CLOUD_ACCESS_KEY_SECRET"],
        },
    )
    connector.connect()
    try:
        assert connector.execute_arrow("SELECT 1 AS value").read_all().num_rows == 1
    finally:
        connector.close()
