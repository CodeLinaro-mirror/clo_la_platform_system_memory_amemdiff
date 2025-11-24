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

from runnables.run_system_probe.system_probe_procrank import (
    SystemProbeProcrank, ProcrankData)
from runnables.run_system_probe.system_probe_interface import ProbeResultConfig
from runnables.runnable_data import RunnableData
from android_device import AndroidDevice


# pylint: disable=protected-access
class SystemProbeProcrankTest(unittest.TestCase):
    def test_parse_procrank(self):
        procrank_output = """
  PID       Vss      Rss      Pss      Uss     Swap    PSwap    USwap    ZSwap  cmdline
 1234  23606448K  697936K  364611K  264944K       0K       0K       0K       0K  system_server
 4321  11043776K  243008K  239571K  239536K       0K       0K       0K       0K  procrank
  111  12997904K  263344K  226373K  213808K       0K       0K       0K       0K  another_service
                           ------   ------   ------   ------   ------   ------  ------
                          3613747K  2763360K  1690720K  1681632K  1681632K  446621K  TOTAL
"""
        probe = SystemProbeProcrank()
        parsed_data = probe._parse_procrank(procrank_output)

        self.assertEqual(len(parsed_data), 3)
        self.assertEqual(parsed_data['system_server']['pid'], 1234)
        self.assertEqual(
            parsed_data['system_server']['cmdline'], "system_server")
        self.assertEqual(parsed_data['system_server']['vss'], 23606448)
        self.assertEqual(parsed_data['procrank']['pid'], 4321)
        self.assertEqual(parsed_data['procrank']['cmdline'], "procrank")
        self.assertEqual(parsed_data['another_service']['pid'], 111)
        self.assertEqual(parsed_data['another_service']['cmdline'],
                         "another_service")

    @patch('adb.Adb.adb_command')
    def test_run_analysis(self, mock_adb_command):
        mock_adb_command.return_value = MagicMock(stdout="""
  PID       Vss      Rss      Pss      Uss     Swap    PSwap    USwap    ZSwap  cmdline
 1234  23606448K  697936K  364611K  264944K       0K       0K       0K       0K  system_server
""")
        probe = SystemProbeProcrank()
        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(
            "test_serial", "test_device")
        result = probe._run_analysis(runnable_data)

        self.assertIsInstance(result, ProcrankData)
        self.assertEqual(len(result.data), 1)
        self.assertEqual(result.data['system_server']['pid'], 1234)

    def test_aggregate_across_all_results(self):
        device = AndroidDevice("test_serial", "test_device")
        config = ProbeResultConfig(system_probe_name="SystemProbeProcrank",
                                   workload_used="test_workload")

        data1 = ProcrankData(device, config, data={
            'system_server': {
                'pid': 1, 'vss': 100, 'rss': 10, 'pss': 1, 'uss': 1,
                'swap': 0, 'pswap': 0, 'uswap': 0, 'zswap': 0,
                'cmdline': 'system_server',
            },
            'procrank': {
                'pid': 2, 'vss': 200, 'rss': 20, 'pss': 2, 'uss': 2,
                'swap': 0, 'pswap': 0, 'uswap': 0, 'zswap': 0,
                'cmdline': 'procrank',
            },
        })
        data2 = ProcrankData(device, config, data={
            'system_server': {
                'pid': 3, 'vss': 150, 'rss': 15, 'pss': 5, 'uss': 5,
                'swap': 0, 'pswap': 0, 'uswap': 0, 'zswap': 0,
                'cmdline': 'system_server',
            },
            'another_service': {
                'pid': 4, 'vss': 300, 'rss': 30, 'pss': 3, 'uss': 3,
                'swap': 0, 'pswap': 0, 'uswap': 0, 'zswap': 0,
                'cmdline': 'another_service',
            },
        })

        aggregated_result = ProcrankData.aggregate_across_all_results(
            [data1, data2], mean, 'mean')
        aggregated_data = aggregated_result.data

        self.assertEqual(len(aggregated_data), 3)
        self.assertEqual(aggregated_data['another_service']['cmdline'],
                         'another_service')
        self.assertEqual(aggregated_data['another_service']['vss'], 300)
        self.assertEqual(aggregated_data['procrank']['cmdline'], 'procrank')
        self.assertEqual(aggregated_data['procrank']['vss'], 200)
        self.assertEqual(aggregated_data['system_server']['cmdline'],
                         'system_server')
        self.assertEqual(aggregated_data['system_server']['vss'], 125)
        self.assertEqual(aggregated_data['system_server']['rss'], 12)


if __name__ == '__main__':
    unittest.main()
