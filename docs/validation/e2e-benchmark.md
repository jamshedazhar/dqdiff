# dqdiff E2E benchmark

## Header

| key | value |
|---|---|
| run_id | 20261204_213627_832700 |
| timestamp | 2026-12-04T21:36:28 |
| git_commit | 7022599c0d76a707481dbc166bcb852201a00d61 |
| git_dirty | False |
| host | redacted |
| platform | Windows-11-10.0.26300-SP0 |
| python | 3.12.11 |
| dqdiff | 0.1.0 |
| region | ap-southeast-1 |
| datasets | ["tpch", "tpcds", "tlc", "edge"] |
| pairs | ["hive_to_paimon", "hive_to_maxcompute", "iceberg_to_paimon", "iceberg_to_maxcompute", "mssql_to_hive", "mssql_to_iceberg", "mssql_to_paimon"] |
| workers | 4 |
| target_minutes | 15 |
| runtime | {"duckdb_memory_limit": "1GB", "rss_guard_percent": 60, "threads": 4, "max_rows_per_chunk": 100000, "max_temp_bytes": "2GB"} |
| config_hash | dd3e3473aeeab8b11111c8039f566b51 |

## Preflight

| key | value |
|---|---|
| duckdb_version | 2.0.1 |
| dqdiff_version | 0.1.0 |
| extensions | {"glue": "loaded", "iceberg": "loaded", "mssql": "loaded"} |
| observed_memory_limit | 953.6 MiB |
| observed_threads | 4 |
| credential_sources | {"aws": "boto3 default chain", "aliyun": "environment or ~/.aliyun/config.json", "mssql": "generated per-run or DQDIFF_MSSQL_PASSWORD"} |
| configured_memory_limit | 1GB |
| rss_guard_percent | 60 |
| max_rows_per_chunk | 100000 |
| max_temp_bytes | 2GB |
| threads | 4 |
| total_ram_bytes | 29832400896 |

## Seeding

