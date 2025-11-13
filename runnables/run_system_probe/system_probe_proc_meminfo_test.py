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
from statistics import mean
from subprocess import CompletedProcess

from adb import AdbError
from android_device import AndroidDevice
from runnables.runnable_data import RunnableData
from runnables.run_system_probe.system_probe_interface import ProbeResultConfig
from runnables.run_system_probe.system_probe_proc_meminfo import (
    ProcMeminfoData,
    SystemProbeProcMeminfo,
)


# pylint: disable=protected-access
class SystemProbeProcMeminfoTest(unittest.TestCase):
    def setUp(self):
        self.probe = SystemProbeProcMeminfo()
        self.mock_device = MagicMock(spec=AndroidDevice)
        self.mock_device.serial = "test_serial"
        self.runnable_data = RunnableData()
        self.runnable_data.android_device = self.mock_device

    def test_parse_proc_meminfo_valid_data(self):
        # Test parsing of valid /proc/meminfo output
        proc_meminfo_output = """
MemTotal:        1000 kB
MemFree:          500 kB
Active(anon):     100 kB
SwapTotal:        200 kB
InvalidLine:      abc
AnotherInvalid
"""
        expected_data = {
            'mem_total': 1000,
            'mem_free': 500,
            'active_anon': 100,
            'swap_total': 200,
        }
        parsed_data = self.probe._parse_proc_meminfo(proc_meminfo_output)
        self.assertEqual(parsed_data, expected_data)

    def test_parse_proc_meminfo_empty_data(self):
        # Test parsing of empty string
        proc_meminfo_output = ""
        parsed_data = self.probe._parse_proc_meminfo(proc_meminfo_output)
        self.assertEqual(parsed_data, {})

    def test_get_csv_data(self):
        # Test CSV data generation
        entry = {'mem_total': 1000, 'mem_free': 500, 'buffers': 0}
        data = ProcMeminfoData(
            android_device=self.mock_device,
            probe_result_config=ProbeResultConfig(system_probe_name="test"),
            data=entry,
        )
        csv_data = data.get_csv_data()
        # Check for the lines we expect.
        self.assertIn("name,value", csv_data)
        self.assertIn("mem_total,1000", csv_data)
        self.assertIn("mem_free,500", csv_data)
        # Check a zero value field is also present
        self.assertIn("buffers,0", csv_data)

    def test_aggregate_across_all_results(self):
        # Test aggregation of multiple results
        result1 = ProcMeminfoData(
            android_device=self.mock_device,
            probe_result_config=ProbeResultConfig(system_probe_name="test"),
            data={'mem_total': 1000, 'mem_free': 500},
        )
        result2 = ProcMeminfoData(
            android_device=self.mock_device,
            probe_result_config=ProbeResultConfig(system_probe_name="test"),
            data={'mem_total': 2000, 'mem_free': 1000},
        )

        # Test with mean
        aggregated_result = ProcMeminfoData.aggregate_across_all_results(
            [result1, result2], mean, "mean"
        )
        self.assertEqual(aggregated_result.data['mem_total'], 1500)
        self.assertEqual(aggregated_result.data['mem_free'], 750)
        self.assertEqual(
            aggregated_result.probe_result_config.system_probe_name, "test_mean"
        )

        # Test with sum
        aggregated_result_sum = ProcMeminfoData.aggregate_across_all_results(
            [result1, result2], sum, "sum"
        )
        self.assertEqual(aggregated_result_sum.data['mem_total'], 3000)
        self.assertEqual(aggregated_result_sum.data['mem_free'], 1500)

    @patch("runnables.run_system_probe.system_probe_proc_meminfo.Adb")
    def test_run_analysis_success(self, mock_adb_class):
        # Test successful run of _run_analysis
        mock_adb_instance = mock_adb_class.return_value
        mock_adb_instance.adb_command.return_value = CompletedProcess(
            args=[],
            returncode=0,
            stdout="MemTotal: 1000 kB\nMemFree: 500 kB",
            stderr="",
        )

        result = self.probe._run_analysis(self.runnable_data)

        self.assertIsNotNone(result)
        self.assertIsInstance(result, ProcMeminfoData)
        self.assertEqual(result.data['mem_total'], 1000)
        self.assertEqual(result.data['mem_free'], 500)
        mock_adb_instance.adb_command.assert_called_once_with(
            ["shell", "cat", "/proc/meminfo"]
        )

    @patch("runnables.run_system_probe.system_probe_proc_meminfo.Adb")
    def test_run_analysis_adb_error(self, mock_adb_class):
        # Test _run_analysis with AdbError
        mock_adb_instance = mock_adb_class.return_value
        mock_adb_instance.adb_command.side_effect = AdbError("command", "error")

        result = self.probe._run_analysis(self.runnable_data)

        self.assertIsNone(result)

    @patch("runnables.run_system_probe.system_probe_proc_meminfo.Adb")
    def test_run_analysis_no_output(self, mock_adb_class):
        # Test _run_analysis with no output from adb
        mock_adb_instance = mock_adb_class.return_value
        mock_adb_instance.adb_command.return_value = CompletedProcess(
            args=[],
            returncode=0,
            stdout="",
            stderr="",
        )

        result = self.probe._run_analysis(self.runnable_data)

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
