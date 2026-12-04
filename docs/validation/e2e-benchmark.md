# dqdiff E2E benchmark

## Header

| key | value |
|---|---|
| run_id | 20261204_203411_76c161 |
| timestamp | 2026-12-04T20:34:12 |
| git_commit | 16525ec381250aa409a254acddf5860adce04345 |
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
| git_dirty | True |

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
| glue_hive | e2e_smoke | 2 | 508 | 1172 | ok |  |
| glue_iceberg | e2e_smoke | 2 | 0 | 1625 | ok |  |
| dlf_paimon | e2e_smoke | 2 | 0 | 1034 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_smoke | 2 | 0 | 6530 | ok |  |
| mssql | e2e_smoke | 2 | 4 | 1725 | ok |  |
| dlf_paimon | e2e_tpch_orders | 1500 | 0 | 861 | ok |  |
| glue_hive | e2e_tpch_orders | 1500 | 49881 | 445 | ok |  |
| glue_iceberg | e2e_tpch_orders | 1500 | 0 | 1247 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_tpch_orders | 1500 | 0 | 5224 | ok |  |
| mssql | e2e_tpch_orders | 1500 | 160830 | 1827 | ok |  |
| dlf_paimon | e2e_tpch_orders_bad | 1500 | 0 | 1333 | ok |  |
| glue_hive | e2e_tpch_orders_bad | 1500 | 51665 | 454 | ok |  |
| glue_iceberg | e2e_tpch_orders_bad | 1500 | 0 | 2382 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_tpch_orders_bad | 1500 | 0 | 6650 | ok |  |
| dlf_paimon | e2e_tpcds_store_sales | 28810 | 0 | 1196 | ok |  |
| glue_hive | e2e_tpcds_store_sales | 28810 | 1294841 | 720 | ok |  |
| glue_iceberg | e2e_tpcds_store_sales | 28810 | 0 | 1656 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_tpcds_store_sales | 28810 | 0 | 9339 | ok |  |
| mssql | e2e_tpcds_store_sales | 28810 | 3923888 | 3256 | ok |  |
| dlf_paimon | e2e_tlc_trips | 10000 | 0 | 742 | ok |  |
| glue_hive | e2e_tlc_trips | 10000 | 199225 | 455 | ok |  |
| glue_iceberg | e2e_tlc_trips | 10000 | 0 | 1278 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_tlc_trips | 10000 | 0 | 4839 | ok |  |
| mssql | e2e_tlc_trips | 10000 | 1199790 | 2061 | ok |  |
| dlf_paimon | e2e_tlc_trips_bad | 10000 | 0 | 1895 | ok |  |
| glue_hive | e2e_tlc_trips_bad | 10000 | 203684 | 487 | ok |  |
| glue_iceberg | e2e_tlc_trips_bad | 10000 | 0 | 1712 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_tlc_trips_bad | 10000 | 0 | 4708 | ok |  |
| dlf_paimon | e2e_edge_types | 10000 | 0 | 778 | ok |  |
| glue_hive | e2e_edge_types | 10000 | 319032 | 536 | ok |  |
| glue_iceberg | e2e_edge_types | 10000 | 0 | 1264 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_edge_types | 10000 | 0 | 86734 | ok |  |
| mssql | e2e_edge_types | 10000 | 0 | 9817 | ok |  |
| dlf_paimon | e2e_edge_types_bad | 10000 | 0 | 1667 | ok |  |
| glue_hive | e2e_edge_types_bad | 10000 | 331973 | 969 | ok |  |
| glue_iceberg | e2e_edge_types_bad | 10000 | 0 | 1712 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_edge_types_bad | 10000 | 0 | 6277 | ok |  |
| dlf_paimon | e2e_edge_types_dup | 10001 | 0 | 2568 | ok |  |
| glue_hive | e2e_edge_types_dup | 10001 | 322827 | 518 | ok |  |
| glue_iceberg | e2e_edge_types_dup | 10001 | 0 | 1759 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_edge_types_dup | 10001 | 0 | 5531 | ok |  |
| dlf_paimon | e2e_edge_types_renamed | 10000 | 0 | 815 | ok |  |
| glue_hive | e2e_edge_types_renamed | 10000 | 319042 | 549 | ok |  |
| glue_iceberg | e2e_edge_types_renamed | 10000 | 0 | 1219 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_edge_types_renamed | 10000 | 0 | 6629 | ok |  |
| dlf_paimon | e2e_edge_types_schema | 10000 | 0 | 1638 | ok |  |
| glue_hive | e2e_edge_types_schema | 10000 | 299538 | 529 | ok |  |
| glue_iceberg | e2e_edge_types_schema | 10000 | 0 | 1365 | ok |  |
| maxcompute | dqdiff_e2e_20261204_203411_76c161_e2e_edge_types_schema | 10000 | 0 | 6758 | ok |  |

