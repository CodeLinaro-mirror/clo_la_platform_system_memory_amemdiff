#!/usr/bin/env python3
#
# Copyright (C) 2025 The Android Open Source Project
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
import unittest
from unittest.mock import MagicMock, patch
from android_device import AndroidDevice
from runnables.run_system_probe.system_probe_dumpsys_meminfo import (
    SystemProbeDumpsysMeminfo)

DUMPSYS_OUTPUT = """
Applications Memory Usage (in Kilobytes):
Uptime: 11426525 Realtime: 66542674

** MEMINFO in pid 1412 [system] **
                   Pss  Private  Private  SwapPss      Rss     Heap     Heap     Heap
                 Total    Dirty    Clean    Dirty    Total     Size    Alloc     Free
                ------   ------   ------   ------   ------   ------   ------   ------
  Native Heap    48224    48208        0     1296    52064    86608    41651    39716
  Dalvik Heap    40318    40272        0        0    47568   524288    40588   483700
 Dalvik Other    12400    11696        0       16    13472
        Stack     6048     6032       16      128     6048
       Ashmem      240       48        0        0     2880
    Other dev      529        0      144        0     1840
     .so mmap    17729     2656     5888     1680   101440
    .jar mmap    46421        0    15808        0   171440
    .apk mmap   135418        0    96752        0   185792
    .ttf mmap       85        0       48        0      352
    .dex mmap    40083      384    17056       48    64416
    .oat mmap     1136        0      464        0    25552
    .art mmap     5508     5280       48        0    34016
   Other mmap     7659       16     3776        0    13760
   EGL mtrack    10352    10352        0        0    10352
    GL mtrack     7712     7712        0        0     7712
      Unknown     6449     3344     3104      146     8336
        TOTAL   389625   136000   143104     3314   747040   610896    82239   523416

 App Summary
                       Pss(KB)                        Rss(KB)
                        ------                         ------
           Java Heap:    45600                          81584
         Native Heap:    48208                          52064
                Code:   139056                         550400
               Stack:     6032                           6048
            Graphics:    18064                          18064
       Private Other:    22144
              System:   110521
             Unknown:                                   38880

           TOTAL PSS:   389625            TOTAL RSS:   747040       TOTAL SWAP PSS:     3314

 Objects
               Views:        0         ViewRootImpl:        0
         AppContexts:       76           Activities:        0
              Assets:       65        AssetManagers:        0
       Local Binders:      780        Proxy Binders:     3325
       Parcel memory:      386         Parcel count:      751
    Death Recipients:     1500             WebViews:        0

 Native Allocations
                         Count                       Total(kB)
                        ------                         ------
    Other (malloced):      795                             74
 Other (nonmalloced):     6179                           4576
   Bitmap (malloced):        1                              0
Bitmap (nonmalloced):        1                             12

 SQL
         MEMORY_USED:     1305
  PAGECACHE_OVERFLOW:      778          MALLOC_SIZE:       48

 DATABASES
      pgsz     dbsz   Lookaside(b) cache hits cache misses cache size  Dbname
PER CONNECTION STATS
        16     4816             65     5   163     6  /data/system_ce/0/healthconnect/healthconnect.db
        16      256             68    11   257     6  /data/system_de/0/accounts_de.db
        16      160                    0     0     0    (attached) ceDb: /data/system_ce/0/accounts_ce.db
        16      128             22     8   174     2  /data/system/appops/app_op_history_short_interval.db
        16      128             44     0   161     3  /data/system/appops/app_op_history_short_interval.db (1)
        16      272             21    11   180     2  /data/system/appops/app_op_history_long_interval.db
        16      272             24     0   158     2  /data/system/appops/app_op_history_long_interval.db (1)
POOL STATS
     cache hits  cache misses    cache size  Dbname
              0             0             0  /data/system/locksettings.db
              5           164             6  /data/system_ce/0/healthconnect/healthconnect.db
              0             0             0  /data/system/watchlist_report.db
             11           260             6  /data/system_de/0/accounts_de.db
              8           337             5  /data/system/appops/app_op_history_short_interval.db
              0             0             0  /data/system/recoverablekeystore.db
             11           340             4  /data/system/appops/app_op_history_long_interval.db
"""


