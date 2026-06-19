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
from adb import AdbError
from android_device import AndroidDevice
from runnables.run_system_probe.system_probe_showmap import SystemProbeShowmap

# pylint: disable=protected-access
class SystemProbeShowmapTest(unittest.TestCase):
    def test_parse_showmap_output(self):
        probe = SystemProbeShowmap()
        mock_output = """
 virtual                     shared   shared  private  private                   Anon      Shmem     File      Shared   Private
    size      RSS      PSS    clean    dirty    clean    dirty     swap  swapPSS HugePages PmdMapped PmdMapped Hugetlb  Hugetlb    Locked    # object
-------- -------- -------- -------- -------- -------- -------- -------- -------- --------- --------- --------- -------- -------- -------- ---- ------------------------------
     260        0        0        0        0        0        0       16       16         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libadb_pairing_auth.so
     568        4        4        0        0        4        0       24       24         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libadb_pairing_connection.so
     288       52       52        0        0       48        4       12       12         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libadb_pairing_server.so
     464       16        0        0       16        0        0        0        0         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libadbconnection_client.so
     208       64       18       56        8        0        0        0        0         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libbase.so
    1152      208       63      192       16        0        0       20        0         0         0         0        0        0        0    6 /apex/com.android.adbd/lib64/libc++.so
    1680      932      468      928        0        4        0       64       64         0         0         0        0        0        0    7 /apex/com.android.adbd/lib64/libcrypto.so
      12        0        0        0        0        0        0        4        4         0         0         0        0        0        0    3 /apex/com.android.adbd/lib64/libcrypto_utils.so
     100        4        4        0        0        4        0       12       12         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libcutils.so
     356        8        0        0        8        0        0        0        0         0         0         0        0        0        0    4 /apex/com.android.adbd/lib64/libprocessgroup.so
     564      412       33      412        0        0        0        0        0         0         0         0        0        0        0    2 /apex/com.android.adservices/javalib/framework-adservices.jar
    1008      116      116        0        0        0      116        0        0         0         0         0        0        0        0    1 [anon:stack_and_tls:9185]
    1008       12       12        0        0        0       12        0        0         0         0         0        0        0        0    1 [anon:stack_and_tls:9186]
      16        8        8        0        0        0        8        0        0         0         0         0        0        0        0    1 [anon:stack_and_tls:main]
    8128     1852     1852        0        0     1596      256        0        0         0         0         0        0        0        0  254 [anon:thread signal stack]
 6074260       44       44        0        0        0       44       12       12         0         0         0        0        0        0 1627 [anon]
    5984        0        0        0        0        0        0        0        0         0         0         0        0        0        0  685 [page size compat]
    8188      136      128        0        8        0      128       16       16         0         0         0        0        0        0    1 [stack]
       4        4        0        4        0        0        0        0        0         0         0         0        0        0        0    1 [vdso]
       8        0        0        0        0        0        0        0        0         0         0         0        0        0        0    1 [vvar]
      16       16       12        8        0        8        0        0        0         0         0         0        0        0        0    2 anon_inode:bpf-map
-------- -------- -------- -------- -------- -------- -------- -------- -------- --------- --------- --------- -------- -------- -------- ---- ------------------------------
 virtual                     shared   shared  private  private                   Anon      Shmem     File      Shared   Private
    size      RSS      PSS    clean    dirty    clean    dirty     swap  swapPSS HugePages PmdMapped PmdMapped Hugetlb  Hugetlb    Locked    # object
-------- -------- -------- -------- -------- -------- -------- -------- -------- --------- --------- --------- -------- -------- -------- ---- ------------------------------
24030108   745412   389222   400752    55280   136680   152700    12392    10853         0         0         0        0        0   172085 6638 TOTAL
"""
        mock_device = MagicMock()
        parsed_data = probe._parse_showmap_output(mock_output, mock_device)

        self.assertIn('TOTAL', parsed_data)
        self.assertEqual(parsed_data['TOTAL']['virtual_size'], 24030108)
        self.assertEqual(parsed_data['TOTAL']['RSS'], 745412)
        self.assertEqual(parsed_data['TOTAL']['PSS'], 389222)
        self.assertEqual(parsed_data['TOTAL']['object_name'], 'TOTAL')
        self.assertEqual(parsed_data['TOTAL']['object_count'], 6638)

        self.assertIn(
            '/apex/com.android.adbd/lib64/libadb_pairing_auth.so', parsed_data)
        lib_data = parsed_data[
            '/apex/com.android.adbd/lib64/libadb_pairing_auth.so']
        self.assertEqual(lib_data['virtual_size'], 260)
        self.assertEqual(lib_data['RSS'], 0)
        self.assertEqual(lib_data['PSS'], 0)
        self.assertEqual(lib_data['shared_clean'], 0)
        self.assertEqual(lib_data['shared_dirty'], 0)
        self.assertEqual(lib_data['private_clean'], 0)
        self.assertEqual(lib_data['private_dirty'], 0)
        self.assertEqual(lib_data['swap'], 16)
        self.assertEqual(lib_data['swapPSS'], 16)
        self.assertEqual(lib_data['object_count'], 5)
        self.assertEqual(
            lib_data['object_name'],
            '/apex/com.android.adbd/lib64/libadb_pairing_auth.so',
        )

    def test_get_process_name_for_showmap_custom_process_exists(self):
        probe = SystemProbeShowmap()
        mock_adb = MagicMock()
        probe.custom_settings = {"showmap_process_name": "my_process"}
        mock_adb.adb_command.return_value.stdout = "1234"

        process_name = probe._get_process_name_for_showmap(mock_adb)
        self.assertEqual(process_name, "my_process")
        mock_adb.adb_command.assert_called_with(
            ["shell", "pidof", "my_process"]
        )

    def test_get_process_name_for_showmap_custom_process_does_not_exist(self):
        probe = SystemProbeShowmap()
        mock_adb = MagicMock()
        probe.custom_settings = {"showmap_process_name": "non_existent"}
        mock_adb.adb_command.return_value.stdout = ""

        process_name = probe._get_process_name_for_showmap(mock_adb)

        self.assertEqual(process_name, "system_server")
        mock_adb.adb_command.assert_called_with(
            ["shell", "pidof", "non_existent"])

    def test_get_process_name_for_showmap_pidof_fails(self):
        probe = SystemProbeShowmap()
        mock_adb = MagicMock()
        probe.custom_settings = {"showmap_process_name": "error_process"}
        mock_adb.adb_command.side_effect = AdbError("command failed")

        process_name = probe._get_process_name_for_showmap(mock_adb)

        self.assertEqual(process_name, "system_server")
        mock_adb.adb_command.assert_called_with(
            ["shell", "pidof", "error_process"])

    def test_get_process_name_for_showmap_no_custom_process(self):
        probe = SystemProbeShowmap()
        mock_adb = MagicMock()
        probe.custom_settings = {}

        process_name = probe._get_process_name_for_showmap(mock_adb)

        self.assertEqual(process_name, "system_server")
        mock_adb.adb_command.assert_not_called()

    @patch('runnables.run_system_probe.system_probe_showmap.datetime')
    def test_insert_data_into_db(self, mock_datetime):
        probe = SystemProbeShowmap()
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
            "TOTAL": {
                "virtual_size": 100, "RSS": 50, "PSS": 25, "shared_clean": 1,
                "shared_dirty": 2, "private_clean": 3, "private_dirty": 4,
                "swap": 5, "swapPSS": 6, "Anon_HugePages": 7,
                "Shmem_PmdMapped": 8, "File_PmdMapped": 9, "Shared_Hugetlb": 10,
                "Private_Hugetlb": 11, "Locked": 12, "object_count": 13,
                "object_name": "TOTAL",
            }
        }

        probe._insert_data_into_db(
            device=mock_device,
            parsed_data=parsed_data,
            workload_name="test_workload",
            reboot_count=1,
            probe_sample_count=2,
        )

        mock_conn.commit.assert_called_once()

        # Check that cursor.execute was called.
        # It's called twice: once for CREATE TABLE and once for INSERT INTO.
        self.assertGreaterEqual(mock_cursor.execute.call_count, 2)

        # Verify the last INSERT call specifically.
        insert_call = mock_cursor.execute.call_args_list[-1]
        sql_query = insert_call[0][0]
        actual_row_data = insert_call[0][1]

        self.assertIn("INSERT INTO showmap", sql_query)
        expected_row_data = (
            expected_timestamp, 1, 2, "test_device", "test_workload", "TOTAL",
            "TOTAL", "TOTAL", 100, 50, 25, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11,
            12, 13,
        )
        self.assertEqual(actual_row_data, expected_row_data)

    @patch('runnables.run_system_probe.system_probe_showmap.datetime')
    def test_extracts_process_and_library_name_from_object_name(
        self,
        mock_datetime,
    ):
        probe = SystemProbeShowmap()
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

        object_name = (
            "/data/app/~~abcdefghijklmnop==/com.proximabeta.mf.uamo-"
            "abcdefghijklmnopqrstuvwxyz==/lib/arm64/libGPM.so"
        )

        parsed_data = {
            object_name: {
                "virtual_size": 100, "RSS": 50, "PSS": 25, "shared_clean": 1,
                "shared_dirty": 2, "private_clean": 3, "private_dirty": 4,
                "swap": 5, "swapPSS": 6, "Anon_HugePages": 7,
                "Shmem_PmdMapped": 8, "File_PmdMapped": 9, "Shared_Hugetlb": 10,
                "Private_Hugetlb": 11, "Locked": 12, "object_count": 13,
                "object_name": object_name,
            }
        }

        probe._insert_data_into_db(
            device=mock_device,
            parsed_data=parsed_data,
            workload_name="test_workload",
            reboot_count=1,
            probe_sample_count=2,
        )

        mock_conn.commit.assert_called_once()

        # Check that cursor.execute was called.
        # It's called twice: once for CREATE TABLE and once for INSERT INTO.
        self.assertGreaterEqual(mock_cursor.execute.call_count, 2)

        # Verify the last INSERT call specifically.
        insert_call = mock_cursor.execute.call_args_list[-1]
        sql_query = insert_call[0][0]
        actual_row_data = insert_call[0][1]

        self.assertIn("INSERT INTO showmap", sql_query)
        expected_row_data = (
            expected_timestamp, 1, 2, "test_device", "test_workload",
            object_name, "/com.proximabeta.mf.uamo", "/lib/arm64/libGPM.so",
            100, 50, 25, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13,
        )
        self.assertEqual(actual_row_data, expected_row_data)

    def test_insert_data_into_db_sanitizes_device_name(self):
        # Arrange
        probe = SystemProbeShowmap()
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        mock_device = MagicMock(spec=AndroidDevice)
        mock_device.device_name = "test device"
        mock_device.db_connection = mock_conn
        mock_device.db_lock = MagicMock()

        # Act
        probe._insert_data_into_db(
            device=mock_device,
            parsed_data={
                "a": {
                    "virtual_size": 0, "RSS": 0, "PSS": 0,
                    "shared_clean": 0, "shared_dirty": 0,
                    "private_clean": 0, "private_dirty": 0, "swap": 0,
                    "swapPSS": 0, "Anon_HugePages": 0,
                    "Shmem_PmdMapped": 0, "File_PmdMapped": 0,
                    "Shared_Hugetlb": 0, "Private_Hugetlb": 0,
                    "Locked": 0, "object_count": 0
                }
            },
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
