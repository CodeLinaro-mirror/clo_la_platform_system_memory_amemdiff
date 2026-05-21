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
from runnables.run_system_probe.system_probe_procrank import SystemProbeProcrank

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
        self.assertEqual(parsed_data['system_server']['rss'], 697936)
        self.assertEqual(parsed_data['system_server']['pss'], 364611)
        self.assertEqual(parsed_data['system_server']['uss'], 264944)

        self.assertEqual(parsed_data['procrank']['pid'], 4321)
        self.assertEqual(parsed_data['procrank']['cmdline'], "procrank")

        self.assertEqual(parsed_data['another_service']['pid'], 111)
        self.assertEqual(parsed_data['another_service']['cmdline'],
                         "another_service")

    @patch('runnables.run_system_probe.system_probe_procrank.datetime')
    def test_insert_data_into_db(self, mock_datetime):
        # Arrange
        probe = SystemProbeProcrank()
        # The code does datetime.now().strftime("%m_%d_%Y_%H%M%S.%f")[:-2]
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

        parsed_data = {
            "system_server": {
                "pid": 1234, "vss": 1000, "rss": 500, "pss": 250, "uss": 200,
                "swap": 10, "pswap": 5, "uswap": 2, "zswap": 1,
                "cmdline": "system_server"
            }
        }

        # Act
        probe._insert_data_into_db(
            parsed_data=parsed_data,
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

        self.assertIn("INSERT INTO procrank", sql_query)
        self.assertEqual(row_data, (
            expected_timestamp,
            1, 2,
            "test_device",
            "test_workload",
            "system_server",
            1234, 1000, 500, 250, 200, 10, 5, 2, 1
        ))

    def test_insert_data_into_db_sanitizes_device_name(self):
        # Arrange
        probe = SystemProbeProcrank()
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        mock_device = MagicMock(spec=AndroidDevice)
        mock_device.device_name = "test device"
        mock_device.db_connection = mock_conn
        mock_device.db_lock = MagicMock()

        # Act
        probe._insert_data_into_db(
            parsed_data={
                "a": {
                    "pid": 0, "vss": 0, "rss": 0, "pss": 0, "uss": 0,
                    "swap": 0, "pswap": 0, "uswap": 0, "zswap": 0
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

if __name__ == '__main__':
    unittest.main()
