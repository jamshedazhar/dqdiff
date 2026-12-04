# dqdiff E2E benchmark

## Header

| key | value |
|---|---|
| run_id | 20261204_214409_f91397 |
| timestamp | 2026-12-04T21:44:10 |
| git_commit | 14b564ca23966cd96679ee632296496b77276aaf |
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
| glue_hive | e2e_smoke | 2 | 508 | 942 | ok |  |
| glue_iceberg | e2e_smoke | 2 | 0 | 1286 | ok |  |
| dlf_paimon | e2e_smoke | 2 | 0 | 996 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_smoke | 2 | 0 | 5920 | ok |  |
| mssql | e2e_smoke | 2 | 4 | 1834 | ok |  |
| dlf_paimon | e2e_tpch_lineitem | 600572 | 0 | 16894 | ok |  |
| glue_hive | e2e_tpch_lineitem | 600572 | 17433101 | 9263 | ok |  |
| glue_iceberg | e2e_tpch_lineitem | 600572 | 0 | 16027 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_tpch_lineitem | 600572 | 0 | 53157 | ok |  |
| mssql | e2e_tpch_lineitem | 600572 | 75448140 | 25286 | ok |  |
| dlf_paimon | e2e_tpch_orders | 1500 | 0 | 1136 | ok |  |
| glue_hive | e2e_tpch_orders | 1500 | 49881 | 681 | ok |  |
| glue_iceberg | e2e_tpch_orders | 1500 | 0 | 1390 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_tpch_orders | 1500 | 0 | 5773 | ok |  |
| mssql | e2e_tpch_orders | 1500 | 160830 | 1986 | ok |  |
| dlf_paimon | e2e_tpch_orders_bad | 1500 | 0 | 1526 | ok |  |
| glue_hive | e2e_tpch_orders_bad | 1500 | 51665 | 526 | ok |  |
| glue_iceberg | e2e_tpch_orders_bad | 1500 | 0 | 1751 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_tpch_orders_bad | 1500 | 0 | 6702 | ok |  |
| dlf_paimon | e2e_tpcds_store_sales | 28810 | 0 | 1510 | ok |  |
| glue_hive | e2e_tpcds_store_sales | 28810 | 1294841 | 1267 | ok |  |
| glue_iceberg | e2e_tpcds_store_sales | 28810 | 0 | 1747 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_tpcds_store_sales | 28810 | 0 | 10820 | ok |  |
| mssql | e2e_tpcds_store_sales | 28810 | 3923888 | 3445 | ok |  |
| dlf_paimon | e2e_tlc_trips | 10000 | 0 | 752 | ok |  |
| glue_hive | e2e_tlc_trips | 10000 | 199225 | 526 | ok |  |
| glue_iceberg | e2e_tlc_trips | 10000 | 0 | 1400 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_tlc_trips | 10000 | 0 | 7195 | ok |  |
| mssql | e2e_tlc_trips | 10000 | 1199790 | 2292 | ok |  |
| dlf_paimon | e2e_tlc_trips_bad | 10000 | 0 | 1257 | ok |  |
| glue_hive | e2e_tlc_trips_bad | 10000 | 203684 | 468 | ok |  |
| glue_iceberg | e2e_tlc_trips_bad | 10000 | 0 | 1729 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_tlc_trips_bad | 10000 | 0 | 5707 | ok |  |
| dlf_paimon | e2e_tlc_trips_volume | 1000000 | 0 | 15879 | ok |  |
| glue_hive | e2e_tlc_trips_volume | 1000000 | 20201650 | 7727 | ok |  |
| glue_iceberg | e2e_tlc_trips_volume | 1000000 | 0 | 14869 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_tlc_trips_volume | 1000000 | 0 | 72968 | ok |  |
| mssql | e2e_tlc_trips_volume | 1000000 | 122265782 | 50862 | ok |  |
| dlf_paimon | e2e_edge_types | 10000 | 0 | 1360 | ok |  |
| glue_hive | e2e_edge_types | 10000 | 319032 | 1205 | ok |  |
| glue_iceberg | e2e_edge_types | 10000 | 0 | 1829 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_edge_types | 10000 | 0 | 7549 | ok |  |
| mssql | e2e_edge_types | 10000 | 0 | 9309 | ok |  |
| dlf_paimon | e2e_edge_types_bad | 10000 | 0 | 1677 | ok |  |
| glue_hive | e2e_edge_types_bad | 10000 | 331973 | 489 | ok |  |
| glue_iceberg | e2e_edge_types_bad | 10000 | 0 | 1840 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_edge_types_bad | 10000 | 0 | 6487 | ok |  |
| dlf_paimon | e2e_edge_types_dup | 10001 | 0 | 1672 | ok |  |
| glue_hive | e2e_edge_types_dup | 10001 | 322827 | 632 | ok |  |
| glue_iceberg | e2e_edge_types_dup | 10001 | 0 | 1909 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_edge_types_dup | 10001 | 0 | 5870 | ok |  |
| dlf_paimon | e2e_edge_types_renamed | 10000 | 0 | 793 | ok |  |
| glue_hive | e2e_edge_types_renamed | 10000 | 319042 | 509 | ok |  |
| glue_iceberg | e2e_edge_types_renamed | 10000 | 0 | 1274 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_edge_types_renamed | 10000 | 0 | 5397 | ok |  |
| dlf_paimon | e2e_edge_types_schema | 10000 | 0 | 1397 | ok |  |
| glue_hive | e2e_edge_types_schema | 10000 | 299538 | 572 | ok |  |
| glue_iceberg | e2e_edge_types_schema | 10000 | 0 | 1318 | ok |  |
| maxcompute | dqdiff_e2e_20261204_214409_f91397_e2e_edge_types_schema | 10000 | 0 | 6085 | ok |  |