| system | table | rows | bytes | duration_ms | status | error |
|---|---|---|---|---|---|---|
| glue_hive | e2e_smoke | 2 | 508 | 881 | ok |  |
| glue_iceberg | e2e_smoke | 2 | 0 | 1276 | ok |  |
| dlf_paimon | e2e_smoke | 2 | 0 | 1201 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_smoke | 2 | 0 | 4915 | ok |  |
| mssql | e2e_smoke | 2 | 4 | 1711 | ok |  |
| dlf_paimon | e2e_tpch_orders | 1500 | 0 | 979 | ok |  |
| glue_hive | e2e_tpch_orders | 1500 | 49881 | 452 | ok |  |
| glue_iceberg | e2e_tpch_orders | 1500 | 0 | 1330 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_tpch_orders | 1500 | 0 | 4568 | ok |  |
| mssql | e2e_tpch_orders | 1500 | 160830 | 1660 | ok |  |
| dlf_paimon | e2e_tpch_orders_bad | 1500 | 0 | 1388 | ok |  |
| glue_hive | e2e_tpch_orders_bad | 1500 | 51665 | 464 | ok |  |
| glue_iceberg | e2e_tpch_orders_bad | 1500 | 0 | 1697 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_tpch_orders_bad | 1500 | 0 | 5016 | ok |  |
| dlf_paimon | e2e_tpcds_store_sales | 28810 | 0 | 1093 | ok |  |
| glue_hive | e2e_tpcds_store_sales | 28810 | 1294841 | 819 | ok |  |
| glue_iceberg | e2e_tpcds_store_sales | 28810 | 0 | 1656 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_tpcds_store_sales | 28810 | 0 | 9280 | ok |  |
| mssql | e2e_tpcds_store_sales | 28810 | 3923888 | 3056 | ok |  |
| dlf_paimon | e2e_tlc_trips | 10000 | 0 | 997 | ok |  |
| glue_hive | e2e_tlc_trips | 10000 | 199225 | 534 | ok |  |
| glue_iceberg | e2e_tlc_trips | 10000 | 0 | 1355 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_tlc_trips | 10000 | 0 | 5797 | ok |  |
| mssql | e2e_tlc_trips | 10000 | 1199790 | 2166 | ok |  |
| dlf_paimon | e2e_tlc_trips_bad | 10000 | 0 | 1453 | ok |  |
| glue_hive | e2e_tlc_trips_bad | 10000 | 203684 | 638 | ok |  |
| glue_iceberg | e2e_tlc_trips_bad | 10000 | 0 | 1843 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_tlc_trips_bad | 10000 | 0 | 5836 | ok |  |
| dlf_paimon | e2e_edge_types | 10000 | 0 | 1116 | ok |  |
| glue_hive | e2e_edge_types | 10000 | 319032 | 726 | ok |  |
| glue_iceberg | e2e_edge_types | 10000 | 0 | 1443 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_edge_types | 10000 | 0 | 7050 | ok |  |
| mssql | e2e_edge_types | 10000 | 0 | 10298 | ok |  |
| dlf_paimon | e2e_edge_types_bad | 10000 | 0 | 1550 | ok |  |
| glue_hive | e2e_edge_types_bad | 10000 | 331973 | 608 | ok |  |
| glue_iceberg | e2e_edge_types_bad | 10000 | 0 | 1873 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_edge_types_bad | 10000 | 0 | 8209 | ok |  |
| dlf_paimon | e2e_edge_types_dup | 10001 | 0 | 1706 | ok |  |
| glue_hive | e2e_edge_types_dup | 10001 | 322827 | 622 | ok |  |
| glue_iceberg | e2e_edge_types_dup | 10001 | 0 | 1876 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_edge_types_dup | 10001 | 0 | 7131 | ok |  |
| dlf_paimon | e2e_edge_types_renamed | 10000 | 0 | 1082 | ok |  |
| glue_hive | e2e_edge_types_renamed | 10000 | 319042 | 588 | ok |  |
| glue_iceberg | e2e_edge_types_renamed | 10000 | 0 | 1564 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_edge_types_renamed | 10000 | 0 | 7803 | ok |  |
| dlf_paimon | e2e_edge_types_schema | 10000 | 0 | 969 | ok |  |
| glue_hive | e2e_edge_types_schema | 10000 | 299538 | 590 | ok |  |
| glue_iceberg | e2e_edge_types_schema | 10000 | 0 | 1330 | ok |  |
| maxcompute | dqdiff_e2e_20261204_213627_832700_e2e_edge_types_schema | 10000 | 0 | 6425 | ok |  |

## Scenario results