# pylint: disable=protected-access
class SystemProbeDumpsysMeminfoTest(unittest.TestCase):
    def test_parse_dumpsys_meminfo(self):
        probe = SystemProbeDumpsysMeminfo()
        parsed_data = probe._parse_dumpsys_meminfo(DUMPSYS_OUTPUT)

        self.assertEqual(len(parsed_data), 18)
        self.assertEqual(parsed_data["Native Heap"]["pss_total"], 48224)
        self.assertEqual(parsed_data["Native Heap"]["private_dirty"], 48208)
        self.assertEqual(parsed_data["Dalvik Other"]["rss_total"], 13472)
        self.assertEqual(parsed_data["Dalvik Other"]["heap_size"], 0)
        self.assertEqual(parsed_data["TOTAL"]["pss_total"], 389625)
        self.assertEqual(parsed_data["TOTAL"]["heap_free"], 523416)

    @patch('runnables.run_system_probe.system_probe_dumpsys_meminfo.datetime')
    def test_insert_data_into_db(self, mock_datetime):
        # Arrange
        probe = SystemProbeDumpsysMeminfo()
        mock_datetime.now.return_value.strftime.return_value = (
            "01_27_2026_120000.123456")
        expected_timestamp = "01_27_2026_120000.1234"

        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        mock_device = MagicMock(spec=AndroidDevice)
        mock_device.device_name = "test_device"
        mock_device.db_connection = mock_conn
        mock_device.db_lock = MagicMock()

        all_processes_meminfo = {
            "system_server": {
                "Native Heap": {
                    "pss_total": 100, "private_dirty": 90, "private_clean": 10,
                    "swap_dirty": 5, "rss_total": 110, "heap_size": 200,
                    "heap_alloc": 150, "heap_free": 50
                }
            }
        }

        # Act
        probe._insert_data_into_db(
            all_processes_meminfo=all_processes_meminfo,
            device=mock_device,
            workload_name="test_workload",
            reboot_count=1,
            probe_sample_count=2,
        )

        # Assert
        mock_conn.commit.assert_called_once()

        # CREATE TABLE and INSERT INTO
        self.assertGreaterEqual(mock_cursor.execute.call_count, 2)

        # Verify last INSERT call
        insert_call = mock_cursor.execute.call_args_list[-1]
        sql_query = insert_call[0][0]
        row_data = insert_call[0][1]

        self.assertIn("INSERT INTO dumpsys_meminfo", sql_query)
        self.assertEqual(row_data, (
            expected_timestamp, 1, 2, "test_device", "test_workload",
            "system_server", "Native Heap",
            100, 90, 10, 5, 110, 200, 150, 50
        ))

    def test_insert_data_into_db_sanitizes_device_name(self):
        # Arrange
        probe = SystemProbeDumpsysMeminfo()
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        mock_device = MagicMock(spec=AndroidDevice)
        mock_device.device_name = "test device"
        mock_device.db_connection = mock_conn
        mock_device.db_lock = MagicMock()

        # Act
        probe._insert_data_into_db(
            all_processes_meminfo={
                "a": {
                    "b": {
                        "pss_total": 0, "private_dirty": 0,
                        "private_clean": 0, "swap_dirty": 0,
                        "rss_total": 0, "heap_size": 0, "heap_alloc": 0,
                        "heap_free": 0
                    }
                }
            },
            device=mock_device,
            workload_name="test_workload",
            reboot_count=1,
            probe_sample_count=1,
        )

        # Assert
        insert_call = mock_cursor.execute.call_args_list[-1]
        row_data = insert_call[0][1]
        self.assertIn("test_device", row_data)

if __name__ == "__main__":
    unittest.main()