## Scenario results

| pair | dataset | case | expected | actual | pass | failure_kind | rows_scanned | chunks | identical | different | left_only | right_only | duplicate_keys | duration_ms | peak_rss_bytes | staged_bytes | exit_code | report |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hive_to_paimon | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 4520 | 171401216 | 63002 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__orders_clean.json |
| hive_to_paimon | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 5274 | 173457408 | 67399 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__orders_mismatch.json |
| hive_to_paimon | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 4524 | 169668608 | 32858 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__orders_where.json |
| hive_to_paimon | tpch | lineitem_volume | clean | clean | True |  | 1201144 | 8 | 600572 | 0 | 0 | 0 | 0 | 24804 | 338468864 | 24216491 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__lineitem_volume.json |
| hive_to_paimon | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 5519 | 212918272 | 1246623 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__store_sales_clean.json |
| hive_to_paimon | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 5769 | 203694080 | 1206534 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__store_sales_where.json |
| hive_to_paimon | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 7020 | 216571904 | 405845 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__trips_clean.json |
| hive_to_paimon | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 8525 | 220508160 | 422996 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__trips_mismatch.json |
| hive_to_paimon | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 7772 | 206598144 | 90901 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__trips_where.json |
| hive_to_paimon | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 4017 | 203575296 | 364622 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__trips_keyless.json |
| hive_to_paimon | tlc | trips_volume | clean | clean | True |  | 2000000 | 11 | 1000000 | 0 | 0 | 0 | 0 | 47344 | 413700096 | 40152459 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__trips_volume.json |
| hive_to_paimon | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4516 | 190464000 | 413473 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__types_clean.json |
| hive_to_paimon | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 5269 | 199901184 | 416310 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__types_mismatch.json |
| hive_to_paimon | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 6522 | 199430144 | 429601 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__types_composite.json |
| hive_to_paimon | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 2765 | 190779392 | 364602 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__types_keyless.json |
| hive_to_paimon | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 4270 | 181538816 | 221554 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__types_where.json |
| hive_to_paimon | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1513 | 5390336 | 0 | 2 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__types_schema.json |
| hive_to_paimon | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 4018 | 196448256 | 409253 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__types_duplicate.json |
| hive_to_paimon | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4267 | 198701056 | 413091 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_paimon__types_column_map.json |
| hive_to_maxcompute | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 14285 | 165609472 | 62932 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__orders_clean.json |
| hive_to_maxcompute | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 15536 | 168521728 | 67331 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__orders_mismatch.json |
| hive_to_maxcompute | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 14035 | 163401728 | 32858 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__orders_where.json |
| hive_to_maxcompute | tpch | lineitem_volume | clean | clean | True |  | 1201144 | 8 | 600572 | 0 | 0 | 0 | 0 | 49837 | 245760000 | 24234755 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__lineitem_volume.json |
| hive_to_maxcompute | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 20796 | 168833024 | 1245080 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__store_sales_clean.json |
| hive_to_maxcompute | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 18792 | 176041984 | 1205635 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__store_sales_where.json |
| hive_to_maxcompute | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 31809 | 169840640 | 413596 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__trips_clean.json |
| hive_to_maxcompute | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 34315 | 170291200 | 422785 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__trips_mismatch.json |
| hive_to_maxcompute | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 26813 | 164409344 | 91428 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__trips_where.json |
| hive_to_maxcompute | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 13533 | 166293504 | 365338 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__trips_keyless.json |
| hive_to_maxcompute | tlc | trips_volume | clean | clean | True |  | 2000000 | 11 | 1000000 | 0 | 0 | 0 | 0 | 180555 | 266305536 | 39948616 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__trips_volume.json |
| hive_to_maxcompute | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 17289 | 166416384 | 413709 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__types_clean.json |
| hive_to_maxcompute | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 20043 | 168243200 | 422416 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__types_mismatch.json |
| hive_to_maxcompute | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 27550 | 170971136 | 429098 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__types_composite.json |
| hive_to_maxcompute | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 8025 | 165134336 | 364602 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__types_keyless.json |
| hive_to_maxcompute | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 14780 | 168943616 | 221600 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__types_where.json |
| hive_to_maxcompute | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2264 | 5402624 | 0 | 2 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__types_schema.json |
| hive_to_maxcompute | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 17290 | 168071168 | 413733 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__types_duplicate.json |
| hive_to_maxcompute | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 18296 | 166404096 | 412425 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/hive_to_maxcompute__types_column_map.json |
| iceberg_to_paimon | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 3266 | 171368448 | 63002 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__orders_clean.json |
| iceberg_to_paimon | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 3764 | 174026752 | 67399 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__orders_mismatch.json |
| iceberg_to_paimon | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 3015 | 170119168 | 32858 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__orders_where.json |
| iceberg_to_paimon | tpch | lineitem_volume | clean | clean | True |  | 1201144 | 8 | 600572 | 0 | 0 | 0 | 0 | 22544 | 341270528 | 24221283 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__lineitem_volume.json |
| iceberg_to_paimon | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 6274 | 211083264 | 1247288 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__store_sales_clean.json |
| iceberg_to_paimon | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 6022 | 217128960 | 1206493 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__store_sales_where.json |
| iceberg_to_paimon | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 7023 | 218152960 | 406664 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__trips_clean.json |
| iceberg_to_paimon | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 7773 | 214274048 | 421881 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__trips_mismatch.json |
| iceberg_to_paimon | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 7771 | 205910016 | 90901 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__trips_where.json |
| iceberg_to_paimon | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 6020 | 213098496 | 365178 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__trips_keyless.json |
| iceberg_to_paimon | tlc | trips_volume | clean | clean | True |  | 2000000 | 11 | 1000000 | 0 | 0 | 0 | 0 | 50341 | 425734144 | 40163049 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__trips_volume.json |
| iceberg_to_paimon | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 5268 | 196276224 | 412083 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__types_clean.json |
| iceberg_to_paimon | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 5018 | 201318400 | 416764 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__types_mismatch.json |
| iceberg_to_paimon | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 7276 | 200183808 | 430979 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__types_composite.json |
| iceberg_to_paimon | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3516 | 195805184 | 364603 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__types_keyless.json |
| iceberg_to_paimon | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 5270 | 189935616 | 221777 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__types_where.json |
| iceberg_to_paimon | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2015 | 5390336 | 0 | 2 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__types_schema.json |
| iceberg_to_paimon | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 4518 | 194588672 | 412351 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__types_duplicate.json |
| iceberg_to_paimon | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4767 | 199663616 | 407360 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_paimon__types_column_map.json |
| iceberg_to_maxcompute | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 14789 | 164192256 | 62932 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__orders_clean.json |
| iceberg_to_maxcompute | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 16788 | 167157760 | 67331 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__orders_mismatch.json |
| iceberg_to_maxcompute | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 14532 | 166301696 | 32858 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__orders_where.json |
| iceberg_to_maxcompute | tpch | lineitem_volume | clean | clean | True |  | 1201144 | 8 | 600572 | 0 | 0 | 0 | 0 | 57865 | 244764672 | 24242055 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__lineitem_volume.json |
| iceberg_to_maxcompute | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 24796 | 175714304 | 1244660 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__store_sales_clean.json |
| iceberg_to_maxcompute | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 19791 | 174223360 | 1205635 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__store_sales_where.json |
| iceberg_to_maxcompute | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 29815 | 167919616 | 413596 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__trips_clean.json |
| iceberg_to_maxcompute | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 34070 | 168124416 | 423556 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__trips_mismatch.json |
| iceberg_to_maxcompute | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 29059 | 166035456 | 91428 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__trips_where.json |
| iceberg_to_maxcompute | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 14033 | 165097472 | 365338 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__trips_keyless.json |
| iceberg_to_maxcompute | tlc | trips_volume | clean | clean | True |  | 2000000 | 11 | 1000000 | 0 | 0 | 0 | 0 | 185039 | 265531392 | 39925471 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__trips_volume.json |
| iceberg_to_maxcompute | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 16285 | 165924864 | 413709 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__types_clean.json |
| iceberg_to_maxcompute | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 19545 | 169279488 | 422416 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__types_mismatch.json |
| iceberg_to_maxcompute | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 28556 | 170991616 | 429098 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__types_composite.json |
| iceberg_to_maxcompute | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 8020 | 166055936 | 364567 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__types_keyless.json |
| iceberg_to_maxcompute | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 15284 | 169713664 | 222156 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__types_where.json |
| iceberg_to_maxcompute | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2765 | 5394432 | 0 | 2 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__types_schema.json |
| iceberg_to_maxcompute | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 16540 | 166744064 | 413733 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__types_duplicate.json |
| iceberg_to_maxcompute | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 16793 | 171937792 | 413672 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/iceberg_to_maxcompute__types_column_map.json |
| mssql_to_hive | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 2015 | 155492352 | 62932 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__orders_clean.json |
| mssql_to_hive | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 2266 | 157954048 | 67331 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__orders_mismatch.json |
| mssql_to_hive | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 2014 | 156909568 | 32858 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__orders_where.json |
| mssql_to_hive | tpch | lineitem_volume | clean | clean | True |  | 1201144 | 8 | 600572 | 0 | 0 | 0 | 0 | 17789 | 236134400 | 24294430 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__lineitem_volume.json |
| mssql_to_hive | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 7024 | 162021376 | 1244476 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__store_sales_clean.json |
| mssql_to_hive | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 8025 | 159662080 | 1205034 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__store_sales_where.json |
| mssql_to_hive | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 5269 | 157474816 | 413340 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__trips_clean.json |
| mssql_to_hive | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 4516 | 162562048 | 422308 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__trips_mismatch.json |
| mssql_to_hive | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 2514 | 158650368 | 91428 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__trips_where.json |
| mssql_to_hive | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3277 | 158703616 | 365206 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__trips_keyless.json |
| mssql_to_hive | tlc | trips_volume | clean | clean | True |  | 2000000 | 11 | 1000000 | 0 | 0 | 0 | 0 | 45837 | 267948032 | 40471098 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__trips_volume.json |
| mssql_to_hive | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4268 | 158715904 | 413206 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__types_clean.json |
| mssql_to_hive | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 4269 | 162656256 | 421744 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__types_mismatch.json |
| mssql_to_hive | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 5771 | 163368960 | 428832 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__types_composite.json |
| mssql_to_hive | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3018 | 156958720 | 365096 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__types_keyless.json |
| mssql_to_hive | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 3520 | 157646848 | 222764 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__types_where.json |
| mssql_to_hive | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1766 | 5386240 | 0 | 2 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__types_schema.json |
| mssql_to_hive | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 5019 | 159440896 | 413210 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__types_duplicate.json |
| mssql_to_hive | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4269 | 157515776 | 413526 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_hive__types_column_map.json |
| mssql_to_iceberg | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 3265 | 155758592 | 62932 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__orders_clean.json |
| mssql_to_iceberg | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 4018 | 160657408 | 67340 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__orders_mismatch.json |
| mssql_to_iceberg | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 3019 | 156819456 | 32858 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__orders_where.json |
| mssql_to_iceberg | tpch | lineitem_volume | clean | clean | True |  | 1201144 | 8 | 600572 | 0 | 0 | 0 | 0 | 29556 | 239640576 | 24288056 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__lineitem_volume.json |
| mssql_to_iceberg | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 17040 | 161665024 | 1244476 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__store_sales_clean.json |
| mssql_to_iceberg | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 8527 | 160444416 | 1205034 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__store_sales_where.json |
| mssql_to_iceberg | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4518 | 161890304 | 413340 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__trips_clean.json |
| mssql_to_iceberg | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 4269 | 163704832 | 422353 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__trips_mismatch.json |
| mssql_to_iceberg | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 2766 | 160284672 | 91428 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__trips_where.json |
| mssql_to_iceberg | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3267 | 159657984 | 365206 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__trips_keyless.json |
| mssql_to_iceberg | tlc | trips_volume | clean | clean | True |  | 2000000 | 11 | 1000000 | 0 | 0 | 0 | 0 | 44328 | 266399744 | 40461908 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__trips_volume.json |
| mssql_to_iceberg | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4017 | 159641600 | 413206 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__types_clean.json |
| mssql_to_iceberg | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 7025 | 159731712 | 421744 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__types_mismatch.json |
| mssql_to_iceberg | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 5270 | 162869248 | 428832 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__types_composite.json |
| mssql_to_iceberg | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 3517 | 156233728 | 365096 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__types_keyless.json |
| mssql_to_iceberg | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 5019 | 157999104 | 222764 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__types_where.json |
| mssql_to_iceberg | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1763 | 5390336 | 0 | 2 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__types_schema.json |
| mssql_to_iceberg | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 4519 | 162336768 | 413210 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__types_duplicate.json |
| mssql_to_iceberg | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4768 | 158474240 | 413526 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_iceberg__types_column_map.json |
| mssql_to_paimon | tpch | orders_clean | clean | clean | True |  | 3000 | 2 | 1500 | 0 | 0 | 0 | 0 | 3017 | 160063488 | 63002 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__orders_clean.json |
| mssql_to_paimon | tpch | orders_mismatch | mismatch | mismatch | True |  | 3000 | 2 | 1498 | 1 | 1 | 1 | 0 | 3270 | 164020224 | 67399 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__orders_mismatch.json |
| mssql_to_paimon | tpch | orders_where | clean | clean | True |  | 1458 | 2 | 729 | 0 | 0 | 0 | 0 | 2767 | 159690752 | 32858 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__orders_where.json |
| mssql_to_paimon | tpch | lineitem_volume | clean | clean | True |  | 1201144 | 8 | 600572 | 0 | 0 | 0 | 0 | 35317 | 307134464 | 24271988 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__lineitem_volume.json |
| mssql_to_paimon | tpcds | store_sales_clean | clean | clean | True |  | 57620 | 3 | 28810 | 0 | 0 | 0 | 0 | 11281 | 203554816 | 1245956 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__store_sales_clean.json |
| mssql_to_paimon | tpcds | store_sales_where | clean | clean | True |  | 55052 | 3 | 27526 | 0 | 0 | 0 | 0 | 9780 | 199802880 | 1204831 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__store_sales_where.json |
| mssql_to_paimon | tlc | trips_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 8778 | 203096064 | 408190 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__trips_clean.json |
| mssql_to_paimon | tlc | trips_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 8779 | 197656576 | 415107 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__trips_mismatch.json |
| mssql_to_paimon | tlc | trips_where | clean | clean | True |  | 4178 | 2 | 2089 | 0 | 0 | 0 | 0 | 6775 | 187777024 | 90901 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__trips_where.json |
| mssql_to_paimon | tlc | trips_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 4769 | 201617408 | 364699 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__trips_keyless.json |
| mssql_to_paimon | tlc | trips_volume | clean | clean | True |  | 2000000 | 11 | 1000000 | 0 | 0 | 0 | 0 | 60356 | 375160832 | 40948891 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__trips_volume.json |
| mssql_to_paimon | edge | types_clean | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 4017 | 185090048 | 414047 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__types_clean.json |
| mssql_to_paimon | edge | types_mismatch | mismatch | mismatch | True |  | 20000 | 2 | 9998 | 1 | 1 | 1 | 0 | 4768 | 184774656 | 415833 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__types_mismatch.json |
| mssql_to_paimon | edge | types_composite | mismatch | mismatch | True |  | 20000 | 3 | 9998 | 1 | 1 | 1 | 0 | 8025 | 188334080 | 430193 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__types_composite.json |
| mssql_to_paimon | edge | types_keyless | mismatch | mismatch | True |  | 20000 | 1 | 0 | 0 | 2 | 2 | 0 | 5270 | 184463360 | 364564 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__types_keyless.json |
| mssql_to_paimon | edge | types_where | clean | clean | True |  | 10000 | 2 | 5000 | 0 | 0 | 0 | 0 | 4769 | 178200576 | 221136 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__types_where.json |
| mssql_to_paimon | edge | types_schema | incompatible | incompatible | True |  | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1263 | 5386240 | 0 | 2 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__types_schema.json |
| mssql_to_paimon | edge | types_duplicate | mismatch | mismatch | True |  | 20001 | 2 | 0 | 0 | 0 | 0 | 1 | 6521 | 185511936 | 412037 | 1 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__types_duplicate.json |
| mssql_to_paimon | edge | types_column_map | clean | clean | True |  | 20000 | 2 | 10000 | 0 | 0 | 0 | 0 | 6021 | 184557568 | 410987 | 0 | .dqdiff-e2e/runs/20261204_214409_f91397/reports/mssql_to_paimon__types_column_map.json |

