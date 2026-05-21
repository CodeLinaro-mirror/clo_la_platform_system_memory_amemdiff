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
from android_device import AndroidDevice
from runnables.run_system_probe.system_probe_kernel_bootmem import (
    SystemProbeKernelBootmem)


TEST_LOG = """\
[    0.000000] Memory: 6892832K/8388560K available (16576K kernel code, 2082K rwdata, 12240K rodata, 4480K init, 730K bss, 823984K reserved, 671744K cma-reserved)
software IO TLB: mapped [mem 0x10000000-0x11000000]
[    0.000000] OF: reserved mem: 0x00000009fd000000..0x00000009fdffffff (16384 KiB) map non-reusable faceauth_tpu
[    0.000000] OF: reserved mem: 0x00000000ffdf0000..0x00000000ffffffff (2112 KiB) map non-reusable mfc_fw
[    0.000000] OF: reserved mem: 0x00000000fe5f0000..0x00000000ffdeffff (24576 KiB) map non-reusable tui
[    0.000000] OF: reserved mem: 0x00000009d6500000..0x00000009daffffff (76800 KiB) map non-reusable famodel
[    0.000000] OF: reserved mem: initialized node vframe, compatible id shared-dma-pool
[    0.000000] OF: reserved mem: 0x00000009db000000..0x00000009faffffff (524288 KiB) map reusable vframe
[    0.000000] Dentry cache hash table entries: 1048576 (order: 9, 8388608 bytes, linear)
[    0.000000] Inode-cache hash table entries: 524288 (order: 8, 4194304 bytes, linear)
[    0.000000] percpu: Embedded 14 pages/cpu s183592 r8192 d37592 u229376
[    0.000651] kfence: initialized - using 2097152 bytes for 63 objects at 0x(____ptrval____)-0x(____ptrval____)
[    0.000000] printk: log_buf_len: 1048576 bytes
[    0.167010] Freeing initrd memory: 32688K
crashkernel reserved: 0x10000000 - 0x20000000
"""


