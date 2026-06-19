#!/usr/bin/env python3
#
# Copyright (C) 2026 The Android Open Source Project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may not use this file except in compliance with the License.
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
import unittest
import sqlite3
import os
import tempfile
import textwrap
import shutil
import threading
from utils.utils_results import (
    write_device_details_file,
    write_all_results,
)


class UtilsResultsTest(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        # The functions in utils_results.py expect the db to be in the current
        # directory.
        self.original_cwd = os.getcwd()
        os.chdir(self.test_dir)
        self.db_lock = threading.Lock()
        self.conn = sqlite3.connect(":memory:")
        self.create_tables()
        self.insert_test_data()

    def tearDown(self):
        self.conn.close()
        os.chdir(self.original_cwd)
        shutil.rmtree(self.test_dir)

    def create_tables(self):
        cursor = self.conn.cursor()
        cursor.execute("""
        CREATE TABLE device_details (
            device_name TEXT,
            serial TEXT,
            page_size INTEGER,
            build_fingerprint TEXT
        )""")
        cursor.execute("""
        CREATE TABLE proc_meminfo (
            timestamp INTEGER,
            device_name TEXT,
            workload_name TEXT,
            metric_name TEXT,
            size INTEGER
        )""")
        cursor.execute("""
        CREATE TABLE dumpsys_meminfo (
            timestamp INTEGER,
            device_name TEXT,
            workload_name TEXT,
            process_name TEXT,
            memory_type TEXT,
            pss_total INTEGER,
            private_dirty INTEGER,
            private_clean INTEGER,
            swap_dirty INTEGER,
            rss_total INTEGER,
            heap_size INTEGER,
            heap_alloc INTEGER,
            heap_free INTEGER
        )""")
        cursor.execute("""
        CREATE TABLE procrank (
            timestamp INTEGER,
            device_name TEXT,
            workload_name TEXT,
            cmdline TEXT,
            vss INTEGER,
            rss INTEGER,
            pss INTEGER,
            uss INTEGER,
            swap INTEGER,
            pswap INTEGER,
            uswap INTEGER,
            zswap INTEGER
        )""")
        cursor.execute("""
        CREATE TABLE showmap (
            timestamp INTEGER,
            device_name TEXT,
            workload_name TEXT,
            object_name TEXT,
            process_name TEXT,
            library_name TEXT,
            virtual_size REAL,
            RSS REAL,
            PSS REAL,
            shared_clean REAL,
            shared_dirty REAL,
            private_clean REAL,
            private_dirty REAL,
            swap REAL,
            swapPSS REAL,
            Anon_HugePages REAL,
            Shmem_PmdMapped REAL,
            File_PmdMapped REAL,
            Shared_Hugetlb REAL,
            Private_Hugetlb REAL,
            Locked REAL,
            object_count REAL
        )""")
        cursor.execute("""\
        CREATE TABLE IF NOT EXISTS kernel_bootmem (
        id INTEGER PRIMARY KEY,
            timestamp TEXT NOT NULL,
            reboot_count INTEGER NOT NULL,
            probe_sample_count INTEGER NOT NULL,
            device_name TEXT NOT NULL,
            workload_name TEXT,
            ramdisk_sz_kb INTEGER,
            carveouts_sz_kb INTEGER,
            memmap_sz_kb INTEGER,
            early_large_system_hash_sz_kb INTEGER,
            early_pcpu_sz_kb INTEGER,
            kfence_pool_sz_kb INTEGER,
            log_buf_len_kb INTEGER,
            swiotlb_sz_kb INTEGER,
            crashkernel_sz_kb INTEGER,
            remaining_reserved_mem INTEGER,
            total_kernel_memory INTEGER
        )""")
        self.conn.commit()

    def insert_test_data(self):
        cursor = self.conn.cursor()
        cursor.execute("INSERT INTO device_details VALUES (?, ?, ?, ?)",
                       ('dev1', 'ser1', 4096, 'fingerprint1'))
        cursor.execute("INSERT INTO device_details VALUES (?, ?, ?, ?)",
                       ('dev2', 'ser2', 4096, 'fingerprint2'))

        # workload1 data
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (1, 'dev1', 'workload1', 'mem_total', 1000))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (1, 'dev1', 'workload1', 'mem_used', 500))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (1, 'dev1', 'workload1', 'mem_free', 500))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (1, 'dev1', 'workload1', 'mem_available', 500))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (1, 'dev2', 'workload1', 'mem_total', 2000))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (1, 'dev2', 'workload1', 'mem_used', 1000))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (1, 'dev2', 'workload1', 'mem_free', 1000))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (1, 'dev2', 'workload1', 'mem_available', 1000))
        # More data for averaging
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (2, 'dev1', 'workload1', 'mem_total', 1100))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (2, 'dev1', 'workload1', 'mem_used', 600))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (2, 'dev1', 'workload1', 'mem_free', 500))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (2, 'dev1', 'workload1', 'mem_available', 500))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (2, 'dev2', 'workload1', 'mem_total', 2100))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (2, 'dev2', 'workload1', 'mem_used', 1100))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (2, 'dev2', 'workload1', 'mem_free', 1000))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (2, 'dev2', 'workload1', 'mem_available', 1000))

        cursor.execute("INSERT INTO dumpsys_meminfo VALUES "
                       "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (1, 'dev1', 'workload1', 'proc1', 'TOTAL', 100, 10, 10,
                        10, 10, 10, 10, 10))
        cursor.execute("INSERT INTO dumpsys_meminfo VALUES "
                       "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (1, 'dev2', 'workload1', 'proc1', 'TOTAL', 200, 20, 20,
                        20, 20, 20, 20, 20))

        cursor.execute("INSERT INTO procrank VALUES "
                       "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (1, 'dev1', 'workload1', 'cmd1', 1, 2, 3, 4, 5, 6, 7, 8))
        cursor.execute("INSERT INTO procrank VALUES "
                       "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (1, 'dev2', 'workload1', 'cmd1', 2, 3, 4, 5, 6, 7, 8, 9))

        cursor.execute(
            "INSERT INTO showmap VALUES (" + ",".join(["?"]*22) + ")",
            (1, 'dev1', 'workload1', 'obj1', 'obj1', 'obj1', 1,2,3,4,5,
             6,7,8,9,10,11,12,13,14,15,16))
        cursor.execute(
            "INSERT INTO showmap VALUES (" + ",".join(["?"]*22) + ")",
            (1, 'dev2', 'workload1', 'obj1', 'obj1', 'obj1', 2,3,4,5,6,
             7,8,9,10,11,12,13,14,15,16,17))
        cursor.execute(
            "INSERT INTO kernel_bootmem VALUES "
            "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (None, '2026-02-05 15:00:00', 1, 1, 'dev1', 'workload1', 1024,
             2048, 4096, 128, 256, 64, 512, 32, 0, 8192, 16384))
        cursor.execute(
            "INSERT INTO kernel_bootmem VALUES "
            "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (None, '2026-02-05 15:00:00', 1, 1, 'dev2', 'workload1', 2048,
             4096, 8192, 256, 512, 128, 1024, 64, 0, 16384, 32768))

        self.conn.commit()

    def test_write_device_details_file(self):
        output_dir = "output"
        os.makedirs(output_dir)

        write_device_details_file(
            output_directory=output_dir,
            database_connection=self.conn,
            db_lock=self.db_lock,
        )

        output_file = os.path.join(output_dir, "device_details.csv")
        self.assertTrue(os.path.exists(output_file))
        with open(output_file, "r", encoding="UTF-8") as f:
            lines = f.readlines()
            self.assertEqual(len(lines), 3)
            self.assertEqual(
                lines[0].strip(),
                "device_name,serial,page_size,build_fingerprint")
            file_content = "".join(lines)
            self.assertIn("dev1,ser1,4096,fingerprint1", file_content)
            self.assertIn("dev2,ser2,4096,fingerprint2", file_content)

    def test_write_all_results(self):
        output_dir = "output"
        os.makedirs(output_dir)

        write_all_results(
            output_directory=output_dir,
            database_connection=self.conn,
            db_lock=self.db_lock,
        )

        expected_output_files = [
            "results_summary.txt",
            "results_summary_PER_PROCESSES.csv",
            "results_summary_DEVICE_TOTALS.csv",
            "MEAN_DIFF_workload1_procrank.csv",
            "MEAN_DIFF_workload1_proc_meminfo.csv",
            "MEAN_DIFF_workload1_showmap.csv",
            "MEAN_workload1_showmap.csv",
            "MEAN_workload1_procrank.csv",
            "MEAN_workload1_dumpsys_meminfo.csv",
            "MEAN_workload1_proc_meminfo.csv",
            "ALL_workload1_kernel_bootmem.csv",
            "ALL_workload1_showmap.csv",
            "ALL_workload1_procrank.csv",
            "ALL_workload1_dumpsys_meminfo.csv",
            "ALL_workload1_proc_meminfo.csv",
        ]
        expected_output_files.sort()
        actual_output_files = os.listdir(output_dir)
        actual_output_files.sort()
        self.assertEqual(expected_output_files, actual_output_files)

    def test_write_results_summary_markdown(self):
        output_dir = "output"
        os.makedirs(output_dir)

        write_all_results(
            output_directory=output_dir,
            database_connection=self.conn,
            db_lock=self.db_lock,
        )

        results_summary_path = os.path.join(output_dir, "results_summary.txt")
        self.assertTrue(os.path.exists(results_summary_path))
        with open(results_summary_path, "r", encoding="UTF-8") as f:
            actual_summary = f.read().strip()

        # pylint: disable=line-too-long
        expected_summary = textwrap.dedent("""\
        | metric        | workload  | dev1 (KB) | dev2 (KB) | dev2 - dev1 (KB) | description                          |
        | :-------------| :---------| ---------:| ---------:| ----------------:| :------------------------------------|
        | mem_available | workload1 |       500 |     1,000 |              500 | Estimate available for new programs. |
        | mem_free      | workload1 |       500 |     1,000 |              500 | The sum of LowFree + HighFree.       |
        | mem_total     | workload1 |     1,050 |     2,050 |            1,000 | Linux Visible memory.                |
        | mem_total_ram | workload1 |    17,434 |    34,818 |           17,384 | Total RAM. MemTotal + kernel memory. |
        | mem_used      | workload1 |       550 |     1,050 |              500 | Estimate. MemTotal - MemAvailable.   |

        | workload_name | process_name | dev2_private_dirty | dev1_private_dirty | dev2_private_clean | dev1_private_clean | dev2_pss_total | dev1_pss_total | dev2_shared | dev1_shared |
        | :-------------| :------------| ------------------:| ------------------:| ------------------:| ------------------:| --------------:| --------------:| -----------:| -----------:|
        | workload1     | proc1        |                 20 |                 10 |                 20 |                 10 |            200 |            100 |         160 |          80 |""")
        self.maxDiff = None
        self.assertMultiLineEqual(expected_summary, actual_summary)

    def test_handles_numeric_device_names(self):
        output_dir = "output"
        os.makedirs(output_dir)

        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM device_details")
        cursor.execute("DELETE FROM proc_meminfo")
        cursor.execute("DELETE FROM kernel_bootmem")
        cursor.execute("INSERT INTO device_details VALUES (?, ?, ?, ?)",
                       ('4dev', 'ser1', 4096, 'fingerprint1'))
        cursor.execute("INSERT INTO device_details VALUES (?, ?, ?, ?)",
                       ('dev2', 'ser2', 4096, 'fingerprint2'))

        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (1, '4dev', 'workload1', 'mem_total', 1000))
        cursor.execute("INSERT INTO proc_meminfo VALUES (?, ?, ?, ?, ?)",
                       (1, 'dev2', 'workload1', 'mem_total', 2000))
        cursor.execute(
            "INSERT INTO kernel_bootmem VALUES "
            "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (None, '2026-02-05 15:00:00', 1, 1, '4dev', 'workload1', 1024,
             2048, 4096, 128, 256, 64, 512, 32, 0, 8192, 16384))
        cursor.execute(
            "INSERT INTO kernel_bootmem VALUES "
            "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (None, '2026-02-05 15:00:00', 1, 1, 'dev2', 'workload1', 2048,
             4096, 8192, 256, 512, 128, 1024, 64, 0, 16384, 32768))
        self.conn.commit()

        write_all_results(
            output_directory=output_dir,
            database_connection=self.conn,
            db_lock=self.db_lock,
        )

        output_file = os.path.join(
            output_dir,
            "MEAN_DIFF_workload1_proc_meminfo.csv",
        )
        self.assertTrue(os.path.exists(output_file))
        with open(output_file, "r", encoding="UTF-8") as f:
            header = f.readlines()[0].strip()
            self.assertEqual(
                header,
                'workload_name,metric_name,dev2_size,4dev_size,size_diff_kb'
            )


if __name__ == "__main__":
    unittest.main()