## Memory proof

| pair | case | configured_limit | observed_limit | rss_guard_percent | peak_rss_bytes | pass |
|---|---|---|---|---|---|---|
| hive_to_paimon | orders_clean | 1GB | 1GB | 60 | 171401216 | True |
| hive_to_paimon | orders_mismatch | 1GB | 1GB | 60 | 173457408 | True |
| hive_to_paimon | orders_where | 1GB | 1GB | 60 | 169668608 | True |
| hive_to_paimon | lineitem_volume | 1GB | 1GB | 60 | 338468864 | True |
| hive_to_paimon | store_sales_clean | 1GB | 1GB | 60 | 212918272 | True |
| hive_to_paimon | store_sales_where | 1GB | 1GB | 60 | 203694080 | True |
| hive_to_paimon | trips_clean | 1GB | 1GB | 60 | 216571904 | True |
| hive_to_paimon | trips_mismatch | 1GB | 1GB | 60 | 220508160 | True |
| hive_to_paimon | trips_where | 1GB | 1GB | 60 | 206598144 | True |
| hive_to_paimon | trips_keyless | 1GB | 1GB | 60 | 203575296 | True |
| hive_to_paimon | trips_volume | 1GB | 1GB | 60 | 413700096 | True |
| hive_to_paimon | types_clean | 1GB | 1GB | 60 | 190464000 | True |
| hive_to_paimon | types_mismatch | 1GB | 1GB | 60 | 199901184 | True |
| hive_to_paimon | types_composite | 1GB | 1GB | 60 | 199430144 | True |
| hive_to_paimon | types_keyless | 1GB | 1GB | 60 | 190779392 | True |
| hive_to_paimon | types_where | 1GB | 1GB | 60 | 181538816 | True |
| hive_to_paimon | types_schema | 1GB | 1GB | 60 | 5390336 | True |
| hive_to_paimon | types_duplicate | 1GB | 1GB | 60 | 196448256 | True |
| hive_to_paimon | types_column_map | 1GB | 1GB | 60 | 198701056 | True |
| hive_to_maxcompute | orders_clean | 1GB | 1GB | 60 | 165609472 | True |
| hive_to_maxcompute | orders_mismatch | 1GB | 1GB | 60 | 168521728 | True |
| hive_to_maxcompute | orders_where | 1GB | 1GB | 60 | 163401728 | True |
| hive_to_maxcompute | lineitem_volume | 1GB | 1GB | 60 | 245760000 | True |
| hive_to_maxcompute | store_sales_clean | 1GB | 1GB | 60 | 168833024 | True |
| hive_to_maxcompute | store_sales_where | 1GB | 1GB | 60 | 176041984 | True |
| hive_to_maxcompute | trips_clean | 1GB | 1GB | 60 | 169840640 | True |
| hive_to_maxcompute | trips_mismatch | 1GB | 1GB | 60 | 170291200 | True |
| hive_to_maxcompute | trips_where | 1GB | 1GB | 60 | 164409344 | True |
| hive_to_maxcompute | trips_keyless | 1GB | 1GB | 60 | 166293504 | True |
| hive_to_maxcompute | trips_volume | 1GB | 1GB | 60 | 266305536 | True |
| hive_to_maxcompute | types_clean | 1GB | 1GB | 60 | 166416384 | True |
| hive_to_maxcompute | types_mismatch | 1GB | 1GB | 60 | 168243200 | True |
| hive_to_maxcompute | types_composite | 1GB | 1GB | 60 | 170971136 | True |
| hive_to_maxcompute | types_keyless | 1GB | 1GB | 60 | 165134336 | True |
| hive_to_maxcompute | types_where | 1GB | 1GB | 60 | 168943616 | True |
| hive_to_maxcompute | types_schema | 1GB | 1GB | 60 | 5402624 | True |
| hive_to_maxcompute | types_duplicate | 1GB | 1GB | 60 | 168071168 | True |
| hive_to_maxcompute | types_column_map | 1GB | 1GB | 60 | 166404096 | True |
| iceberg_to_paimon | orders_clean | 1GB | 1GB | 60 | 171368448 | True |
| iceberg_to_paimon | orders_mismatch | 1GB | 1GB | 60 | 174026752 | True |
| iceberg_to_paimon | orders_where | 1GB | 1GB | 60 | 170119168 | True |
| iceberg_to_paimon | lineitem_volume | 1GB | 1GB | 60 | 341270528 | True |
| iceberg_to_paimon | store_sales_clean | 1GB | 1GB | 60 | 211083264 | True |
| iceberg_to_paimon | store_sales_where | 1GB | 1GB | 60 | 217128960 | True |
| iceberg_to_paimon | trips_clean | 1GB | 1GB | 60 | 218152960 | True |
| iceberg_to_paimon | trips_mismatch | 1GB | 1GB | 60 | 214274048 | True |
| iceberg_to_paimon | trips_where | 1GB | 1GB | 60 | 205910016 | True |
| iceberg_to_paimon | trips_keyless | 1GB | 1GB | 60 | 213098496 | True |
| iceberg_to_paimon | trips_volume | 1GB | 1GB | 60 | 425734144 | True |
| iceberg_to_paimon | types_clean | 1GB | 1GB | 60 | 196276224 | True |
| iceberg_to_paimon | types_mismatch | 1GB | 1GB | 60 | 201318400 | True |
| iceberg_to_paimon | types_composite | 1GB | 1GB | 60 | 200183808 | True |
| iceberg_to_paimon | types_keyless | 1GB | 1GB | 60 | 195805184 | True |
| iceberg_to_paimon | types_where | 1GB | 1GB | 60 | 189935616 | True |
| iceberg_to_paimon | types_schema | 1GB | 1GB | 60 | 5390336 | True |
| iceberg_to_paimon | types_duplicate | 1GB | 1GB | 60 | 194588672 | True |
| iceberg_to_paimon | types_column_map | 1GB | 1GB | 60 | 199663616 | True |
| iceberg_to_maxcompute | orders_clean | 1GB | 1GB | 60 | 164192256 | True |
| iceberg_to_maxcompute | orders_mismatch | 1GB | 1GB | 60 | 167157760 | True |
| iceberg_to_maxcompute | orders_where | 1GB | 1GB | 60 | 166301696 | True |
| iceberg_to_maxcompute | lineitem_volume | 1GB | 1GB | 60 | 244764672 | True |
| iceberg_to_maxcompute | store_sales_clean | 1GB | 1GB | 60 | 175714304 | True |
| iceberg_to_maxcompute | store_sales_where | 1GB | 1GB | 60 | 174223360 | True |
| iceberg_to_maxcompute | trips_clean | 1GB | 1GB | 60 | 167919616 | True |
| iceberg_to_maxcompute | trips_mismatch | 1GB | 1GB | 60 | 168124416 | True |
| iceberg_to_maxcompute | trips_where | 1GB | 1GB | 60 | 166035456 | True |
| iceberg_to_maxcompute | trips_keyless | 1GB | 1GB | 60 | 165097472 | True |
| iceberg_to_maxcompute | trips_volume | 1GB | 1GB | 60 | 265531392 | True |
| iceberg_to_maxcompute | types_clean | 1GB | 1GB | 60 | 165924864 | True |
| iceberg_to_maxcompute | types_mismatch | 1GB | 1GB | 60 | 169279488 | True |
| iceberg_to_maxcompute | types_composite | 1GB | 1GB | 60 | 170991616 | True |
| iceberg_to_maxcompute | types_keyless | 1GB | 1GB | 60 | 166055936 | True |
| iceberg_to_maxcompute | types_where | 1GB | 1GB | 60 | 169713664 | True |
| iceberg_to_maxcompute | types_schema | 1GB | 1GB | 60 | 5394432 | True |
| iceberg_to_maxcompute | types_duplicate | 1GB | 1GB | 60 | 166744064 | True |
| iceberg_to_maxcompute | types_column_map | 1GB | 1GB | 60 | 171937792 | True |
| mssql_to_hive | orders_clean | 1GB | 1GB | 60 | 155492352 | True |
| mssql_to_hive | orders_mismatch | 1GB | 1GB | 60 | 157954048 | True |
| mssql_to_hive | orders_where | 1GB | 1GB | 60 | 156909568 | True |
| mssql_to_hive | lineitem_volume | 1GB | 1GB | 60 | 236134400 | True |
| mssql_to_hive | store_sales_clean | 1GB | 1GB | 60 | 162021376 | True |
| mssql_to_hive | store_sales_where | 1GB | 1GB | 60 | 159662080 | True |
| mssql_to_hive | trips_clean | 1GB | 1GB | 60 | 157474816 | True |
| mssql_to_hive | trips_mismatch | 1GB | 1GB | 60 | 162562048 | True |
| mssql_to_hive | trips_where | 1GB | 1GB | 60 | 158650368 | True |
| mssql_to_hive | trips_keyless | 1GB | 1GB | 60 | 158703616 | True |
| mssql_to_hive | trips_volume | 1GB | 1GB | 60 | 267948032 | True |
| mssql_to_hive | types_clean | 1GB | 1GB | 60 | 158715904 | True |
| mssql_to_hive | types_mismatch | 1GB | 1GB | 60 | 162656256 | True |
| mssql_to_hive | types_composite | 1GB | 1GB | 60 | 163368960 | True |
| mssql_to_hive | types_keyless | 1GB | 1GB | 60 | 156958720 | True |
| mssql_to_hive | types_where | 1GB | 1GB | 60 | 157646848 | True |
| mssql_to_hive | types_schema | 1GB | 1GB | 60 | 5386240 | True |
| mssql_to_hive | types_duplicate | 1GB | 1GB | 60 | 159440896 | True |
| mssql_to_hive | types_column_map | 1GB | 1GB | 60 | 157515776 | True |
| mssql_to_iceberg | orders_clean | 1GB | 1GB | 60 | 155758592 | True |
| mssql_to_iceberg | orders_mismatch | 1GB | 1GB | 60 | 160657408 | True |
| mssql_to_iceberg | orders_where | 1GB | 1GB | 60 | 156819456 | True |
| mssql_to_iceberg | lineitem_volume | 1GB | 1GB | 60 | 239640576 | True |
| mssql_to_iceberg | store_sales_clean | 1GB | 1GB | 60 | 161665024 | True |
| mssql_to_iceberg | store_sales_where | 1GB | 1GB | 60 | 160444416 | True |
| mssql_to_iceberg | trips_clean | 1GB | 1GB | 60 | 161890304 | True |
| mssql_to_iceberg | trips_mismatch | 1GB | 1GB | 60 | 163704832 | True |
| mssql_to_iceberg | trips_where | 1GB | 1GB | 60 | 160284672 | True |
| mssql_to_iceberg | trips_keyless | 1GB | 1GB | 60 | 159657984 | True |
| mssql_to_iceberg | trips_volume | 1GB | 1GB | 60 | 266399744 | True |
| mssql_to_iceberg | types_clean | 1GB | 1GB | 60 | 159641600 | True |
| mssql_to_iceberg | types_mismatch | 1GB | 1GB | 60 | 159731712 | True |
| mssql_to_iceberg | types_composite | 1GB | 1GB | 60 | 162869248 | True |
| mssql_to_iceberg | types_keyless | 1GB | 1GB | 60 | 156233728 | True |
| mssql_to_iceberg | types_where | 1GB | 1GB | 60 | 157999104 | True |
| mssql_to_iceberg | types_schema | 1GB | 1GB | 60 | 5390336 | True |
| mssql_to_iceberg | types_duplicate | 1GB | 1GB | 60 | 162336768 | True |
| mssql_to_iceberg | types_column_map | 1GB | 1GB | 60 | 158474240 | True |
| mssql_to_paimon | orders_clean | 1GB | 1GB | 60 | 160063488 | True |
| mssql_to_paimon | orders_mismatch | 1GB | 1GB | 60 | 164020224 | True |
| mssql_to_paimon | orders_where | 1GB | 1GB | 60 | 159690752 | True |
| mssql_to_paimon | lineitem_volume | 1GB | 1GB | 60 | 307134464 | True |
| mssql_to_paimon | store_sales_clean | 1GB | 1GB | 60 | 203554816 | True |
| mssql_to_paimon | store_sales_where | 1GB | 1GB | 60 | 199802880 | True |
| mssql_to_paimon | trips_clean | 1GB | 1GB | 60 | 203096064 | True |
| mssql_to_paimon | trips_mismatch | 1GB | 1GB | 60 | 197656576 | True |
| mssql_to_paimon | trips_where | 1GB | 1GB | 60 | 187777024 | True |
| mssql_to_paimon | trips_keyless | 1GB | 1GB | 60 | 201617408 | True |
| mssql_to_paimon | trips_volume | 1GB | 1GB | 60 | 375160832 | True |
| mssql_to_paimon | types_clean | 1GB | 1GB | 60 | 185090048 | True |
| mssql_to_paimon | types_mismatch | 1GB | 1GB | 60 | 184774656 | True |
| mssql_to_paimon | types_composite | 1GB | 1GB | 60 | 188334080 | True |
| mssql_to_paimon | types_keyless | 1GB | 1GB | 60 | 184463360 | True |
| mssql_to_paimon | types_where | 1GB | 1GB | 60 | 178200576 | True |
| mssql_to_paimon | types_schema | 1GB | 1GB | 60 | 5386240 | True |
| mssql_to_paimon | types_duplicate | 1GB | 1GB | 60 | 185511936 | True |
| mssql_to_paimon | types_column_map | 1GB | 1GB | 60 | 184557568 | True |

## Coverage

| key | value |
|---|---|
| aws_hive | {"source": 38, "destination": 19} |
| dlf_paimon | {"source": 0, "destination": 57} |
| maxcompute | {"source": 0, "destination": 38} |
| aws_iceberg | {"source": 38, "destination": 19} |
| mssql | {"source": 57, "destination": 0} |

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
| passed | 133 |
| failed | 0 |
| seed_ok | 59 |
| seed_failed | 0 |
| duration_ms | 1918357 |
| max_peak_rss_bytes | 425734144 |
| staged_bytes | 497876422 |
| workers | 4 |
| wall_clock_ms | 980123 |
| target_minutes | 15 |
| within_target | False |
| kept | False |

## Machine-readable data

Full per-run data: [`e2e-benchmark-volume.json`](e2e-benchmark-volume.json)
