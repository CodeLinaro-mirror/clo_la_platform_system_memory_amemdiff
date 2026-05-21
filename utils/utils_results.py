#!/usr/bin/env python3
#
# Copyright (C) 2026 The Android Open Source Project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
import csv
import os
import sqlite3
import threading
from typing import List, Any, Tuple
from utils.utils import list_to_markdown_table


PROCESSES_TO_DISPLAY = 7
TABLE_NAMES = [
    "proc_meminfo", "dumpsys_meminfo", "procrank", "showmap", "kernel_bootmem"
]


def write_device_details_file(
    *,
    output_directory: str,
    database_connection: sqlite3.Connection,
    db_lock: threading.Lock,
) -> None:
    with db_lock:
        cursor = database_connection.cursor()
        cursor.execute("""\
        SELECT
          device_name,
          serial,
          page_size,
          build_fingerprint
        FROM device_details
        """)
        headers = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
        output_file = os.path.join(output_directory, "device_details.csv")
        with open(output_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)


def write_all_results(
    *,
    output_directory: str,
    database_connection: sqlite3.Connection,
    db_lock: threading.Lock,
):
    """Write all results to the output directory."""

    with db_lock:
        # All raw results.
        _write_all_n_runs(output_directory, database_connection)

        # Aggregates.
        _write_aggregate_proc_meminfo(output_directory, database_connection)
        _write_aggregate_dumpsys_meminfo(output_directory, database_connection)
        _write_aggregate_procrank(output_directory, database_connection)
        _write_aggregate_showmap(output_directory, database_connection)

        # Aggregate diffs across devices.
        _write_aggregate_diffs_proc_meminfo(output_directory, database_connection)
        _write_aggregate_diffs_procrank(output_directory, database_connection)
        _write_aggregate_diffs_showmap(output_directory, database_connection)

        # Memory overview/summary.
        _write_results_summary(output_directory, database_connection)


