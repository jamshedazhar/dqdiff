def test_container_args_and_connection_options():
    from e2e_lib.config import MssqlConfig
    from e2e_lib.seed_mssql import container_run_args, mssql_connection_options

    config = MssqlConfig(
        runtime="podman",
        image="mcr.microsoft.com/mssql/server:2022-latest",
        port=51433,
        database="dqdiff_e2e",
        user="sa",
        password_env="DQDIFF_MSSQL_PASSWORD",
    )
    args = container_run_args(config, "P@ssw0rd!")
    options = mssql_connection_options(config)

    assert "-p" in args and "51433:1433" in args
    assert "ACCEPT_EULA=Y" in args
    assert options["server"] == "localhost,51433"
    assert options["trust_server_certificate"] is True
    assert options["encrypt"] is True


def test_container_name_includes_run_id(monkeypatch):
    from e2e_lib.config import MssqlConfig
    from e2e_lib.seed_mssql import MssqlSeeder

    monkeypatch.setattr("e2e_lib.seed_mssql.shutil.which", lambda name: "/usr/bin/podman")
    seeder = MssqlSeeder(
        MssqlConfig(
            runtime="podman",
            image="mcr.microsoft.com/mssql/server:2022-latest",
            port=51433,
            database="dqdiff_e2e",
            user="sa",
            password_env="DQDIFF_MSSQL_PASSWORD",
        ),
        "run_123",
    )

    assert "run_123" in seeder.container


def test_bulk_insert_sql_is_linux_compatible():
    import pyarrow as pa
    from e2e_lib.seed_mssql import _bulk_insert_sql

    sql = _bulk_insert_sql("t", "t_staging", "/tmp/t.tsv", pa.schema([pa.field("id", pa.int64())]))

    assert "BULK INSERT" in sql
    assert "FIELDTERMINATOR" in sql
    assert "CODEPAGE" not in sql


def test_mssql_staging_sql_has_all_text_columns():
    import pyarrow as pa
    from e2e_lib.schema import mssql_staging_create_table_sql

    schema = pa.schema([pa.field("id", pa.int64()), pa.field("name", pa.string())])
    sql = mssql_staging_create_table_sql("stage", schema)

    assert "NVARCHAR(MAX)" in sql
    assert "[id]" in sql
    assert "[name]" in sql
