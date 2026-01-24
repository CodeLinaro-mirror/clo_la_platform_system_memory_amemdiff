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
import shutil
from utils_results import (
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
        self.conn = sqlite3.connect("amemdiff.db")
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
            "INSERT INTO showmap VALUES (" + ",".join(["?"]*20) + ")",
            (1, 'dev1', 'workload1', 'obj1', 1,2,3,4,5,6,7,8,9,10,
             11,12,13,14,15,16))
        cursor.execute(
            "INSERT INTO showmap VALUES (" + ",".join(["?"]*20) + ")",
            (1, 'dev2', 'workload1', 'obj1', 2,3,4,5,6,7,8,9,10,
             11,12,13,14,15,16,17))

        self.conn.commit()

    def test_write_device_details_file(self):
        output_dir = "output"
        os.makedirs(output_dir)
        write_device_details_file(output_dir)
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
        write_all_results(output_dir)

        # Check a few files to see if they are created.
        self.assertTrue(os.path.exists(
            os.path.join(output_dir, "ALL_workload1_proc_meminfo.csv")))
        self.assertTrue(os.path.exists(
            os.path.join(output_dir, "MEAN_workload1_proc_meminfo.csv")))
        self.assertTrue(os.path.exists(
            os.path.join(output_dir, "MEAN_DIFF_workload1_proc_meminfo.csv")))
        self.assertTrue(os.path.exists(
            os.path.join(output_dir, "results_summary.txt")))
        self.assertTrue(os.path.exists(
            os.path.join(output_dir, "results_summary_DEVICE_TOTALS.csv")))
        self.assertTrue(os.path.exists(
            os.path.join(output_dir, "results_summary_PER_PROCESSES.csv")))


if __name__ == "__main__":
    unittest.main()