def _write_aggregate_proc_meminfo(
    output_directory: str,
    database_connection: sqlite3.Connection,
) -> None:
    """Aggregates data for the proc_meminfo table data."""
    cursor = database_connection.cursor()

    # Query and aggregate.
    query = """\
    SELECT
      device_name, workload_name, metric_name, CAST(AVG(size) AS INT) AS avg_size_kb
    FROM proc_meminfo
    GROUP BY device_name, workload_name, metric_name
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    headers = [description[0] for description in cursor.description]

    # Write data.
    output_file = os.path.join(
        output_directory,
        (
            f"MEAN_{rows[0][headers.index('workload_name')]}_"
            "proc_meminfo.csv"
        )
    )
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def _write_aggregate_dumpsys_meminfo(
    output_directory: str,
    database_connection: sqlite3.Connection,
) -> None:
    """Aggregates data for the dumpsys_meminfo table data."""
    cursor = database_connection.cursor()

    # Query and aggregate.
    cursor.execute("""\
    SELECT
      timestamp,
      device_name,
      workload_name,
      process_name,
      memory_type,
      CAST(AVG(pss_total) AS INT) AS avg_pss_total,
      CAST(AVG(private_dirty) AS INT) AS avg_private_dirty,
      CAST(AVG(private_clean) AS INT) AS avg_private_clean,
      CAST(AVG(swap_dirty) AS INT) AS avg_swap_dirty,
      CAST(AVG(rss_total) AS INT) AS avg_rss_total,
      CAST(AVG(heap_size) AS INT) AS avg_heap_size,
      CAST(AVG(heap_alloc) AS INT) AS avg_heap_alloc,
      CAST(AVG(heap_free) AS INT) AS avg_heap_free
    FROM dumpsys_meminfo
    GROUP BY
      timestamp,
      device_name,
      workload_name,
      process_name,
      memory_type
    ORDER BY
      device_name ASC
    """)
    headers = [description[0] for description in cursor.description]
    rows = cursor.fetchall()

    # Write data.
    output_file = os.path.join(
        output_directory,
        (
            f"MEAN_{rows[0][headers.index('workload_name')]}_"
            "dumpsys_meminfo.csv"
        )
    )
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def _write_aggregate_procrank(
    output_directory: str,
    database_connection: sqlite3.Connection,
) -> None:
    """Aggregates data for the dumpsys_meminfo table data."""
    cursor = database_connection.cursor()

    # Query and aggregate.
    cursor.execute("""\
    SELECT
      device_name,
      workload_name,
      cmdline,
      CAST(AVG(vss) AS INT) AS avg_vss,
      CAST(AVG(rss) AS INT) AS avg_rss,
      CAST(AVG(pss) AS INT) AS avg_pss,
      CAST(AVG(uss) AS INT) AS avg_uss,
      CAST(AVG(swap) AS INT) AS avg_swap,
      CAST(AVG(pswap) AS INT) AS avg_pswap,
      CAST(AVG(uswap) AS INT) AS avg_uswap,
      CAST(AVG(zswap) AS INT) AS avg_zswap
    FROM procrank
    GROUP BY
      device_name,
      workload_name,
      cmdline
    """)
    headers = [description[0] for description in cursor.description]
    rows = cursor.fetchall()

    # Write data.
    output_file = os.path.join(
        output_directory,
        (
            f"MEAN_{rows[0][headers.index('workload_name')]}_"
            "procrank.csv"
        )
    )
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def _write_aggregate_showmap(
    output_directory: str,
    database_connection: sqlite3.Connection,
) -> None:
    """Aggregates data for the dumpsys_meminfo table data."""
    cursor = database_connection.cursor()

    # Query and aggregate.
    cursor.execute("""\
    SELECT
      device_name,
      workload_name,
      process_name,
      library_name,
      AVG(virtual_size),
      AVG(RSS),
      AVG(PSS),
      AVG(shared_clean),
      AVG(shared_dirty),
      AVG(private_clean),
      AVG(private_dirty),
      AVG(swap),
      AVG(swapPSS),
      AVG(Anon_HugePages),
      AVG(Shmem_PmdMapped),
      AVG(File_PmdMapped),
      AVG(Shared_Hugetlb),
      AVG(Private_Hugetlb),
      AVG(Locked),
      AVG(object_count)
    FROM showmap
    GROUP BY
      device_name,
      workload_name,
      process_name,
      library_name
    ORDER BY
      device_name,
      AVG(PSS) DESC
    """)
    headers = [description[0] for description in cursor.description]
    rows = cursor.fetchall()

    # Write data.
    output_file = os.path.join(
        output_directory,
        (
            f"MEAN_{rows[0][headers.index('workload_name')]}_"
            "showmap.csv"
        )
    )
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def _write_aggregate_diffs_proc_meminfo(
    output_directory: str,
    database_connection: sqlite3.Connection,
) -> None:
    """Aggregates and diffs /proc/meminfo data across devices."""
    cursor = database_connection.cursor()

    # Query device names.
    cursor.execute("""\
    SELECT device_name
    FROM proc_meminfo
    GROUP BY device_name
    ORDER BY device_name ASC
    """)
    device_names = [d[0] for d in cursor.fetchall()]
    if len(device_names) != 2:
        print(
            "WARNING. results_summary.txt abort. More than two devices "
            "were found while collecting results."
        )
        return

    # Query and aggregate.
    cursor.execute(f"""\
    SELECT
      workload_name,
      metric_name,
      MAX(CASE WHEN device_rank = 2 THEN avg_size_kb END)
        AS "{device_names[1]}_size",
      MAX(CASE WHEN device_rank = 1 THEN avg_size_kb END)
        AS "{device_names[0]}_size",
      MAX(CASE WHEN device_rank = 2 THEN avg_size_kb END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_size_kb END) AS size_diff_kb
    FROM (
      SELECT
        device_name,
        workload_name,
        metric_name,
        AVG(size) AS avg_size_kb,
        DENSE_RANK() OVER (ORDER BY device_name ASC) AS device_rank
      FROM proc_meminfo
      GROUP BY
        device_name,
        workload_name,
        metric_name
    ) AS subquery
    GROUP BY
      workload_name,
      metric_name
    """)
    headers = [description[0] for description in cursor.description]
    rows = cursor.fetchall()

    # Write data.
    output_file = os.path.join(
        output_directory,
        (
            f"MEAN_DIFF_{rows[0][headers.index('workload_name')]}_"
            "proc_meminfo.csv"
        )
    )
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def _write_aggregate_diffs_procrank(
    output_directory: str,
    database_connection: sqlite3.Connection,
) -> None:
    """Aggregates and diffs procrank data across devices."""
    cursor = database_connection.cursor()

    # Query device names.
    cursor.execute("""\
    SELECT device_name
    FROM procrank
    GROUP BY device_name
    ORDER BY device_name ASC
    """)
    device_names = [d[0] for d in cursor.fetchall()]
    if len(device_names) != 2:
        print(
            "WARNING. procrank diff abort. More than two devices "
            "were found while collecting results."
        )
        return

    # Query and aggregate.
    query = f"""\
    WITH procrank_aggregate AS (
      SELECT
        device_name,
        workload_name,
        cmdline,
        DENSE_RANK() OVER (ORDER BY device_name ASC) AS device_rank,
        AVG(vss) AS avg_vss,
        AVG(rss) AS avg_rss,
        AVG(pss) AS avg_pss,
        AVG(uss) AS avg_uss,
        AVG(swap) AS avg_swap,
        AVG(pswap) AS avg_pswap,
        AVG(uswap) AS avg_uswap,
        AVG(zswap) AS avg_zswap
      FROM procrank
      GROUP BY
        device_name,
        workload_name,
        cmdline
    )
    SELECT
      workload_name,
      cmdline,
      MAX(CASE WHEN device_rank = 2 THEN avg_vss END)
        AS "{device_names[1]}_vss",
      MAX(CASE WHEN device_rank = 1 THEN avg_vss END)
        AS "{device_names[0]}_vss",
      MAX(CASE WHEN device_rank = 2 THEN avg_vss END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_vss END) AS vss_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_rss END)
        AS "{device_names[1]}_rss",
      MAX(CASE WHEN device_rank = 1 THEN avg_rss END)
        AS "{device_names[0]}_rss",
      MAX(CASE WHEN device_rank = 2 THEN avg_rss END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_rss END) AS rss_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_pss END)
        AS "{device_names[1]}_pss",
      MAX(CASE WHEN device_rank = 1 THEN avg_pss END)
        AS "{device_names[0]}_pss",
      MAX(CASE WHEN device_rank = 2 THEN avg_pss END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_pss END) AS pss_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_uss END)
        AS "{device_names[1]}_uss",
      MAX(CASE WHEN device_rank = 1 THEN avg_uss END)
        AS "{device_names[0]}_uss",
      MAX(CASE WHEN device_rank = 2 THEN avg_uss END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_uss END) AS uss_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_swap END)
        AS "{device_names[1]}_swap",
      MAX(CASE WHEN device_rank = 1 THEN avg_swap END)
        AS "{device_names[0]}_swap",
      MAX(CASE WHEN device_rank = 2 THEN avg_swap END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_swap END) AS swap_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_pswap END)
        AS "{device_names[1]}_pswap",
      MAX(CASE WHEN device_rank = 1 THEN avg_pswap END)
        AS "{device_names[0]}_pswap",
      MAX(CASE WHEN device_rank = 2 THEN avg_pswap END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_pswap END) AS pswap_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_uswap END)
        AS "{device_names[1]}_uswap",
      MAX(CASE WHEN device_rank = 1 THEN avg_uswap END)
        AS "{device_names[0]}_uswap",
      MAX(CASE WHEN device_rank = 2 THEN avg_uswap END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_uswap END) AS uswap_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_zswap END)
        AS "{device_names[1]}_zswap",
      MAX(CASE WHEN device_rank = 1 THEN avg_zswap END)
        AS "{device_names[0]}_zswap",
      MAX(CASE WHEN device_rank = 2 THEN avg_zswap END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_zswap END) AS zswap_diff
    FROM procrank_aggregate
    GROUP BY
      workload_name,
      cmdline
    ORDER BY pss_diff DESC
    """
    cursor.execute(query)
    headers = [description[0] for description in cursor.description]
    rows = cursor.fetchall()

    if not rows:
        return

    # Write data.
    output_file = os.path.join(
        output_directory,
        (
            f"MEAN_DIFF_{rows[0][headers.index('workload_name')]}_"
            "procrank.csv"
        )
    )
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def _write_aggregate_diffs_showmap(
    output_directory: str,
    database_connection: sqlite3.Connection,
) -> None:
    """Aggregates and diffs showmap data across devices."""
    cursor = database_connection.cursor()

    # Query device names.
    cursor.execute("""\
    SELECT device_name
    FROM showmap
    GROUP BY device_name
    ORDER BY device_name ASC
    """)
    device_names = [d[0] for d in cursor.fetchall()]
    if len(device_names) != 2:
        print(
            "WARNING. showmap diff abort. More than two devices "
            "were found while collecting results."
        )
        return

    # Query and aggregate.
    query = f"""\
    WITH showmap_aggregate AS (
      SELECT
        device_name,
        workload_name,
        process_name,
        library_name,
        DENSE_RANK() OVER (ORDER BY device_name ASC) AS device_rank,
        AVG(virtual_size) AS avg_virtual_size,
        AVG(RSS) AS avg_RSS,
        AVG(PSS) AS avg_PSS,
        AVG(shared_clean) AS avg_shared_clean,
        AVG(shared_dirty) AS avg_shared_dirty,
        AVG(private_clean) AS avg_private_clean,
        AVG(private_dirty) AS avg_private_dirty,
        AVG(swap) AS avg_swap,
        AVG(swapPSS) AS avg_swapPSS,
        AVG(Anon_HugePages) AS avg_Anon_HugePages,
        AVG(Shmem_PmdMapped) AS avg_Shmem_PmdMapped,
        AVG(File_PmdMapped) AS avg_File_PmdMapped,
        AVG(Shared_Hugetlb) AS avg_Shared_Hugetlb,
        AVG(Private_Hugetlb) AS avg_Private_Hugetlb,
        AVG(Locked) AS avg_Locked,
        AVG(object_count) AS avg_object_count
      FROM showmap
      GROUP BY
        device_name,
        workload_name,
        process_name,
        library_name
    )
    SELECT
      workload_name,
      process_name,
      library_name,
      MAX(CASE WHEN device_rank = 2 THEN avg_virtual_size END)
        AS "{device_names[1]}_virtual_size",
      MAX(CASE WHEN device_rank = 1 THEN avg_virtual_size END)
        AS "{device_names[0]}_virtual_size",
      MAX(CASE WHEN device_rank = 2 THEN avg_virtual_size END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_virtual_size END) AS virtual_size_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_RSS END)
        AS "{device_names[1]}_RSS",
      MAX(CASE WHEN device_rank = 1 THEN avg_RSS END)
        AS "{device_names[0]}_RSS",
      MAX(CASE WHEN device_rank = 2 THEN avg_RSS END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_RSS END) AS RSS_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_PSS END)
        AS "{device_names[1]}_PSS",
      MAX(CASE WHEN device_rank = 1 THEN avg_PSS END)
        AS "{device_names[0]}_PSS",
      MAX(CASE WHEN device_rank = 2 THEN avg_PSS END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_PSS END) AS PSS_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_shared_clean END)
        AS "{device_names[1]}_shared_clean",
      MAX(CASE WHEN device_rank = 1 THEN avg_shared_clean END)
        AS "{device_names[0]}_shared_clean",
      MAX(CASE WHEN device_rank = 2 THEN avg_shared_clean END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_shared_clean END) AS shared_clean_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_shared_dirty END)
        AS "{device_names[1]}_shared_dirty",
      MAX(CASE WHEN device_rank = 1 THEN avg_shared_dirty END)
        AS "{device_names[0]}_shared_dirty",
      MAX(CASE WHEN device_rank = 2 THEN avg_shared_dirty END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_shared_dirty END) AS shared_dirty_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_private_clean END)
        AS "{device_names[1]}_private_clean",
      MAX(CASE WHEN device_rank = 1 THEN avg_private_clean END)
        AS "{device_names[0]}_private_clean",
      MAX(CASE WHEN device_rank = 2 THEN avg_private_clean END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_private_clean END) AS private_clean_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_private_dirty END)
        AS "{device_names[1]}_private_dirty",
      MAX(CASE WHEN device_rank = 1 THEN avg_private_dirty END)
        AS "{device_names[0]}_private_dirty",
      MAX(CASE WHEN device_rank = 2 THEN avg_private_dirty END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_private_dirty END) AS private_dirty_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_swap END)
        AS "{device_names[1]}_swap",
      MAX(CASE WHEN device_rank = 1 THEN avg_swap END)
        AS "{device_names[0]}_swap",
      MAX(CASE WHEN device_rank = 2 THEN avg_swap END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_swap END) AS swap_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_swapPSS END)
        AS "{device_names[1]}_swapPSS",
      MAX(CASE WHEN device_rank = 1 THEN avg_swapPSS END)
        AS "{device_names[0]}_swapPSS",
      MAX(CASE WHEN device_rank = 2 THEN avg_swapPSS END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_swapPSS END) AS swapPSS_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_Anon_HugePages END)
        AS "{device_names[1]}_Anon_HugePages",
      MAX(CASE WHEN device_rank = 1 THEN avg_Anon_HugePages END)
        AS "{device_names[0]}_Anon_HugePages",
      MAX(CASE WHEN device_rank = 2 THEN avg_Anon_HugePages END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_Anon_HugePages END) AS Anon_HugePages_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_Shmem_PmdMapped END)
        AS "{device_names[1]}_Shmem_PmdMapped",
      MAX(CASE WHEN device_rank = 1 THEN avg_Shmem_PmdMapped END)
        AS "{device_names[0]}_Shmem_PmdMapped",
      MAX(CASE WHEN device_rank = 2 THEN avg_Shmem_PmdMapped END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_Shmem_PmdMapped END) AS Shmem_PmdMapped_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_File_PmdMapped END)
        AS "{device_names[1]}_File_PmdMapped",
      MAX(CASE WHEN device_rank = 1 THEN avg_File_PmdMapped END)
        AS "{device_names[0]}_File_PmdMapped",
      MAX(CASE WHEN device_rank = 2 THEN avg_File_PmdMapped END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_File_PmdMapped END) AS File_PmdMapped_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_Shared_Hugetlb END)
        AS "{device_names[1]}_Shared_Hugetlb",
      MAX(CASE WHEN device_rank = 1 THEN avg_Shared_Hugetlb END)
        AS "{device_names[0]}_Shared_Hugetlb",
      MAX(CASE WHEN device_rank = 2 THEN avg_Shared_Hugetlb END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_Shared_Hugetlb END) AS Shared_Hugetlb_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_Private_Hugetlb END)
        AS "{device_names[1]}_Private_Hugetlb",
      MAX(CASE WHEN device_rank = 1 THEN avg_Private_Hugetlb END)
        AS "{device_names[0]}_Private_Hugetlb",
      MAX(CASE WHEN device_rank = 2 THEN avg_Private_Hugetlb END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_Private_Hugetlb END) AS Private_Hugetlb_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_Locked END)
        AS "{device_names[1]}_Locked",
      MAX(CASE WHEN device_rank = 1 THEN avg_Locked END)
        AS "{device_names[0]}_Locked",
      MAX(CASE WHEN device_rank = 2 THEN avg_Locked END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_Locked END) AS Locked_diff,
      MAX(CASE WHEN device_rank = 2 THEN avg_object_count END)
        AS "{device_names[1]}_object_count",
      MAX(CASE WHEN device_rank = 1 THEN avg_object_count END)
        AS "{device_names[0]}_object_count",
      MAX(CASE WHEN device_rank = 2 THEN avg_object_count END) -
      MAX(CASE WHEN device_rank = 1 THEN avg_object_count END) AS object_count_diff
    FROM showmap_aggregate
    GROUP BY
      workload_name,
      process_name,
      library_name
    ORDER BY PSS_diff DESC
    """
    cursor.execute(query)
    headers = [description[0] for description in cursor.description]
    rows = cursor.fetchall()

    if not rows:
        return

    # Write data.
    output_file = os.path.join(
        output_directory,
        (
            f"MEAN_DIFF_{rows[0][headers.index('workload_name')]}_"
            "showmap.csv"
        )
    )
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def _write_all_n_runs(
    output_directory: str,
    database_connection: sqlite3.Connection,
) -> None:
    """Write all N runs worth of data."""
    cursor = database_connection.cursor()

    for table_name in TABLE_NAMES:
        # Query data.
        cursor.execute(f"SELECT * FROM {table_name}")
        headers = [description[0] for description in cursor.description]
        rows = cursor.fetchall()

        # Write data.
        output_file = os.path.join(
            output_directory,
            (
                f"ALL_{rows[0][headers.index('workload_name')]}_"
                f"{table_name}.csv"
            )
        )
        with open(output_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)


def _write_results_summary(
    output_directory: str,
    sqlite_connection: sqlite3.Connection,
) -> None:
    # Memory: totals.
    rows, headers = _get_device_totals_summary_data(sqlite_connection)
    device_totals_markdown_table = list_to_markdown_table(rows, headers)
    output_file = os.path.join(
        output_directory, "results_summary_DEVICE_TOTALS.csv")
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    # Memory: per-process.
    rows, headers = _get_per_process_summary_data(sqlite_connection)
    processes_markdown_table = list_to_markdown_table(rows, headers)
    output_file = os.path.join(
        output_directory, "results_summary_PER_PROCESSES.csv")
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    # Markdown file containing all summary data.
    output_file = os.path.join(output_directory, "results_summary.txt")
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        f.write(
            f"{device_totals_markdown_table}\n\n"
            f"{processes_markdown_table}"
        )


def _get_device_totals_summary_data(
    sqlite_connection: sqlite3.Connection,
) -> Tuple[List[Tuple[Any, ...]], List[Any]]:
    """Queries memory totals from both devices."""
    cursor = sqlite_connection.cursor()

    # Query device names.
    cursor.execute("""\
    SELECT device_name
    FROM proc_meminfo
    GROUP BY device_name
    ORDER BY device_name ASC
    """)
    device_names = [d[0] for d in cursor.fetchall()]
    if len(device_names) != 2:
        print(
            "WARNING. There was an issue calculating memory totals. More than "
            "two devices were found while collecting results.\n"
            f"Device names: \n-{'\n-'.join(device_names)}"
        )
        return [], []

    # Query kernel boot memory for each device.
    kernel_memory = {}
    for device_name in device_names:
        cursor.execute(
            f"""\
            SELECT total_kernel_memory
            FROM kernel_bootmem
            WHERE device_name = '{device_name}'
            ORDER BY timestamp DESC
            LIMIT 1
            """
        )
        kernel_memory[device_name] = cursor.fetchall()[0][0]

    # Query device memory totals.
    sql = f"""\
    WITH proc_meminfo_aggregate AS (
      SELECT
        device_name,
        workload_name,
        metric_name,
        CAST(AVG(size) AS INT) AS avg_size_kb
      FROM proc_meminfo
      GROUP BY device_name, workload_name, metric_name
    ), totals AS (
      SELECT
        metric_name AS metric,
        workload_name AS workload,
        MAX(CASE WHEN device_name = '{device_names[1]}' THEN avg_size_kb END)
          AS "{device_names[1]}",
        MAX(CASE WHEN device_name = '{device_names[0]}' THEN avg_size_kb END)
          AS "{device_names[0]}",
        MAX(CASE WHEN device_name = '{device_names[1]}' THEN avg_size_kb END) -
        MAX(CASE WHEN device_name = '{device_names[0]}' THEN avg_size_kb END)
          AS "{device_names[1]} - {device_names[0]}"
      FROM
        proc_meminfo_aggregate
      WHERE
        metric_name IN (
          'mem_total', 'mem_used', 'mem_free', 'mem_available', 'mem_used')
      GROUP BY
        metric_name,
        workload_name
    ), totals_with_descriptions AS (
      SELECT
        metric,
        workload,
        "{device_names[0]}",
        "{device_names[1]}",
        "{device_names[1]}" - "{device_names[0]}",
        CASE metric
            WHEN 'mem_total_ram' THEN 'Total RAM. MemTotal + kernel memory.'
            WHEN 'mem_total'     THEN 'Linux Visible memory.'
            WHEN 'mem_available' THEN 'Estimate available for new programs.'
            WHEN 'mem_free'      THEN 'The sum of LowFree + HighFree.'
            WHEN 'mem_used'      THEN 'Estimate. MemTotal - MemAvailable.'
        END AS description
      FROM totals
    ), mem_total_ram AS (
      SELECT
        'mem_total_ram' AS metric,
        workload,
        ("{device_names[0]}" + "{kernel_memory[device_names[0]]}")
          AS '{device_names[0]} (KB)',
        ("{device_names[1]}" + "{kernel_memory[device_names[1]]}")
          AS '{device_names[1]} (KB)',
        ("{device_names[1]}" + "{kernel_memory[device_names[1]]}")
          - ("{device_names[0]}" + "{kernel_memory[device_names[0]]}")
          AS '{device_names[1]} - {device_names[0]} (KB)',
        'Total RAM. MemTotal + kernel memory.' AS description
      FROM totals where metric = 'mem_total'
    ), all_totals AS (
      SELECT *
      FROM mem_total_ram
      UNION
      SELECT *
      FROM totals_with_descriptions
    )

    SELECT *
    FROM all_totals
    ORDER BY workload, "{device_names[1]}" DESC
    """
    cursor.execute(sql)
    headers = [description[0] for description in cursor.description]
    rows = cursor.fetchall()
    return rows, headers


def _get_per_process_summary_data(
    sqlite_connection: sqlite3.Connection,
) -> Tuple[List[Tuple[Any]], List[Any]]:
    """Queries memory details from the top ten processes."""
    cursor = sqlite_connection.cursor()

    # Query device names.
    cursor.execute("""\
    SELECT device_name
    FROM proc_meminfo
    GROUP BY device_name
    ORDER BY device_name ASC
    """)
    device_names = [d[0] for d in cursor.fetchall()]
    if len(device_names) != 2:
        print(
            "WARNING. results_summary.txt abort. More than two devices "
            "were found while collecting results."
        )
        return []

    # Query device memory totals.
    sql = f"""\
    WITH dumpsys_aggregate AS (
    SELECT
      device_name,
      workload_name,
      process_name,
      memory_type,
      CAST(AVG(pss_total) AS INT) AS avg_pss_total,
      CAST(AVG(private_dirty) AS INT) AS avg_private_dirty,
      CAST(AVG(private_clean) AS INT) AS avg_private_clean,
      CAST(AVG(swap_dirty) AS INT) AS avg_swap_dirty,
      CAST(AVG(rss_total) AS INT) AS avg_rss_total,
      CAST(AVG(heap_size) AS INT) AS avg_heap_size,
      CAST(AVG(heap_alloc) AS INT) AS avg_heap_alloc,
      CAST(AVG(heap_free) AS INT) AS avg_heap_free
    FROM dumpsys_meminfo
    GROUP BY
      device_name,
      workload_name,
      process_name,
      memory_type
    ORDER BY
      device_name ASC
    )

    SELECT
      workload_name,
      process_name,
      MAX(CASE WHEN device_name = '{device_names[1]}'
        THEN avg_private_dirty END)
        AS "{device_names[1]}_private_dirty",
      MAX(CASE WHEN device_name = '{device_names[0]}'
        THEN avg_private_dirty END)
        AS "{device_names[0]}_private_dirty",
      MAX(CASE WHEN device_name = '{device_names[1]}'
        THEN avg_private_clean END)
        AS "{device_names[1]}_private_clean",
      MAX(CASE WHEN device_name = '{device_names[0]}'
        THEN avg_private_clean END)
        AS "{device_names[0]}_private_clean",
      MAX(CASE WHEN device_name = '{device_names[1]}'
        THEN avg_pss_total END)
        AS "{device_names[1]}_pss_total",
      MAX(CASE WHEN device_name = '{device_names[0]}'
        THEN avg_pss_total END)
        AS "{device_names[0]}_pss_total",
      MAX(CASE WHEN device_name = '{device_names[1]}'
        THEN avg_pss_total - (avg_private_clean + avg_private_dirty) END)
        AS "{device_names[1]}_shared",
      MAX(CASE WHEN device_name = '{device_names[0]}'
        THEN avg_pss_total - (avg_private_clean + avg_private_dirty) END)
        AS "{device_names[0]}_shared"
    FROM dumpsys_aggregate
    WHERE memory_type = 'TOTAL'
    GROUP BY workload_name, process_name;
    """
    cursor.execute(sql)
    headers = [description[0] for description in cursor.description]
    rows = cursor.fetchall()
    return rows, headers
