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

from runnables.run_system_probe.system_probe_dumpsys_meminfo import (
    SystemProbeDumpsysMeminfo, DumpsysMeminfoData)
from runnables.run_system_probe.system_probe_interface import ProbeResultConfig
from runnables.runnable_data import RunnableData
from android_device import AndroidDevice


PROCRANK_STDOUT = """
system_server 1412
procrank 7383
com.android.systemui 1934
com.google.android.gms.persistent 2586
com.google.android.googlequicksearchbox:interactor 2924
com.google.android.as 2951
"""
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

    @patch("adb.Adb.adb_command")
    def test_run_analysis(self, mock_adb_command):
        mock_adb_command.side_effect = [
            MagicMock(stdout="16384"),
            MagicMock(stdout="some.build.fingerprint"),
            MagicMock(stdout=PROCRANK_STDOUT),
            # `dympsys meminfo <PID>` called for each PID returned
            # by procrank. See PROCRANK_STDOUT.
            MagicMock(stdout=DUMPSYS_OUTPUT),
            MagicMock(stdout=DUMPSYS_OUTPUT),
            MagicMock(stdout=DUMPSYS_OUTPUT),
            MagicMock(stdout=DUMPSYS_OUTPUT),
            MagicMock(stdout=DUMPSYS_OUTPUT),
            MagicMock(stdout=DUMPSYS_OUTPUT),
        ]
        probe = SystemProbeDumpsysMeminfo()
        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(
            "test_serial", "test_device")

        result = probe._run_analysis(runnable_data)

        self.assertIsInstance(result, DumpsysMeminfoData)
        self.assertEqual(
            list(result.data.keys()),
            [
                "system_server",
                "procrank",
                "com.android.systemui",
                "com.google.android.gms.persistent",
                "com.google.android.googlequicksearchbox:interactor",
                "com.google.android.as",
            ]
        )
        self.assertEqual(
            result.data["system_server"][".apk mmap"],
            {
                "pss_total": 135418,
                "private_dirty": 0,
                "private_clean": 96752,
                "swap_dirty": 0,
                "rss_total": 185792,
                "heap_size": 0,
                "heap_alloc": 0,
                "heap_free": 0,
            }
        )

    def test_aggregate_across_all_results(self):
        device = AndroidDevice("test_serial", "test_device")
        config = ProbeResultConfig(
            system_probe_name="SystemProbeDumpsysMeminfo",
            workload_used="test_workload")
        data1 = DumpsysMeminfoData(
            device,
            config,
            data={
            "process_1": {
                '.apk mmap': {
                    "pss_total": 100,
                    "private_dirty": 100,
                    "private_clean": 100,
                    "swap_dirty": 100,
                    "rss_total": 100,
                    "heap_size": 100,
                    "heap_alloc": 100,
                    "heap_free": 100,
                },
                '.art mmap': {
                    "pss_total": 200,
                    "private_dirty": 200,
                    "private_clean": 200,
                    "swap_dirty": 200,
                    "rss_total": 200,
                    "heap_size": 200,
                    "heap_alloc": 200,
                    "heap_free": 200,
                },
            },
            "process_2": {
                '.apk mmap': {
                    "pss_total": 300,
                    "private_dirty": 300,
                    "private_clean": 300,
                    "swap_dirty": 300,
                    "rss_total": 300,
                    "heap_size": 300,
                    "heap_alloc": 300,
                    "heap_free": 300,
                },
                '.art mmap': {
                    "pss_total": 400,
                    "private_dirty": 400,
                    "private_clean": 400,
                    "swap_dirty": 400,
                    "rss_total": 400,
                    "heap_size": 400,
                    "heap_alloc": 400,
                    "heap_free": 400,
                },
            },
        })
        data1.workload_used = "test_workload"
        data2 = DumpsysMeminfoData(device, config, data={
            "process_1": {
                '.apk mmap': {
                    "pss_total": 500,
                    "private_dirty": 500,
                    "private_clean": 500,
                    "swap_dirty": 500,
                    "rss_total": 500,
                    "heap_size": 500,
                    "heap_alloc": 500,
                    "heap_free": 500,
                },
                '.art mmap': {
                    "pss_total": 600,
                    "private_dirty": 600,
                    "private_clean": 600,
                    "swap_dirty": 600,
                    "rss_total": 600,
                    "heap_size": 600,
                    "heap_alloc": 600,
                    "heap_free": 600,
                },
            },
            "process_2": {
                '.apk mmap': {
                    "pss_total": 700,
                    "private_dirty": 700,
                    "private_clean": 700,
                    "swap_dirty": 700,
                    "rss_total": 700,
                    "heap_size": 700,
                    "heap_alloc": 700,
                    "heap_free": 700,
                },
                '.art mmap': {
                    "pss_total": 800,
                    "private_dirty": 800,
                    "private_clean": 800,
                    "swap_dirty": 800,
                    "rss_total": 800,
                    "heap_size": 800,
                    "heap_alloc": 800,
                    "heap_free": 800,
                },
            },
        })
        data2.workload_used = "test_workload"

        aggregated_result = DumpsysMeminfoData.aggregate_across_all_results(
            [data1, data2], sum, "sum")
        aggregated_data = aggregated_result.data

        expected_data = {
            'process_1': {
                '.apk mmap': {
                    "pss_total": 300.0,
                    "private_dirty": 300.0,
                    "private_clean": 300.0,
                    "swap_dirty": 300.0,
                    "rss_total": 300.0,
                    "heap_size": 300.0,
                    "heap_alloc": 300.0,
                    "heap_free": 300.0
                }, '.art mmap': {
                    "pss_total": 400.0,
                    "private_dirty": 400.0,
                    "private_clean": 400.0,
                    "swap_dirty": 400.0,
                    "rss_total": 400.0,
                    "heap_size": 400.0,
                    "heap_alloc": 400.0,
                    "heap_free": 400.0
                }
            }, 'process_2': {
                '.apk mmap': {
                    "pss_total": 500.0,
                    "private_dirty": 500.0,
                    "private_clean": 500.0,
                    "swap_dirty": 500.0,
                    "rss_total": 500.0,
                    "heap_size": 500.0,
                    "heap_alloc": 500.0,
                    "heap_free": 500.0
                }, '.art mmap': {
                    "pss_total": 600.0,
                    "private_dirty": 600.0,
                    "private_clean": 600.0,
                    "swap_dirty": 600.0,
                    "rss_total": 600.0,
                    "heap_size": 600.0,
                    "heap_alloc": 600.0,
                    "heap_free": 600.0,
                }
            }
        }
        self.assertEqual(aggregated_data, expected_data)

    def test_get_csv_data(self):
        device = AndroidDevice("test_serial", "test_device")
        config = ProbeResultConfig(
            system_probe_name="SystemProbeDumpsysMeminfo",
            workload_used="test_workload")

        # Test with empty data
        empty_data = DumpsysMeminfoData(device, config, data={})
        self.assertEqual(empty_data.get_csv_data(), "")

        # Test with data
        data = DumpsysMeminfoData(
            device, config, data={
                "process_1": {
                    '.apk mmap': {
                        "pss_total": 500,
                        "private_dirty": 500,
                        "private_clean": 500,
                        "swap_dirty": 500,
                        "rss_total": 500,
                        "heap_size": 500,
                        "heap_alloc": 500,
                        "heap_free": 500,
                    },
                    '.art mmap': {
                        "pss_total": 600,
                        "private_dirty": 600,
                        "private_clean": 600,
                        "swap_dirty": 600,
                        "rss_total": 600,
                        "heap_size": 600,
                        "heap_alloc": 600,
                        "heap_free": 600,
                    },
                }
            }
        )

        csv_data = data.get_csv_data()

        expected_csv = (
            "map_name,process_name,pss_total,private_dirty,private_clean,"
            "swap_dirty,rss_total,heap_size,heap_alloc,heap_free\r\n"
            ".apk mmap,process_1,500,500,500,500,500,500,500,500\r\n"
            ".art mmap,process_1,600,600,600,600,600,600,600,600\r\n"
        )
        self.assertEqual(csv_data, expected_csv)



if __name__ == "__main__":
    unittest.main()