| pair | dataset | case | expected | actual | pass | failure_kind | rows_scanned | chunks | identical | different | left_only | right_only | duplicate_keys | duration_ms | peak_rss_bytes | staged_bytes | exit_code | report |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hive_to_paimon | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 4046 | 171986944 | 63002 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__orders_clean.json |
| hive_to_paimon | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 4544 | 173580288 | 67399 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__orders_mismatch.json |
| hive_to_paimon | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 4067 | 170987520 | 32858 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__orders_where.json |
| hive_to_paimon | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 6547 | 213073920 | 1247025 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__store_sales_clean.json |
| hive_to_paimon | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 7024 | 211439616 | 1206478 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__store_sales_where.json |
| hive_to_paimon | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 8277 | 206729216 | 413165 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__trips_clean.json |
| hive_to_paimon | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 9277 | 217391104 | 417910 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__trips_mismatch.json |
| hive_to_paimon | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 8276 | 204369920 | 90901 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__trips_where.json |
| hive_to_paimon | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 5523 | 206643200 | 364675 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__trips_keyless.json |
| hive_to_paimon | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 6026 | 198856704 | 410044 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__types_clean.json |
| hive_to_paimon | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 7023 | 195420160 | 422336 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__types_mismatch.json |
| hive_to_paimon | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 10778 | 202424320 | 426840 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__types_composite.json |
| hive_to_paimon | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 4015 | 189902848 | 365718 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__types_keyless.json |
| hive_to_paimon | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 6525 | 189759488 | 221680 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__types_where.json |
| hive_to_paimon | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1767 | 5386240 | 0 | 2 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__types_schema.json |
| hive_to_paimon | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 8774 | 196124672 | 409482 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__types_duplicate.json |
| hive_to_paimon | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 8276 | 196579328 | 410914 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_paimon__types_column_map.json |
| hive_to_maxcompute | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 14538 | 163753984 | 62932 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__orders_clean.json |
| hive_to_maxcompute | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 18039 | 167555072 | 67331 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__orders_mismatch.json |
| hive_to_maxcompute | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 13534 | 165289984 | 32858 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__orders_where.json |
| hive_to_maxcompute | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 20044 | 171651072 | 1246201 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__store_sales_clean.json |
| hive_to_maxcompute | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 20044 | 169254912 | 1205579 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__store_sales_where.json |
| hive_to_maxcompute | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 30572 | 168083456 | 412372 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__trips_clean.json |
| hive_to_maxcompute | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 32319 | 170029056 | 422785 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__trips_mismatch.json |
| hive_to_maxcompute | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 26061 | 167411712 | 91428 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__trips_where.json |
| hive_to_maxcompute | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 15540 | 165441536 | 365338 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__trips_keyless.json |
| hive_to_maxcompute | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 17791 | 166883328 | 413709 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__types_clean.json |
| hive_to_maxcompute | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 18288 | 167616512 | 422416 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__types_mismatch.json |
| hive_to_maxcompute | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 24798 | 170864640 | 429098 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__types_composite.json |
| hive_to_maxcompute | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 7524 | 165748736 | 364602 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__types_keyless.json |
| hive_to_maxcompute | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 16035 | 168402944 | 221801 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__types_where.json |
| hive_to_maxcompute | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2268 | 5386240 | 0 | 2 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__types_schema.json |
| hive_to_maxcompute | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 18791 | 166752256 | 413733 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__types_duplicate.json |
| hive_to_maxcompute | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 18042 | 167366656 | 411989 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/hive_to_maxcompute__types_column_map.json |
| iceberg_to_paimon | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 3276 | 170913792 | 63002 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__orders_clean.json |
| iceberg_to_paimon | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 3518 | 174829568 | 67340 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__orders_mismatch.json |
| iceberg_to_paimon | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 3267 | 170913792 | 32858 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__orders_where.json |
| iceberg_to_paimon | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 5525 | 210997248 | 1246623 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__store_sales_clean.json |
| iceberg_to_paimon | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 5019 | 211611648 | 1206952 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__store_sales_where.json |
| iceberg_to_paimon | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 7021 | 218890240 | 405444 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__trips_clean.json |
| iceberg_to_paimon | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 7771 | 224227328 | 419767 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__trips_mismatch.json |
| iceberg_to_paimon | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 7272 | 202551296 | 90689 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__trips_where.json |
| iceberg_to_paimon | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 4267 | 212344832 | 364661 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__trips_keyless.json |
| iceberg_to_paimon | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4267 | 195461120 | 409263 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__types_clean.json |
| iceberg_to_paimon | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 4768 | 195682304 | 421289 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__types_mismatch.json |
| iceberg_to_paimon | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 6772 | 203186176 | 429987 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__types_composite.json |
| iceberg_to_paimon | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3015 | 192180224 | 364615 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__types_keyless.json |
| iceberg_to_paimon | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 4015 | 189538304 | 221657 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__types_where.json |
| iceberg_to_paimon | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1513 | 5390336 | 0 | 2 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__types_schema.json |
| iceberg_to_paimon | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 4267 | 202022912 | 413154 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__types_duplicate.json |
| iceberg_to_paimon | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4267 | 199979008 | 409485 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_paimon__types_column_map.json |
| iceberg_to_maxcompute | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 13533 | 164249600 | 62932 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__orders_clean.json |
| iceberg_to_maxcompute | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 14285 | 167641088 | 67331 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__orders_mismatch.json |
| iceberg_to_maxcompute | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 11282 | 164388864 | 32858 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__orders_where.json |
| iceberg_to_maxcompute | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 21047 | 169050112 | 1245080 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__store_sales_clean.json |
| iceberg_to_maxcompute | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 21292 | 176267264 | 1205635 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__store_sales_where.json |
| iceberg_to_maxcompute | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 30810 | 169521152 | 413596 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__trips_clean.json |
| iceberg_to_maxcompute | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 29821 | 169635840 | 422785 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__trips_mismatch.json |
| iceberg_to_maxcompute | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 26806 | 167542784 | 91428 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__trips_where.json |
| iceberg_to_maxcompute | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 14536 | 166473728 | 365338 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__trips_keyless.json |
| iceberg_to_maxcompute | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 16784 | 165687296 | 413709 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__types_clean.json |
| iceberg_to_maxcompute | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 18797 | 168910848 | 422416 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__types_mismatch.json |
| iceberg_to_maxcompute | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 29812 | 170340352 | 429098 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__types_composite.json |
| iceberg_to_maxcompute | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 7775 | 165330944 | 364602 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__types_keyless.json |
| iceberg_to_maxcompute | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 15539 | 167497728 | 222156 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__types_where.json |
| iceberg_to_maxcompute | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2264 | 5390336 | 0 | 2 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__types_schema.json |
| iceberg_to_maxcompute | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 16541 | 170426368 | 413733 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__types_duplicate.json |
| iceberg_to_maxcompute | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 15542 | 166567936 | 413296 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/iceberg_to_maxcompute__types_column_map.json |
| mssql_to_hive | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 2267 | 155631616 | 62932 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__orders_clean.json |
| mssql_to_hive | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 2014 | 160206848 | 67340 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__orders_mismatch.json |
| mssql_to_hive | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 2013 | 155754496 | 32858 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__orders_where.json |
| mssql_to_hive | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 5269 | 165683200 | 1244476 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__store_sales_clean.json |
| mssql_to_hive | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 5520 | 161943552 | 1205034 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__store_sales_where.json |
| mssql_to_hive | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 5521 | 160026624 | 413993 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__trips_clean.json |
| mssql_to_hive | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 5520 | 161607680 | 423006 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__trips_mismatch.json |
| mssql_to_hive | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 2513 | 159244288 | 91231 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__trips_where.json |
| mssql_to_hive | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3015 | 156880896 | 364693 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__trips_keyless.json |
| mssql_to_hive | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 3516 | 159092736 | 413206 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__types_clean.json |
| mssql_to_hive | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 4022 | 160083968 | 421744 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__types_mismatch.json |
| mssql_to_hive | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 3767 | 164077568 | 428832 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__types_composite.json |
| mssql_to_hive | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 2513 | 159518720 | 365096 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__types_keyless.json |
| mssql_to_hive | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 2518 | 158183424 | 222764 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__types_where.json |
| mssql_to_hive | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1513 | 5382144 | 0 | 2 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__types_schema.json |
| mssql_to_hive | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 3015 | 159260672 | 413210 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__types_duplicate.json |
| mssql_to_hive | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 3264 | 158887936 | 413526 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_hive__types_column_map.json |
| mssql_to_iceberg | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 2516 | 156090368 | 62932 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__orders_clean.json |
| mssql_to_iceberg | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 2770 | 160477184 | 67340 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__orders_mismatch.json |
| mssql_to_iceberg | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 2263 | 155836416 | 32858 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__orders_where.json |
| mssql_to_iceberg | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 5518 | 163942400 | 1244476 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__store_sales_clean.json |
| mssql_to_iceberg | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 7026 | 160624640 | 1205034 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__store_sales_where.json |
| mssql_to_iceberg | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 5524 | 160968704 | 413993 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__trips_clean.json |
| mssql_to_iceberg | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 4019 | 163475456 | 423006 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__trips_mismatch.json |
| mssql_to_iceberg | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 2767 | 155807744 | 91231 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__trips_where.json |
| mssql_to_iceberg | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 4267 | 161800192 | 364693 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__trips_keyless.json |
| mssql_to_iceberg | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4270 | 157220864 | 413206 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__types_clean.json |
| mssql_to_iceberg | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 3517 | 162848768 | 421700 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__types_mismatch.json |
| mssql_to_iceberg | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 4016 | 164352000 | 428832 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__types_composite.json |
| mssql_to_iceberg | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3016 | 158158848 | 365096 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__types_keyless.json |
| mssql_to_iceberg | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 3013 | 159453184 | 222764 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__types_where.json |
| mssql_to_iceberg | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1519 | 5394432 | 0 | 2 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__types_schema.json |
| mssql_to_iceberg | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 4024 | 160321536 | 413210 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__types_duplicate.json |
| mssql_to_iceberg | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4015 | 158908416 | 413526 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_iceberg__types_column_map.json |
| mssql_to_paimon | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 2266 | 159813632 | 63002 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__orders_clean.json |
| mssql_to_paimon | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 2517 | 164556800 | 67399 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__orders_mismatch.json |
| mssql_to_paimon | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 2767 | 160075776 | 32858 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__orders_where.json |
| mssql_to_paimon | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 7526 | 208437248 | 1246105 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__store_sales_clean.json |
| mssql_to_paimon | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 9780 | 201662464 | 1207272 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__store_sales_where.json |
| mssql_to_paimon | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 9527 | 195682304 | 410905 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__trips_clean.json |
| mssql_to_paimon | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 9526 | 198078464 | 418340 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__trips_mismatch.json |
| mssql_to_paimon | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 7773 | 186716160 | 90492 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__trips_where.json |
| mssql_to_paimon | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 5270 | 196415488 | 364162 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__trips_keyless.json |
| mssql_to_paimon | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4778 | 187736064 | 406491 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__types_clean.json |
| mssql_to_paimon | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 5772 | 187899904 | 422581 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__types_mismatch.json |
| mssql_to_paimon | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 6272 | 189259776 | 422902 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__types_composite.json |
| mssql_to_paimon | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3768 | 174657536 | 364591 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__types_keyless.json |
| mssql_to_paimon | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 4520 | 178470912 | 222080 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__types_where.json |
| mssql_to_paimon | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1517 | 5390336 | 0 | 2 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__types_schema.json |
| mssql_to_paimon | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 4520 | 190140416 | 413147 | 1 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__types_duplicate.json |
| mssql_to_paimon | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4519 | 176779264 | 412246 | 0 | .dqdiff-e2e/runs/20261204_213627_832700/reports/mssql_to_paimon__types_column_map.json |

