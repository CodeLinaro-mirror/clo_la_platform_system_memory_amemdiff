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
import tempfile
import shutil

from android_device import AndroidDevice
from utils_results_summary import write_results_summary
from runnables.run_system_probe.system_probe_interface import (
    ProbeResultConfig)
from runnables.run_system_probe.system_probe_procrank import ProcrankData
from runnables.run_system_probe.system_probe_dumpsys_meminfo import (
    DumpsysMeminfoData)
from runnables.run_system_probe.system_probe_proc_meminfo import ProcMeminfoData


class UtilsResultsSummaryTest(unittest.TestCase):
    def setUp(self):
        self.output_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.output_dir)

    def test_write_results_summary_single_device(self):
        mock_device = MagicMock(spec=AndroidDevice, device_name="test_device_1")
        meminfo_result = ProcMeminfoData(
            android_device=mock_device,
            probe_result_config=ProbeResultConfig(
                system_probe_name="SystemProbeProcMeminfo_mean",
                is_aggregate=True,
            ),
            data={
                'mem_total': 8_000_000, 'mem_free': 1000, 'mem_available': 4000
            },
        )

        procrank_result = ProcrankData(
            android_device=mock_device,
            probe_result_config=ProbeResultConfig(
                system_probe_name="SystemProbeProcrank_mean",
                is_aggregate=True,
            ),
            data={
                "proc1": {'pss': 300},
                "proc2": {'pss': 700},
                "proc3": {'pss': 100},
                "proc_missing_from_dumpsys": {'pss': 30},
                (
                    "procs_with_super_long_names_are_concatenated_because_it_"
                    "messes_up_the_output_and_is_unnecessary"
                ): {'pss': 10},
            },
        )

        dumpsys_result = DumpsysMeminfoData(
            android_device=mock_device,
            probe_result_config=ProbeResultConfig(
                system_probe_name="SystemProbeDumpsysMeminfo_mean",
                is_aggregate=True,
            ),
            data={
                "proc1": {
                    ".apk mmap": {
                        'pss_total': 100,
                        'private_dirty': 25,
                        'private_clean': 50,
                    },
                    ".art mmap": {
                        'pss_total': 200,
                        'private_dirty': 50,
                        'private_clean': 100,
                    },
                    "TOTAL": {
                        'pss_total': 300,
                        'private_dirty': 50,
                        'private_clean': 100,
                    },
                },
                "proc2": {
                    ".apk mmap": {
                        'pss_total': 500,
                        'private_dirty': 200,
                        'private_clean': 150,
                    },
                    ".art mmap": {
                        'pss_total': 400,
                        'private_dirty': 100,
                        'private_clean': 150,
                    },
                    "TOTAL": {
                        'pss_total': 700,
                        'private_dirty': 300,
                        'private_clean': 100,
                    },
                },
            },
        )

        mock_device_2 = MagicMock(
            spec=AndroidDevice, device_name="test_device_2")
        meminfo_result_2 = ProcMeminfoData(
            android_device=mock_device_2,
            probe_result_config=ProbeResultConfig(
                system_probe_name="SystemProbeProcMeminfo_mean",
                is_aggregate=True,
            ),
            data={
                'mem_total': 8_000_000, 'mem_free': 2000, 'mem_available': 5000
            },
        )
        procrank_result_2 = ProcrankData(
            android_device=mock_device_2,
            probe_result_config=ProbeResultConfig(
                system_probe_name="SystemProbeProcrank_mean",
                is_aggregate=True,
            ),
            data={
                "proc1": {'pss': 350},
                "proc2": {'pss': 750},
                "proc3": {'pss': 150},
                "proc_missing_from_dumpsys": {'pss': 40},
                (
                    "procs_with_super_long_names_are_concatenated_because_it_"
                    "messes_up_the_output_and_is_unnecessary"
                ): {'pss': 20},
            },
        )
        dumpsys_result_2 = DumpsysMeminfoData(
            android_device=mock_device_2,
            probe_result_config=ProbeResultConfig(
                system_probe_name="SystemProbeDumpsysMeminfo_mean",
                is_aggregate=True,
            ),
            data={
                "proc1": {
                    ".apk mmap": {
                        'pss_total': 120,
                        'private_dirty': 30,
                        'private_clean': 60,
                    },
                    ".art mmap": {
                        'pss_total': 230,
                        'private_dirty': 60,
                        'private_clean': 110,
                    },
                    "TOTAL": {
                        'pss_total': 350,
                        'private_dirty': 90,
                        'private_clean': 170,
                    },
                },
                "proc2": {
                    ".apk mmap": {
                        'pss_total': 400,
                        'private_dirty': 210,
                        'private_clean': 100,
                    },
                    ".art mmap": {
                        'pss_total': 350,
                        'private_dirty': 110,
                        'private_clean': 10,
                    },
                    "TOTAL": {
                        'pss_total': 750,
                        'private_dirty': 320,
                        'private_clean': 110,
                    },
                },
            },
        )
        results = [
            procrank_result,
            dumpsys_result,
            meminfo_result,
            procrank_result_2,
            dumpsys_result_2,
            meminfo_result_2,
        ]

        with patch(
            "utils_results_summary.make_and_write_file"
        ) as mock_make_and_write:
            write_results_summary(results, self.output_dir)

            mock_make_and_write.assert_called_once()
            call_args = mock_make_and_write.call_args[0]
            self.assertEqual(call_args[0], self.output_dir)
            self.assertEqual(call_args[1], "results_summary.txt")

            summary_content = call_args[2]
            expected_content = """\
Memory used increase  =  -1,000 / 8,000,000  =  -0.01%

--- Summary for device: test_device_1 ---
MemTotal                                    8,000,000 KB   (100%)
    MemFree                                         1,000 KB    ( 0%)
    MemAvailable                                    4,000 KB    ( 0%)
    MemUsed                                     7,996,000 KB   (100%)
        Kernel and System                           7,994,860 KB   (100%)
        Userspace                                       1,140 KB    ( 0%)
            proc2                                             700 KB    ( 0%)
                shared                                            300 KB    (43%)
                private_clean                                     100 KB    (14%)
                private_dirty                                     300 KB    (43%)
            proc1                                             300 KB    ( 0%)
                shared                                            150 KB    (50%)
                private_clean                                     100 KB    (33%)
                private_dirty                                      50 KB    (17%)
            proc3                                             100 KB    ( 0%)
            proc_missing_from_dumpsys                          30 KB    ( 0%)
            procs_with_super_long_names_...                    10 KB    ( 0%)


--- Summary for device: test_device_2 ---
MemTotal                                    8,000,000 KB   (100%)
    MemFree                                         2,000 KB    ( 0%)
    MemAvailable                                    5,000 KB    ( 0%)
    MemUsed                                     7,995,000 KB   (100%)
        Kernel and System                           7,993,690 KB   (100%)
        Userspace                                       1,310 KB    ( 0%)
            proc2                                             750 KB    ( 0%)
                shared                                            320 KB    (43%)
                private_clean                                     110 KB    (15%)
                private_dirty                                     320 KB    (43%)
            proc1                                             350 KB    ( 0%)
                shared                                             90 KB    (26%)
                private_clean                                     170 KB    (49%)
                private_dirty                                      90 KB    (26%)
            proc3                                             150 KB    ( 0%)
            proc_missing_from_dumpsys                          40 KB    ( 0%)
            procs_with_super_long_names_...                    20 KB    ( 0%)


--- Summary for device: test_device_2 - test_device_1 ---
MemTotal                                            0 KB
    MemFree                                         1,000 KB
    MemAvailable                                    1,000 KB
    MemUsed                                        -1,000 KB
        Kernel and System                              -1,170 KB   (117%)
        Userspace                                         170 KB   (-17%)
            proc3                                              50 KB
            proc2                                              50 KB
                shared                                             20 KB    (40%)
                private_clean                                      10 KB    (20%)
                private_dirty                                      20 KB    (40%)
            proc1                                              50 KB
                shared                                            -60 KB  (-120%)
                private_clean                                      70 KB   (140%)
                private_dirty                                      40 KB    (80%)
            procs_with_super_long_names_...                    10 KB
            proc_missing_from_dumpsys                          10 KB


"""
            self.assertEqual(expected_content, summary_content)



if __name__ == "__main__":
    unittest.main()
