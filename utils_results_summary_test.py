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
from dataclasses import dataclass
import tempfile
import shutil

from android_device import AndroidDevice
from utils_results_summary import write_results_summary
from runnables.run_system_probe.system_probe_interface import (
    ProbeResultConfig, SystemProbeResult)
from runnables.run_system_probe.system_probe_dumpsys_meminfo import (
    DumpsysMeminfoEntry)
from runnables.run_system_probe.system_probe_procrank import ProcrankEntry


@dataclass
class TestDataclass:
    pss_total: int
    private_dirty: int
    private_clean: int
    swap_dirty: int
    rss_total: int
    heap_size: int
    heap_alloc: int
    heap_free: int


class UtilsResultsSummaryTest(unittest.TestCase):
    def setUp(self):
        self.output_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.output_dir)

    def test_write_results_summary_single_device(self):
        self.maxDiff = None
        mock_device = MagicMock(spec=AndroidDevice, device_name="test_device")

        meminfo_result = MagicMock(
            spec=SystemProbeResult,
            android_device=mock_device,
            probe_result_config=MagicMock(
                spec=ProbeResultConfig,
                system_probe_name="SystemProbeProcMeminfo_mean",
                is_aggregate=True,
            ),
            data={"MemTotal": 4000, "MemFree": 1000, "MemAvailable": 1500},
            name="SystemProbeProcMeminfo",
        )

        procrank_result = MagicMock(
            spec=SystemProbeResult,
            android_device=mock_device,
            probe_result_config=MagicMock(
                spec=ProbeResultConfig,
                system_probe_name="SystemProbeProcrank_mean",
                is_aggregate=True,
            ),
            name="SystemProbeProcrank",
            data={
                "proc1": ProcrankEntry(0, 0, 0, 300, 0, 0, 0, 0, 0, "proc1"),
                "proc2": ProcrankEntry(0, 0, 0, 700, 0, 0, 0, 0, 0, "proc2"),
                "proc3": ProcrankEntry(0, 0, 0, 100, 0, 0, 0, 0, 0, "proc3"),
                "proc_missing_from_dumpsys": ProcrankEntry(
                    0, 0, 0, 30, 0, 0, 0, 0, 0, "proc_missing_from_dumpsys"
                ),
                (
                    "procs_with_super_long_names_are_concatenated_because_it_"
                    "messes_up_the_output_and_is_unnecessary"
                ): ProcrankEntry(
                    0, 0, 0, 10, 0, 0, 0, 0, 0, "proc_missing_from_dumpsys"
                ),
            },
        )

        dumpsys_result = MagicMock(
            spec=SystemProbeResult,
            android_device=mock_device,
            probe_result_config=MagicMock(
                spec=ProbeResultConfig,
                system_probe_name="SystemProbeDumpsysMeminfo_mean",
                is_aggregate=True,
            ),
            name="SystemProbeDumpsysMeminfo",
            data={
                "proc1": {
                    ".apk mmap": DumpsysMeminfoEntry(
                        100, 25, 50, 100, 100, 100, 100, 100),
                    ".art mmap": DumpsysMeminfoEntry(
                        200, 50, 100, 200, 200, 200, 200, 200),
                    "TOTAL": DumpsysMeminfoEntry(
                        300, 50, 100, 300, 300, 300, 300, 300),
                },
                "proc2": {
                    ".apk mmap": DumpsysMeminfoEntry(
                        500, 200, 150, 300, 300, 300, 300, 300),
                    ".art mmap": DumpsysMeminfoEntry(
                        400, 100, 150, 400, 400, 400, 400, 400),
                    "TOTAL": DumpsysMeminfoEntry(
                        700, 300, 100, 700, 700, 700, 700, 700),
                },
            },
        )

        results = [procrank_result, dumpsys_result, meminfo_result]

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
--- Summary for device: test_device ---
MemTotal                                        4,000 KB   (100%)
    MemFree                                         1,000 KB    (25%)
    MemAvailable                                    1,500 KB    (38%)
    MemUsed                                         2,500 KB    (62%)
        Kernel and System                               1,360 KB    (54%)
        Userspace                                       1,140 KB    (46%)
            proc1                                             300 KB    ( 8%)
                shared                                            150 KB    (50%)
                private_clean                                     100 KB    (33%)
                private_dirty                                      50 KB    (17%)
            proc2                                             700 KB    (18%)
                shared                                            300 KB    (43%)
                private_clean                                     100 KB    (14%)
                private_dirty                                     300 KB    (43%)
            proc3                                             100 KB    ( 2%)
            proc_missing_from_dumpsys                          30 KB    ( 1%)
            procs_with_super_long_names_ar...                  10 KB    ( 0%)


"""

            self.assertEqual(summary_content, expected_content)


if __name__ == "__main__":
    unittest.main()
