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
from runnables.run_system_probe.system_probe_proc_meminfo import (
    SystemProbeProcMeminfo)

# pylint: disable=protected-access
class SystemProbeProcMeminfoTest(unittest.TestCase):
    def setUp(self):
        self.probe = SystemProbeProcMeminfo()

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

    @patch('runnables.run_system_probe.system_probe_proc_meminfo.datetime')
    def test_insert_data_into_db(self, mock_datetime):
        # Arrange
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
            "mem_total": 1000,
            "mem_free": 500
        }

        # Act
        self.probe._insert_data_into_db(
            device=mock_device,
            parsed_data=parsed_data,
            workload_name="test_workload",
            reboot_count=1,
            probe_sample_count=2,
        )

        # Assert
        mock_conn.commit.assert_called_once()

        # CREATE TABLE and INSERT INTO
        self.assertGreaterEqual(mock_cursor.execute.call_count, 2)

        # Verify one of the INSERT calls
        insert_call = mock_cursor.execute.call_args_list[-1]
        sql_query = insert_call[0][0]
        row_data = insert_call[0][1]

        self.assertIn("INSERT INTO proc_meminfo", sql_query)
        self.assertIn(expected_timestamp, row_data)
        self.assertIn("test_device", row_data)
        self.assertIn("test_workload", row_data)

    def test_insert_data_into_db_sanitizes_device_name(self):
        # Arrange
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        mock_device = MagicMock(spec=AndroidDevice)
        mock_device.device_name = "test device"
        mock_device.db_connection = mock_conn
        mock_device.db_lock = MagicMock()

        # Act
        self.probe._insert_data_into_db(
            device=mock_device,
            parsed_data={"mem_total": 1000},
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