## Memory proof

| pair | case | configured_limit | observed_limit | rss_guard_percent | peak_rss_bytes | pass |
|---|---|---|---|---|---|---|
| hive_to_paimon | orders_clean | 1GB | 1GB | 60 | 171986944 | True |
| hive_to_paimon | orders_mismatch | 1GB | 1GB | 60 | 173580288 | True |
| hive_to_paimon | orders_where | 1GB | 1GB | 60 | 170987520 | True |
| hive_to_paimon | store_sales_clean | 1GB | 1GB | 60 | 213073920 | True |
| hive_to_paimon | store_sales_where | 1GB | 1GB | 60 | 211439616 | True |
| hive_to_paimon | trips_clean | 1GB | 1GB | 60 | 206729216 | True |
| hive_to_paimon | trips_mismatch | 1GB | 1GB | 60 | 217391104 | True |
| hive_to_paimon | trips_where | 1GB | 1GB | 60 | 204369920 | True |
| hive_to_paimon | trips_keyless | 1GB | 1GB | 60 | 206643200 | True |
| hive_to_paimon | types_clean | 1GB | 1GB | 60 | 198856704 | True |
| hive_to_paimon | types_mismatch | 1GB | 1GB | 60 | 195420160 | True |
| hive_to_paimon | types_composite | 1GB | 1GB | 60 | 202424320 | True |
| hive_to_paimon | types_keyless | 1GB | 1GB | 60 | 189902848 | True |
| hive_to_paimon | types_where | 1GB | 1GB | 60 | 189759488 | True |
| hive_to_paimon | types_schema | 1GB | 1GB | 60 | 5386240 | True |
| hive_to_paimon | types_duplicate | 1GB | 1GB | 60 | 196124672 | True |
| hive_to_paimon | types_column_map | 1GB | 1GB | 60 | 196579328 | True |
| hive_to_maxcompute | orders_clean | 1GB | 1GB | 60 | 163753984 | True |
| hive_to_maxcompute | orders_mismatch | 1GB | 1GB | 60 | 167555072 | True |
| hive_to_maxcompute | orders_where | 1GB | 1GB | 60 | 165289984 | True |
| hive_to_maxcompute | store_sales_clean | 1GB | 1GB | 60 | 171651072 | True |
| hive_to_maxcompute | store_sales_where | 1GB | 1GB | 60 | 169254912 | True |
| hive_to_maxcompute | trips_clean | 1GB | 1GB | 60 | 168083456 | True |
| hive_to_maxcompute | trips_mismatch | 1GB | 1GB | 60 | 170029056 | True |
| hive_to_maxcompute | trips_where | 1GB | 1GB | 60 | 167411712 | True |
| hive_to_maxcompute | trips_keyless | 1GB | 1GB | 60 | 165441536 | True |
| hive_to_maxcompute | types_clean | 1GB | 1GB | 60 | 166883328 | True |
| hive_to_maxcompute | types_mismatch | 1GB | 1GB | 60 | 167616512 | True |
| hive_to_maxcompute | types_composite | 1GB | 1GB | 60 | 170864640 | True |
| hive_to_maxcompute | types_keyless | 1GB | 1GB | 60 | 165748736 | True |
| hive_to_maxcompute | types_where | 1GB | 1GB | 60 | 168402944 | True |
| hive_to_maxcompute | types_schema | 1GB | 1GB | 60 | 5386240 | True |
| hive_to_maxcompute | types_duplicate | 1GB | 1GB | 60 | 166752256 | True |
| hive_to_maxcompute | types_column_map | 1GB | 1GB | 60 | 167366656 | True |
| iceberg_to_paimon | orders_clean | 1GB | 1GB | 60 | 170913792 | True |
| iceberg_to_paimon | orders_mismatch | 1GB | 1GB | 60 | 174829568 | True |
| iceberg_to_paimon | orders_where | 1GB | 1GB | 60 | 170913792 | True |
| iceberg_to_paimon | store_sales_clean | 1GB | 1GB | 60 | 210997248 | True |
| iceberg_to_paimon | store_sales_where | 1GB | 1GB | 60 | 211611648 | True |
| iceberg_to_paimon | trips_clean | 1GB | 1GB | 60 | 218890240 | True |
| iceberg_to_paimon | trips_mismatch | 1GB | 1GB | 60 | 224227328 | True |
| iceberg_to_paimon | trips_where | 1GB | 1GB | 60 | 202551296 | True |
| iceberg_to_paimon | trips_keyless | 1GB | 1GB | 60 | 212344832 | True |
| iceberg_to_paimon | types_clean | 1GB | 1GB | 60 | 195461120 | True |
| iceberg_to_paimon | types_mismatch | 1GB | 1GB | 60 | 195682304 | True |
| iceberg_to_paimon | types_composite | 1GB | 1GB | 60 | 203186176 | True |
| iceberg_to_paimon | types_keyless | 1GB | 1GB | 60 | 192180224 | True |
| iceberg_to_paimon | types_where | 1GB | 1GB | 60 | 189538304 | True |
| iceberg_to_paimon | types_schema | 1GB | 1GB | 60 | 5390336 | True |
| iceberg_to_paimon | types_duplicate | 1GB | 1GB | 60 | 202022912 | True |
| iceberg_to_paimon | types_column_map | 1GB | 1GB | 60 | 199979008 | True |
| iceberg_to_maxcompute | orders_clean | 1GB | 1GB | 60 | 164249600 | True |
| iceberg_to_maxcompute | orders_mismatch | 1GB | 1GB | 60 | 167641088 | True |
| iceberg_to_maxcompute | orders_where | 1GB | 1GB | 60 | 164388864 | True |
| iceberg_to_maxcompute | store_sales_clean | 1GB | 1GB | 60 | 169050112 | True |
| iceberg_to_maxcompute | store_sales_where | 1GB | 1GB | 60 | 176267264 | True |
| iceberg_to_maxcompute | trips_clean | 1GB | 1GB | 60 | 169521152 | True |
| iceberg_to_maxcompute | trips_mismatch | 1GB | 1GB | 60 | 169635840 | True |
| iceberg_to_maxcompute | trips_where | 1GB | 1GB | 60 | 167542784 | True |
| iceberg_to_maxcompute | trips_keyless | 1GB | 1GB | 60 | 166473728 | True |
| iceberg_to_maxcompute | types_clean | 1GB | 1GB | 60 | 165687296 | True |
| iceberg_to_maxcompute | types_mismatch | 1GB | 1GB | 60 | 168910848 | True |
| iceberg_to_maxcompute | types_composite | 1GB | 1GB | 60 | 170340352 | True |
| iceberg_to_maxcompute | types_keyless | 1GB | 1GB | 60 | 165330944 | True |
| iceberg_to_maxcompute | types_where | 1GB | 1GB | 60 | 167497728 | True |
| iceberg_to_maxcompute | types_schema | 1GB | 1GB | 60 | 5390336 | True |
| iceberg_to_maxcompute | types_duplicate | 1GB | 1GB | 60 | 170426368 | True |
| iceberg_to_maxcompute | types_column_map | 1GB | 1GB | 60 | 166567936 | True |
| mssql_to_hive | orders_clean | 1GB | 1GB | 60 | 155631616 | True |
| mssql_to_hive | orders_mismatch | 1GB | 1GB | 60 | 160206848 | True |
| mssql_to_hive | orders_where | 1GB | 1GB | 60 | 155754496 | True |
| mssql_to_hive | store_sales_clean | 1GB | 1GB | 60 | 165683200 | True |
| mssql_to_hive | store_sales_where | 1GB | 1GB | 60 | 161943552 | True |
| mssql_to_hive | trips_clean | 1GB | 1GB | 60 | 160026624 | True |
| mssql_to_hive | trips_mismatch | 1GB | 1GB | 60 | 161607680 | True |
| mssql_to_hive | trips_where | 1GB | 1GB | 60 | 159244288 | True |
| mssql_to_hive | trips_keyless | 1GB | 1GB | 60 | 156880896 | True |
| mssql_to_hive | types_clean | 1GB | 1GB | 60 | 159092736 | True |
| mssql_to_hive | types_mismatch | 1GB | 1GB | 60 | 160083968 | True |
| mssql_to_hive | types_composite | 1GB | 1GB | 60 | 164077568 | True |
| mssql_to_hive | types_keyless | 1GB | 1GB | 60 | 159518720 | True |
| mssql_to_hive | types_where | 1GB | 1GB | 60 | 158183424 | True |
| mssql_to_hive | types_schema | 1GB | 1GB | 60 | 5382144 | True |
| mssql_to_hive | types_duplicate | 1GB | 1GB | 60 | 159260672 | True |
| mssql_to_hive | types_column_map | 1GB | 1GB | 60 | 158887936 | True |
| mssql_to_iceberg | orders_clean | 1GB | 1GB | 60 | 156090368 | True |
| mssql_to_iceberg | orders_mismatch | 1GB | 1GB | 60 | 160477184 | True |
| mssql_to_iceberg | orders_where | 1GB | 1GB | 60 | 155836416 | True |
| mssql_to_iceberg | store_sales_clean | 1GB | 1GB | 60 | 163942400 | True |
| mssql_to_iceberg | store_sales_where | 1GB | 1GB | 60 | 160624640 | True |
| mssql_to_iceberg | trips_clean | 1GB | 1GB | 60 | 160968704 | True |
| mssql_to_iceberg | trips_mismatch | 1GB | 1GB | 60 | 163475456 | True |
| mssql_to_iceberg | trips_where | 1GB | 1GB | 60 | 155807744 | True |
| mssql_to_iceberg | trips_keyless | 1GB | 1GB | 60 | 161800192 | True |
| mssql_to_iceberg | types_clean | 1GB | 1GB | 60 | 157220864 | True |
| mssql_to_iceberg | types_mismatch | 1GB | 1GB | 60 | 162848768 | True |
| mssql_to_iceberg | types_composite | 1GB | 1GB | 60 | 164352000 | True |
| mssql_to_iceberg | types_keyless | 1GB | 1GB | 60 | 158158848 | True |
| mssql_to_iceberg | types_where | 1GB | 1GB | 60 | 159453184 | True |
| mssql_to_iceberg | types_schema | 1GB | 1GB | 60 | 5394432 | True |
| mssql_to_iceberg | types_duplicate | 1GB | 1GB | 60 | 160321536 | True |
| mssql_to_iceberg | types_column_map | 1GB | 1GB | 60 | 158908416 | True |
| mssql_to_paimon | orders_clean | 1GB | 1GB | 60 | 159813632 | True |
| mssql_to_paimon | orders_mismatch | 1GB | 1GB | 60 | 164556800 | True |
| mssql_to_paimon | orders_where | 1GB | 1GB | 60 | 160075776 | True |
| mssql_to_paimon | store_sales_clean | 1GB | 1GB | 60 | 208437248 | True |
| mssql_to_paimon | store_sales_where | 1GB | 1GB | 60 | 201662464 | True |
| mssql_to_paimon | trips_clean | 1GB | 1GB | 60 | 195682304 | True |
| mssql_to_paimon | trips_mismatch | 1GB | 1GB | 60 | 198078464 | True |
| mssql_to_paimon | trips_where | 1GB | 1GB | 60 | 186716160 | True |
| mssql_to_paimon | trips_keyless | 1GB | 1GB | 60 | 196415488 | True |
| mssql_to_paimon | types_clean | 1GB | 1GB | 60 | 187736064 | True |
| mssql_to_paimon | types_mismatch | 1GB | 1GB | 60 | 187899904 | True |
| mssql_to_paimon | types_composite | 1GB | 1GB | 60 | 189259776 | True |
| mssql_to_paimon | types_keyless | 1GB | 1GB | 60 | 174657536 | True |
| mssql_to_paimon | types_where | 1GB | 1GB | 60 | 178470912 | True |
| mssql_to_paimon | types_schema | 1GB | 1GB | 60 | 5390336 | True |
| mssql_to_paimon | types_duplicate | 1GB | 1GB | 60 | 190140416 | True |
| mssql_to_paimon | types_column_map | 1GB | 1GB | 60 | 176779264 | True |

## Coverage

| key | value |
|---|---|
| aws_hive | {"source": 34, "destination": 17} |
| dlf_paimon | {"source": 0, "destination": 51} |
| maxcompute | {"source": 0, "destination": 34} |
| aws_iceberg | {"source": 34, "destination": 17} |
| mssql | {"source": 51, "destination": 0} |

## Cleanup

| resource | action | status | error |
|---|---|---|---|
| mssql | cleanup | ok |  |
| maxcompute | cleanup | ok |  |
| paimon | cleanup | ok |  |
| aws | cleanup | ok |  |

## Totals

| key | value |
|---|---|
| passed | 119 |
| failed | 0 |
| seed_ok | 49 |
| seed_failed | 0 |
| duration_ms | 1025737 |
| max_peak_rss_bytes | 224227328 |
| staged_bytes | 46039789 |
| workers | 4 |
| wall_clock_ms | 436283 |
| target_minutes | 15 |
| within_target | True |
| kept | False |

## Machine-readable data

Full per-run data: [`e2e-benchmark.json`](e2e-benchmark.json)
