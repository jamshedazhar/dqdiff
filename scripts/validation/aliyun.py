import json
import os
from pathlib import Path

from alibabacloud_dlfnext20250310 import models
from alibabacloud_dlfnext20250310.client import Client
from alibabacloud_tea_openapi import models as open_api_models

REGION = os.environ.get("DQDIFF_ALIYUN_REGION", "ap-southeast-1")
ENDPOINT = f"dlfnext.{REGION}.aliyuncs.com"


def credentials() -> tuple[str, str]:
    profile = json.loads((Path.home() / ".aliyun/config.json").read_text(encoding="utf-8"))
    current = profile["current"]
    entry = next(item for item in profile["profiles"] if item["name"] == current)
    return entry["access_key_id"], entry["access_key_secret"]


def dlf_client() -> Client:
    access_key_id, access_key_secret = credentials()
    return Client(
        open_api_models.Config(
            access_key_id=access_key_id,
            access_key_secret=access_key_secret,
            region_id=REGION,
            endpoint=ENDPOINT,
        )
    )


def main() -> int:
    client = dlf_client()
    catalogs = client.list_catalogs(models.ListCatalogsRequest()).body.catalogs or []
    print(f"dlf catalogs: {[catalog.name for catalog in catalogs]}")
    if not catalogs:
        try:
            client.create_catalog(
                models.CreateCatalogRequest(
                    name="dqdiff_validation",
                    type="PAIMON",
                    is_shared=False,
                    options={},
                )
            )
        except Exception as exc:
            print(f"dlf blocked: {exc}")
            print("record: no DLF catalog exists and the RAM user cannot create one")
        else:
            print("created disposable DLF catalog dqdiff_validation")
            client.drop_catalog(models.DropCatalogRequest(catalog_id="dqdiff_validation"))
            print("dropped disposable DLF catalog")

    try:
        import odps

        access_key_id, access_key_secret = credentials()
        project = odps.ODPS(
            access_id=access_key_id,
            secret_access_key=access_key_secret,
            project=os.environ.get("DQDIFF_MAXCOMPUTE_PROJECT", "dqdiff_validation"),
            endpoint=os.environ.get(
                "DQDIFF_MAXCOMPUTE_ENDPOINT",
                "https://service.ap-southeast-1.maxcompute.aliyun.com/api",
            ),
        )
        print(f"maxcompute projects: {[item.name for item in project.list_projects()]}")
    except Exception as exc:
        print(f"maxcompute blocked: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