## Scenario results

| pair | dataset | case | expected | actual | pass | failure_kind | rows_scanned | chunks | identical | different | left_only | right_only | duplicate_keys | duration_ms | peak_rss_bytes | staged_bytes | exit_code | report |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hive_to_paimon | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 3273 | 172023808 | 63002 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__orders_clean.json |
| hive_to_paimon | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 3767 | 174374912 | 67399 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__orders_mismatch.json |
| hive_to_paimon | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 3267 | 171188224 | 32858 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__orders_where.json |
| hive_to_paimon | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 4768 | 212066304 | 1245275 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__store_sales_clean.json |
| hive_to_paimon | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 4017 | 214294528 | 1206065 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__store_sales_where.json |
| hive_to_paimon | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 6274 | 211591168 | 409447 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__trips_clean.json |
| hive_to_paimon | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 7027 | 224526336 | 422747 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__trips_mismatch.json |
| hive_to_paimon | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 6276 | 204165120 | 91210 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__trips_where.json |
| hive_to_paimon | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3764 | 209682432 | 365227 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__trips_keyless.json |
| hive_to_paimon | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4021 | 197849088 | 413113 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__types_clean.json |
| hive_to_paimon | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 5019 | 200933376 | 414223 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__types_mismatch.json |
| hive_to_paimon | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 6275 | 199942144 | 421753 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__types_composite.json |
| hive_to_paimon | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 2779 | 190443520 | 364567 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__types_keyless.json |
| hive_to_paimon | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 4017 | 191836160 | 219293 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__types_where.json |
| hive_to_paimon | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1513 | 5386240 | 0 | 2 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__types_schema.json |
| hive_to_paimon | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 4016 | 198668288 | 413724 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__types_duplicate.json |
| hive_to_paimon | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4270 | 196870144 | 410349 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_paimon__types_column_map.json |
| hive_to_maxcompute | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 11031 | 165408768 | 62932 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__orders_clean.json |
| hive_to_maxcompute | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 12777 | 168079360 | 67331 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__orders_mismatch.json |
| hive_to_maxcompute | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 10030 | 165363712 | 32858 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__orders_where.json |
| hive_to_maxcompute | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 19042 | 169906176 | 1245080 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__store_sales_clean.json |
| hive_to_maxcompute | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 21306 | 169955328 | 1205635 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__store_sales_where.json |
| hive_to_maxcompute | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 29057 | 168538112 | 413596 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__trips_clean.json |
| hive_to_maxcompute | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 34074 | 169029632 | 422785 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__trips_mismatch.json |
| hive_to_maxcompute | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 31312 | 165257216 | 90811 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__trips_where.json |
| hive_to_maxcompute | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 14034 | 167149568 | 365338 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__trips_keyless.json |
| hive_to_maxcompute | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 15537 | 168628224 | 413709 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__types_clean.json |
| hive_to_maxcompute | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 19541 | 168185856 | 422416 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__types_mismatch.json |
| hive_to_maxcompute | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 26057 | 171294720 | 429098 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__types_composite.json |
| hive_to_maxcompute | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 8525 | 164442112 | 365096 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__types_keyless.json |
| hive_to_maxcompute | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 14036 | 167546880 | 222156 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__types_where.json |
| hive_to_maxcompute | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2514 | 5382144 | 0 | 2 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__types_schema.json |
| hive_to_maxcompute | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 17287 | 166801408 | 413896 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__types_duplicate.json |
| hive_to_maxcompute | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 15537 | 164864000 | 413672 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/hive_to_maxcompute__types_column_map.json |
| iceberg_to_paimon | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 3519 | 170901504 | 63002 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__orders_clean.json |
| iceberg_to_paimon | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 4274 | 173830144 | 67399 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__orders_mismatch.json |
| iceberg_to_paimon | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 3516 | 169996288 | 32858 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__orders_where.json |
| iceberg_to_paimon | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 6270 | 211685376 | 1247349 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__store_sales_clean.json |
| iceberg_to_paimon | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 6272 | 209768448 | 1207766 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__store_sales_where.json |
| iceberg_to_paimon | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 7528 | 215732224 | 406276 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__trips_clean.json |
| iceberg_to_paimon | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 8777 | 213520384 | 423403 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__trips_mismatch.json |
| iceberg_to_paimon | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 8277 | 211185664 | 90849 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__trips_where.json |
| iceberg_to_paimon | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 5022 | 213479424 | 364658 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__trips_keyless.json |
| iceberg_to_paimon | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 5520 | 192253952 | 413656 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__types_clean.json |
| iceberg_to_paimon | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 7023 | 197197824 | 422273 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__types_mismatch.json |
| iceberg_to_paimon | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 7773 | 198463488 | 424460 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__types_composite.json |
| iceberg_to_paimon | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3516 | 193318912 | 364567 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__types_keyless.json |
| iceberg_to_paimon | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 4768 | 190509056 | 220512 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__types_where.json |
| iceberg_to_paimon | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1512 | 5394432 | 0 | 2 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__types_schema.json |
| iceberg_to_paimon | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 4769 | 190246912 | 413417 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__types_duplicate.json |
| iceberg_to_paimon | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 5022 | 199286784 | 412051 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_paimon__types_column_map.json |
| iceberg_to_maxcompute | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 13033 | 165945344 | 62932 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__orders_clean.json |
| iceberg_to_maxcompute | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 16287 | 166789120 | 67331 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__orders_mismatch.json |
| iceberg_to_maxcompute | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 12035 | 163028992 | 32858 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__orders_where.json |
| iceberg_to_maxcompute | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 22803 | 171130880 | 1245080 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__store_sales_clean.json |
| iceberg_to_maxcompute | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 22550 | 175669248 | 1205635 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__store_sales_where.json |
| iceberg_to_maxcompute | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 32571 | 170754048 | 413596 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__trips_clean.json |
| iceberg_to_maxcompute | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 30312 | 170725376 | 422785 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__trips_mismatch.json |
| iceberg_to_maxcompute | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 31332 | 164536320 | 90811 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__trips_where.json |
| iceberg_to_maxcompute | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 15038 | 166543360 | 364685 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__trips_keyless.json |
| iceberg_to_maxcompute | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 16545 | 166858752 | 413709 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__types_clean.json |
| iceberg_to_maxcompute | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 17038 | 169349120 | 422416 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__types_mismatch.json |
| iceberg_to_maxcompute | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 27306 | 171225088 | 429098 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__types_composite.json |
| iceberg_to_maxcompute | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 8526 | 166019072 | 364564 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__types_keyless.json |
| iceberg_to_maxcompute | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 16538 | 169365504 | 222156 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__types_where.json |
| iceberg_to_maxcompute | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2767 | 5386240 | 0 | 2 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__types_schema.json |
| iceberg_to_maxcompute | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 16286 | 167886848 | 413733 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__types_duplicate.json |
| iceberg_to_maxcompute | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 18291 | 165724160 | 413672 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/iceberg_to_maxcompute__types_column_map.json |
| mssql_to_hive | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 2515 | 155394048 | 62932 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__orders_clean.json |
| mssql_to_hive | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 2515 | 160096256 | 67331 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__orders_mismatch.json |
| mssql_to_hive | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 2268 | 155795456 | 32858 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__orders_where.json |
| mssql_to_hive | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 5521 | 164126720 | 1244476 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__store_sales_clean.json |
| mssql_to_hive | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 7019 | 164372480 | 1205034 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__store_sales_where.json |
| mssql_to_hive | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 5768 | 160628736 | 413993 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__trips_clean.json |
| mssql_to_hive | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 3770 | 161267712 | 423006 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__trips_mismatch.json |
| mssql_to_hive | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 2519 | 158576640 | 91231 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__trips_where.json |
| mssql_to_hive | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3266 | 155570176 | 364693 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__trips_keyless.json |
| mssql_to_hive | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 3518 | 158605312 | 413206 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__types_clean.json |
| mssql_to_hive | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 4019 | 160735232 | 421744 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__types_mismatch.json |
| mssql_to_hive | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 3767 | 163119104 | 428832 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__types_composite.json |
| mssql_to_hive | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 2766 | 157822976 | 365096 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__types_keyless.json |
| mssql_to_hive | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 2766 | 157429760 | 222764 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__types_where.json |
| mssql_to_hive | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1516 | 5390336 | 0 | 2 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__types_schema.json |
| mssql_to_hive | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 4021 | 158347264 | 413210 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__types_duplicate.json |
| mssql_to_hive | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4021 | 160464896 | 413526 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_hive__types_column_map.json |
| mssql_to_iceberg | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 2267 | 156086272 | 62932 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__orders_clean.json |
| mssql_to_iceberg | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 2517 | 159936512 | 67331 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__orders_mismatch.json |
| mssql_to_iceberg | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 2516 | 158138368 | 32858 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__orders_where.json |
| mssql_to_iceberg | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 7279 | 160620544 | 1244476 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__store_sales_clean.json |
| mssql_to_iceberg | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 5769 | 160813056 | 1205034 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__store_sales_where.json |
| mssql_to_iceberg | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 5519 | 160702464 | 413993 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__trips_clean.json |
| mssql_to_iceberg | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 4018 | 160858112 | 423006 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__trips_mismatch.json |
| mssql_to_iceberg | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 3265 | 159424512 | 91231 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__trips_where.json |
| mssql_to_iceberg | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3767 | 155627520 | 364693 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__trips_keyless.json |
| mssql_to_iceberg | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 3265 | 157716480 | 413206 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__types_clean.json |
| mssql_to_iceberg | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 4018 | 163086336 | 421744 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__types_mismatch.json |
| mssql_to_iceberg | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 4517 | 164372480 | 428832 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__types_composite.json |
| mssql_to_iceberg | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3267 | 158388224 | 365096 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__types_keyless.json |
| mssql_to_iceberg | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 3517 | 157630464 | 222764 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__types_where.json |
| mssql_to_iceberg | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1513 | 5390336 | 0 | 2 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__types_schema.json |
| mssql_to_iceberg | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 3265 | 162193408 | 413210 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__types_duplicate.json |
| mssql_to_iceberg | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 3516 | 158863360 | 413526 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_iceberg__types_column_map.json |
| mssql_to_paimon | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 2764 | 160268288 | 63002 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__orders_clean.json |
| mssql_to_paimon | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 3015 | 162824192 | 67399 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__orders_mismatch.json |
| mssql_to_paimon | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 2267 | 159858688 | 32858 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__orders_where.json |
| mssql_to_paimon | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 7771 | 199319552 | 1246433 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__store_sales_clean.json |
| mssql_to_paimon | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 6023 | 209207296 | 1206712 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__store_sales_where.json |
| mssql_to_paimon | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 8774 | 201043968 | 413960 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__trips_clean.json |
| mssql_to_paimon | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 7274 | 204025856 | 418261 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__trips_mismatch.json |
| mssql_to_paimon | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 6524 | 188571648 | 91013 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__trips_where.json |
| mssql_to_paimon | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 4526 | 196415488 | 364669 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__trips_keyless.json |
| mssql_to_paimon | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 5770 | 179269632 | 409421 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__types_clean.json |
| mssql_to_paimon | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 8025 | 190717952 | 417603 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__types_mismatch.json |
| mssql_to_paimon | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 7774 | 185192448 | 426539 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__types_composite.json |
| mssql_to_paimon | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 4018 | 182263808 | 365092 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__types_keyless.json |
| mssql_to_paimon | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 4029 | 169107456 | 221564 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__types_where.json |
| mssql_to_paimon | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1262 | 5394432 | 0 | 2 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__types_schema.json |
| mssql_to_paimon | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 4774 | 185532416 | 408272 | 1 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__types_duplicate.json |
| mssql_to_paimon | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4271 | 187867136 | 411295 | 0 | .dqdiff-e2e/runs/20261204_203411_76c161/reports/mssql_to_paimon__types_column_map.json |

