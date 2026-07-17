#!/usr/bin/env python3
#
# Copyright (C) 2026 The Android Open Source Project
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
from adb import AdbError
from android_device import AndroidDevice
from runnables.run_system_probe.system_probe_slab import SystemProbeSlab


# pylint: disable=protected-access
class SystemProbeSlabTest(unittest.TestCase):

    def setUp(self):
        self.probe = SystemProbeSlab()

    def test_parse_proc_slabinfo_valid_data(self):
        slabinfo_output = """
slabinfo - version: 2.1
# name            <active_objs> <num_objs> <objsize> <objperslab> <pagesperslab> : tunables <limit> <batchcount> <sharedfactor> : slabdata <active_slabs> <num_slabs> <sharedavail>
kmalloc-8k           120        140       8192          4            8 : tunables    0    0    0 : slabdata     35     35      0
task_struct          400        500       3072          5            4 : tunables    0    0    0 : slabdata    100    100      0
invalid_line_without_colons
# comment line
"""
        expected_data = {
            "kmalloc-8k": {
                "active_objs": 120,
                "num_objs": 140,
                "objsize": 8192,
                "objperslab": 4,
                "pagesperslab": 8,
                "active_slabs": 35,
                "num_slabs": 35,
                "active_size": 120 * 8192,
                "total_size": 140 * 8192,
            },
            "task_struct": {
                "active_objs": 400,
                "num_objs": 500,
                "objsize": 3072,
                "objperslab": 5,
                "pagesperslab": 4,
                "active_slabs": 100,
                "num_slabs": 100,
                "active_size": 400 * 3072,
                "total_size": 500 * 3072,
            },
        }
        parsed_data = self.probe._parse_proc_slabinfo(slabinfo_output)
        self.assertEqual(parsed_data, expected_data)

    def test_parse_proc_slabinfo_empty_data(self):
        slabinfo_output = ""
        parsed_data = self.probe._parse_proc_slabinfo(slabinfo_output)
        self.assertEqual(parsed_data, {})

    @patch("runnables.run_system_probe.system_probe_slab.datetime")
    def test_insert_data_into_db(self, mock_datetime):
        mock_datetime.now.return_value.strftime.return_value = (
            "07_14_2026_120000.123456"
        )
        expected_timestamp = "07_14_2026_120000.1234"

        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        mock_device = MagicMock(spec=AndroidDevice)
        mock_device.device_name = "test_device"
        mock_device.db_connection = mock_conn
        mock_device.db_lock = MagicMock()

        parsed_data = {
            "kmalloc-8k": {
                "active_objs": 120,
                "num_objs": 140,
                "objsize": 8192,
                "objperslab": 4,
                "pagesperslab": 8,
                "active_slabs": 35,
                "num_slabs": 35,
                "active_size": 983040,
                "total_size": 1146880,
            }
        }

        self.probe._insert_data_into_db(
            device=mock_device,
            parsed_data=parsed_data,
            workload_name="test_workload",
            reboot_count=1,
            probe_sample_count=2,
        )

        mock_conn.commit.assert_called_once()
        self.assertGreaterEqual(mock_cursor.execute.call_count, 2)

        insert_call = mock_cursor.execute.call_args_list[-1]
        sql_query = insert_call[0][0]
        row_data = insert_call[0][1]

        self.assertIn("INSERT INTO proc_slabinfo", sql_query)
        self.assertIn(expected_timestamp, row_data)
        self.assertIn("test_device", row_data)
        self.assertIn("test_workload", row_data)
        self.assertIn("kmalloc-8k", row_data)

    def test_insert_data_into_db_sanitizes_device_name(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        mock_device = MagicMock(spec=AndroidDevice)
        mock_device.device_name = "test device name"
        mock_device.db_connection = mock_conn
        mock_device.db_lock = MagicMock()

        self.probe._insert_data_into_db(
            device=mock_device,
            parsed_data={"kmalloc-512": {"active_objs": 10}},
            workload_name="test_workload",
            reboot_count=1,
            probe_sample_count=1,
        )

        insert_call = mock_cursor.execute.call_args_list[-1]
        row_data = insert_call[0][1]
        self.assertIn("test_device_name", row_data)

    def test_execute_and_parse_proc_slabinfo_adb_error(self):
        mock_device = MagicMock(spec=AndroidDevice)
        mock_device.logger = MagicMock()
        mock_device.adb_command.side_effect = AdbError("Command failed")

        res = self.probe._execute_and_parse_proc_slabinfo(mock_device)
        self.assertIsNone(res)
        mock_device.logger.error.assert_called_once()



if __name__ == "__main__":
    unittest.main()