class SystemProbeKernelBootmemTest(unittest.TestCase):
    def setUp(self):
        self.probe = SystemProbeKernelBootmem()
        self.mock_device = MagicMock()
        self.mock_device.serial = "test_serial"
        self.mock_device.page_size = 4096
        self.mock_device.post_boot_logcat_log = TEST_LOG
        self.mock_workload = MagicMock()
        self.mock_workload.name = "test_workload"

    def _run_fetches_kernel_bootmem_data_test(
        self,
        page_size,
        expected_memmap_sz_kb,
        expected_early_pcpu_sz_kb,
        mock_insert_db,
    ):
        self.mock_device.page_size = page_size
        # Mock ADB responses
        def adb_command_side_effect(cmd):
            if "getconf" in cmd and "PAGE_SIZE" in cmd:
                return MagicMock(stdout=str(page_size))
            if "nproc" in cmd and "--all" in cmd:
                return MagicMock(stdout="8")
            if "cat" in cmd and "/proc/vmstat" in cmd:
                return MagicMock(stdout="nr_memmap_boot_pages 8192")
            return MagicMock(stdout="")
        self.mock_device.adb_command.side_effect = adb_command_side_effect

        # Call the method under test
        # pylint: disable=protected-access
        self.probe._record_probe_data(
            self.mock_device, self.mock_workload, 1, 1)

        # Assert that data is inserted into the DB
        mock_insert_db.assert_called_once()
        call_args = mock_insert_db.call_args[0]
        parsed_data = call_args[0]

        # Check some of the parsed values
        self.assertEqual(parsed_data["memmap_sz_kb"], expected_memmap_sz_kb)
        self.assertEqual(parsed_data["early_pcpu_sz_kb"], expected_early_pcpu_sz_kb)
        self.assertEqual(parsed_data["kfence_pool_sz_kb"], 2048)
        self.assertEqual(parsed_data["log_buf_len_kb"], 1024)
        self.assertEqual(parsed_data["crashkernel_sz_kb"], 262144)

    @patch(
        "runnables.run_system_probe.system_probe_kernel_bootmem."
        "SystemProbeKernelBootmem._insert_data_into_db"
    )
    def test_fetches_kernel_bootmem_data_4kb(self, mock_insert_db):
        self._run_fetches_kernel_bootmem_data_test(
            page_size=4096,
            expected_memmap_sz_kb=8192 * 4,
            expected_early_pcpu_sz_kb=448,
            mock_insert_db=mock_insert_db,
        )

    @patch(
        "runnables.run_system_probe.system_probe_kernel_bootmem."
        "SystemProbeKernelBootmem._insert_data_into_db"
    )
    def test_fetches_kernel_bootmem_data_16kb(self, mock_insert_db):
        self._run_fetches_kernel_bootmem_data_test(
            page_size=16384,
            expected_memmap_sz_kb=8192 * 16,
            expected_early_pcpu_sz_kb=1792,
            mock_insert_db=mock_insert_db,
        )

    @patch(
        "runnables.run_system_probe.system_probe_kernel_bootmem."
        "SystemProbeKernelBootmem._insert_data_into_db"
    )
    def test_handles_missing_kernel_stats(
        self,
        mock_insert_db,
    ):
        # Set a logcat log that is not empty but is missing stats.
        self.mock_device.post_boot_logcat_log = "logcat is not empty"

        # Mock ADB responses.
        def adb_command_side_effect(cmd):
            if "getconf" in cmd and "PAGE_SIZE" in cmd:
                return MagicMock(stdout="4096")
            if "nproc" in cmd and "--all" in cmd:
                return MagicMock(stdout="8")
            return MagicMock(stdout="")
        self.mock_device.adb_command.side_effect = adb_command_side_effect

        # Call the method under test.
        # pylint: disable=protected-access
        self.probe._record_probe_data(
            self.mock_device, self.mock_workload, 1, 1)

        # Assert that data is inserted into the DB.
        mock_insert_db.assert_called_once()
        call_args = mock_insert_db.call_args[0]
        parsed_data = call_args[0]

        # Check that the parsed values are 0 for missing stats.
        self.assertEqual(parsed_data["swiotlb_sz_kb"], 0)
        self.assertEqual(parsed_data["early_pcpu_sz_kb"], 0)
        self.assertEqual(parsed_data["log_buf_len_kb"], 0)
        self.assertEqual(parsed_data["crashkernel_sz_kb"], 0)
        self.assertEqual(parsed_data["ramdisk_sz_kb"], 0)

    @patch(
        "runnables.run_system_probe.system_probe_kernel_bootmem."
        "SystemProbeKernelBootmem._insert_data_into_db"
    )
    def test_handles_empty_logcat_log(
        self,
        mock_insert_db,
    ):
        # Set an empty logcat log.
        self.mock_device.post_boot_logcat_log = ""

        # Mock ADB responses.
        def adb_command_side_effect(cmd):
            if "getconf" in cmd and "PAGE_SIZE" in cmd:
                return MagicMock(stdout="4096")
            if "nproc" in cmd and "--all" in cmd:
                return MagicMock(stdout="8")
            return MagicMock(stdout="")
        self.mock_device.adb_command.side_effect = adb_command_side_effect

        # Call the method under test.
        # pylint: disable=protected-access
        self.probe._record_probe_data(
            self.mock_device, self.mock_workload, 1, 1)

        # Assert that data is NOT inserted into the DB.
        mock_insert_db.assert_not_called()

    def test_insert_data_into_db_sanitizes_device_name(self):
        # Arrange
        probe = SystemProbeKernelBootmem()
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        mock_device = MagicMock(spec=AndroidDevice)
        mock_device.device_name = "test device"
        mock_device.db_connection = mock_conn
        mock_device.db_lock = MagicMock()

        # Act
        # pylint: disable=protected-access
        probe._insert_data_into_db(
            parsed_data={
                "ramdisk_sz_kb": 0, "carveouts_sz_kb": 0, "memmap_sz_kb": 0,
                "early_large_system_hash_sz_kb": 0, "early_pcpu_sz_kb": 0,
                "kfence_pool_sz_kb": 0, "log_buf_len_kb": 0,
                "swiotlb_sz_kb": 0, "crashkernel_sz_kb": 0,
                "remaining_reserved_mem": 0, "total_kernel_memory": 0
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