## Memory proof

| pair | case | configured_limit | observed_limit | rss_guard_percent | peak_rss_bytes | pass |
|---|---|---|---|---|---|---|
| hive_to_paimon | orders_clean | 1GB | 1GB | 60 | 172023808 | True |
| hive_to_paimon | orders_mismatch | 1GB | 1GB | 60 | 174374912 | True |
| hive_to_paimon | orders_where | 1GB | 1GB | 60 | 171188224 | True |
| hive_to_paimon | store_sales_clean | 1GB | 1GB | 60 | 212066304 | True |
| hive_to_paimon | store_sales_where | 1GB | 1GB | 60 | 214294528 | True |
| hive_to_paimon | trips_clean | 1GB | 1GB | 60 | 211591168 | True |
| hive_to_paimon | trips_mismatch | 1GB | 1GB | 60 | 224526336 | True |
| hive_to_paimon | trips_where | 1GB | 1GB | 60 | 204165120 | True |
| hive_to_paimon | trips_keyless | 1GB | 1GB | 60 | 209682432 | True |
| hive_to_paimon | types_clean | 1GB | 1GB | 60 | 197849088 | True |
| hive_to_paimon | types_mismatch | 1GB | 1GB | 60 | 200933376 | True |
| hive_to_paimon | types_composite | 1GB | 1GB | 60 | 199942144 | True |
| hive_to_paimon | types_keyless | 1GB | 1GB | 60 | 190443520 | True |
| hive_to_paimon | types_where | 1GB | 1GB | 60 | 191836160 | True |
| hive_to_paimon | types_schema | 1GB | 1GB | 60 | 5386240 | True |
| hive_to_paimon | types_duplicate | 1GB | 1GB | 60 | 198668288 | True |
| hive_to_paimon | types_column_map | 1GB | 1GB | 60 | 196870144 | True |
| hive_to_maxcompute | orders_clean | 1GB | 1GB | 60 | 165408768 | True |
| hive_to_maxcompute | orders_mismatch | 1GB | 1GB | 60 | 168079360 | True |
| hive_to_maxcompute | orders_where | 1GB | 1GB | 60 | 165363712 | True |
| hive_to_maxcompute | store_sales_clean | 1GB | 1GB | 60 | 169906176 | True |
| hive_to_maxcompute | store_sales_where | 1GB | 1GB | 60 | 169955328 | True |
| hive_to_maxcompute | trips_clean | 1GB | 1GB | 60 | 168538112 | True |
| hive_to_maxcompute | trips_mismatch | 1GB | 1GB | 60 | 169029632 | True |
| hive_to_maxcompute | trips_where | 1GB | 1GB | 60 | 165257216 | True |
| hive_to_maxcompute | trips_keyless | 1GB | 1GB | 60 | 167149568 | True |
| hive_to_maxcompute | types_clean | 1GB | 1GB | 60 | 168628224 | True |
| hive_to_maxcompute | types_mismatch | 1GB | 1GB | 60 | 168185856 | True |
| hive_to_maxcompute | types_composite | 1GB | 1GB | 60 | 171294720 | True |
| hive_to_maxcompute | types_keyless | 1GB | 1GB | 60 | 164442112 | True |
| hive_to_maxcompute | types_where | 1GB | 1GB | 60 | 167546880 | True |
| hive_to_maxcompute | types_schema | 1GB | 1GB | 60 | 5382144 | True |
| hive_to_maxcompute | types_duplicate | 1GB | 1GB | 60 | 166801408 | True |
| hive_to_maxcompute | types_column_map | 1GB | 1GB | 60 | 164864000 | True |
| iceberg_to_paimon | orders_clean | 1GB | 1GB | 60 | 170901504 | True |
| iceberg_to_paimon | orders_mismatch | 1GB | 1GB | 60 | 173830144 | True |
| iceberg_to_paimon | orders_where | 1GB | 1GB | 60 | 169996288 | True |
| iceberg_to_paimon | store_sales_clean | 1GB | 1GB | 60 | 211685376 | True |
| iceberg_to_paimon | store_sales_where | 1GB | 1GB | 60 | 209768448 | True |
| iceberg_to_paimon | trips_clean | 1GB | 1GB | 60 | 215732224 | True |
| iceberg_to_paimon | trips_mismatch | 1GB | 1GB | 60 | 213520384 | True |
| iceberg_to_paimon | trips_where | 1GB | 1GB | 60 | 211185664 | True |
| iceberg_to_paimon | trips_keyless | 1GB | 1GB | 60 | 213479424 | True |
| iceberg_to_paimon | types_clean | 1GB | 1GB | 60 | 192253952 | True |
| iceberg_to_paimon | types_mismatch | 1GB | 1GB | 60 | 197197824 | True |
| iceberg_to_paimon | types_composite | 1GB | 1GB | 60 | 198463488 | True |
| iceberg_to_paimon | types_keyless | 1GB | 1GB | 60 | 193318912 | True |
| iceberg_to_paimon | types_where | 1GB | 1GB | 60 | 190509056 | True |
| iceberg_to_paimon | types_schema | 1GB | 1GB | 60 | 5394432 | True |
| iceberg_to_paimon | types_duplicate | 1GB | 1GB | 60 | 190246912 | True |
| iceberg_to_paimon | types_column_map | 1GB | 1GB | 60 | 199286784 | True |
| iceberg_to_maxcompute | orders_clean | 1GB | 1GB | 60 | 165945344 | True |
| iceberg_to_maxcompute | orders_mismatch | 1GB | 1GB | 60 | 166789120 | True |
| iceberg_to_maxcompute | orders_where | 1GB | 1GB | 60 | 163028992 | True |
| iceberg_to_maxcompute | store_sales_clean | 1GB | 1GB | 60 | 171130880 | True |
| iceberg_to_maxcompute | store_sales_where | 1GB | 1GB | 60 | 175669248 | True |
| iceberg_to_maxcompute | trips_clean | 1GB | 1GB | 60 | 170754048 | True |
| iceberg_to_maxcompute | trips_mismatch | 1GB | 1GB | 60 | 170725376 | True |
| iceberg_to_maxcompute | trips_where | 1GB | 1GB | 60 | 164536320 | True |
| iceberg_to_maxcompute | trips_keyless | 1GB | 1GB | 60 | 166543360 | True |
| iceberg_to_maxcompute | types_clean | 1GB | 1GB | 60 | 166858752 | True |
| iceberg_to_maxcompute | types_mismatch | 1GB | 1GB | 60 | 169349120 | True |
| iceberg_to_maxcompute | types_composite | 1GB | 1GB | 60 | 171225088 | True |
| iceberg_to_maxcompute | types_keyless | 1GB | 1GB | 60 | 166019072 | True |
| iceberg_to_maxcompute | types_where | 1GB | 1GB | 60 | 169365504 | True |
| iceberg_to_maxcompute | types_schema | 1GB | 1GB | 60 | 5386240 | True |
| iceberg_to_maxcompute | types_duplicate | 1GB | 1GB | 60 | 167886848 | True |
| iceberg_to_maxcompute | types_column_map | 1GB | 1GB | 60 | 165724160 | True |
| mssql_to_hive | orders_clean | 1GB | 1GB | 60 | 155394048 | True |
| mssql_to_hive | orders_mismatch | 1GB | 1GB | 60 | 160096256 | True |
| mssql_to_hive | orders_where | 1GB | 1GB | 60 | 155795456 | True |
| mssql_to_hive | store_sales_clean | 1GB | 1GB | 60 | 164126720 | True |
| mssql_to_hive | store_sales_where | 1GB | 1GB | 60 | 164372480 | True |
| mssql_to_hive | trips_clean | 1GB | 1GB | 60 | 160628736 | True |
| mssql_to_hive | trips_mismatch | 1GB | 1GB | 60 | 161267712 | True |
| mssql_to_hive | trips_where | 1GB | 1GB | 60 | 158576640 | True |
| mssql_to_hive | trips_keyless | 1GB | 1GB | 60 | 155570176 | True |
| mssql_to_hive | types_clean | 1GB | 1GB | 60 | 158605312 | True |
| mssql_to_hive | types_mismatch | 1GB | 1GB | 60 | 160735232 | True |
| mssql_to_hive | types_composite | 1GB | 1GB | 60 | 163119104 | True |
| mssql_to_hive | types_keyless | 1GB | 1GB | 60 | 157822976 | True |
| mssql_to_hive | types_where | 1GB | 1GB | 60 | 157429760 | True |
| mssql_to_hive | types_schema | 1GB | 1GB | 60 | 5390336 | True |
| mssql_to_hive | types_duplicate | 1GB | 1GB | 60 | 158347264 | True |
| mssql_to_hive | types_column_map | 1GB | 1GB | 60 | 160464896 | True |
| mssql_to_iceberg | orders_clean | 1GB | 1GB | 60 | 156086272 | True |
| mssql_to_iceberg | orders_mismatch | 1GB | 1GB | 60 | 159936512 | True |
| mssql_to_iceberg | orders_where | 1GB | 1GB | 60 | 158138368 | True |
| mssql_to_iceberg | store_sales_clean | 1GB | 1GB | 60 | 160620544 | True |
| mssql_to_iceberg | store_sales_where | 1GB | 1GB | 60 | 160813056 | True |
| mssql_to_iceberg | trips_clean | 1GB | 1GB | 60 | 160702464 | True |
| mssql_to_iceberg | trips_mismatch | 1GB | 1GB | 60 | 160858112 | True |
| mssql_to_iceberg | trips_where | 1GB | 1GB | 60 | 159424512 | True |
| mssql_to_iceberg | trips_keyless | 1GB | 1GB | 60 | 155627520 | True |
| mssql_to_iceberg | types_clean | 1GB | 1GB | 60 | 157716480 | True |
| mssql_to_iceberg | types_mismatch | 1GB | 1GB | 60 | 163086336 | True |
| mssql_to_iceberg | types_composite | 1GB | 1GB | 60 | 164372480 | True |
| mssql_to_iceberg | types_keyless | 1GB | 1GB | 60 | 158388224 | True |
| mssql_to_iceberg | types_where | 1GB | 1GB | 60 | 157630464 | True |
| mssql_to_iceberg | types_schema | 1GB | 1GB | 60 | 5390336 | True |
| mssql_to_iceberg | types_duplicate | 1GB | 1GB | 60 | 162193408 | True |
| mssql_to_iceberg | types_column_map | 1GB | 1GB | 60 | 158863360 | True |
| mssql_to_paimon | orders_clean | 1GB | 1GB | 60 | 160268288 | True |
| mssql_to_paimon | orders_mismatch | 1GB | 1GB | 60 | 162824192 | True |
| mssql_to_paimon | orders_where | 1GB | 1GB | 60 | 159858688 | True |
| mssql_to_paimon | store_sales_clean | 1GB | 1GB | 60 | 199319552 | True |
| mssql_to_paimon | store_sales_where | 1GB | 1GB | 60 | 209207296 | True |
| mssql_to_paimon | trips_clean | 1GB | 1GB | 60 | 201043968 | True |
| mssql_to_paimon | trips_mismatch | 1GB | 1GB | 60 | 204025856 | True |
| mssql_to_paimon | trips_where | 1GB | 1GB | 60 | 188571648 | True |
| mssql_to_paimon | trips_keyless | 1GB | 1GB | 60 | 196415488 | True |
| mssql_to_paimon | types_clean | 1GB | 1GB | 60 | 179269632 | True |
| mssql_to_paimon | types_mismatch | 1GB | 1GB | 60 | 190717952 | True |
| mssql_to_paimon | types_composite | 1GB | 1GB | 60 | 185192448 | True |
| mssql_to_paimon | types_keyless | 1GB | 1GB | 60 | 182263808 | True |
| mssql_to_paimon | types_where | 1GB | 1GB | 60 | 169107456 | True |
| mssql_to_paimon | types_schema | 1GB | 1GB | 60 | 5394432 | True |
| mssql_to_paimon | types_duplicate | 1GB | 1GB | 60 | 185532416 | True |
| mssql_to_paimon | types_column_map | 1GB | 1GB | 60 | 187867136 | True |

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
| duration_ms | 1002867 |
| max_peak_rss_bytes | 224526336 |
| staged_bytes | 46038175 |
| workers | 4 |
| wall_clock_ms | 507799 |
| target_minutes | 15 |
| within_target | True |
| kept | False |

## Machine-readable data

Full per-run data: [`e2e-benchmark.json`](e2e-benchmark.json)
