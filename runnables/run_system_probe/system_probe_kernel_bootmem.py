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

from datetime import datetime
import sqlite3
import re
import sys
from typing import Dict, Any
from adb import Adb
from android_device import AndroidDevice
from runnables.run_system_probe.system_probe_interface import SystemProbe
from runnables.run_workload.workloads.workload_interface import Workload


# pylint: disable=too-few-public-methods
class SystemProbeKernelBootmem(SystemProbe):
    """System probe to fetch memory details using dumpsys meminfo.

    Command used to fetch memory details:
    `dumpsys meminfo <PID>`

    This system probe is able to run the dumpsys meminfo command,
    parse its output, and place meminfo data into the
    database.
    """

    def __init__(self) -> None:
        """Initializes the SystemProbeDumpsysMeminfo object."""
        super().__init__(
            "SystemProbeKernelBootmem",
            "Fetches, parses, and calculates various kernel memory usage.",
        )
        self.logcat_log = ""
        self.page_sz_kb = 0
        self.kernel_meminit_stats = {}
        self._adb = None

    def _get_page_sz_kb(self) -> int:
        """Gets the page size in KB."""
        if self.page_sz_kb:
            return self.page_sz_kb

        page_sz_str = self._adb.adb_command(
            ["shell", "getconf", "PAGE_SIZE"],
        ).stdout
        if not page_sz_str or not page_sz_str.isdigit():
            print(
                "adb shell getconf PAGE_SIZE failed; assuming 4k page size",
                file=sys.stderr,
            )
            page_sz = 4096
        else:
            page_sz = int(page_sz_str)

        self.page_sz_kb = page_sz >> 10
        return self.page_sz_kb

    def _get_swiotlb_sz_kb(self) -> int:
        """Gets the SWIOTLB size in KB."""
        match = re.search(
            r"software IO TLB: mapped \[mem (0x[0-9a-f]+)-(0x[0-9a-f]+)\]",
            self.logcat_log,
        )
        if not match:
            return 0

        lower, upper = int(match.group(1), 16), int(match.group(2), 16)
        return (upper - lower) >> 10

    def _get_carveout_total_sz_kb(self) -> int:
        """Gets the total size of carveouts in KB."""
        carveout_lines = re.findall(
            r"OF: reserved mem:.* non-reusable.*\((\d+) KiB\)",
            self.logcat_log,
        )

        if not carveout_lines:
            return 0

        return sum(int(size) for size in carveout_lines)

    def _get_memmap_sz_kb(self) -> int:
        """Gets the memmap size in KB."""
        vmstat = self._adb.adb_command(["shell", "cat", "/proc/vmstat"]).stdout
        if vmstat:
            match = re.search(r"nr_memmap_boot_pages (\d+)", vmstat)
            if match:
                return int(match.group(1)) * self._get_page_sz_kb()

        # Fallback for older kernels
        zoneinfo = self._adb.adb_command(
            ["shell", "cat", "/proc/zoneinfo"],
        ).stdout
        if not zoneinfo:
            return 0

        present_pages = re.findall(r"present\s+(\d+)", zoneinfo)
        total_present_pages = sum(int(pages) for pages in present_pages)
        struct_page_sz_bytes = 64
        return (total_present_pages * struct_page_sz_bytes) >> 10

    def _get_early_large_system_hash_sz_kb(self) -> int:
        """Gets the size of early large system hash tables in KB."""
        hashes = ["Dentry cache", "Inode-cache", "stackdepot", "PV qpspinlock"]
        total_size_kb = 0
        for item in hashes:
            match = re.search(
                rf"{item} hash table entries.*: (\d+) bytes",
                self.logcat_log,
            )
            if not match:
                return 0

            total_size_kb += int(match.group(1)) >> 10

        return total_size_kb

    def _get_nr_cpus(self) -> int:
        """Gets the number of CPUs."""
        nproc = self._adb.adb_command(["shell", "nproc", "--all"]).stdout
        return int(nproc) if nproc and nproc.isdigit() else 0

    def _get_early_pcpu_sz_kb(self) -> int:
        """Gets the early per-cpu allocation size in KB."""
        match = re.search(r"percpu: Embedded (\d+) pages/cpu", self.logcat_log)
        if not match:
            return 0

        pages_per_cpu = int(match.group(1))
        return pages_per_cpu * self._get_page_sz_kb() * self._get_nr_cpus()

    def _get_kfence_pool_sz_kb(self) -> int:
        """Gets the KFENCE pool size in KB."""
        match = re.search(
            r"kfence: initialized - using (\d+) bytes",
            self.logcat_log,
        )
        if not match:
            return 0

        return int(match.group(1)) >> 10

    def _get_log_buf_len_kb(self) -> int:
        """Gets the log buffer length in KB."""
        # New format (6.13+)
        match = re.search(
            r"log buffer data \+ meta data:.* (\d+) bytes",
            self.logcat_log,
        )
        if match:
            return int(match.group(1)) >> 10
        # Older format
        match = re.search(r"log_buf_len: (\d+) bytes", self.logcat_log)
        if not match:
            return 0

        return int(match.group(1)) >> 10

    def _get_ramdisk_sz_kb(self) -> int:
        """Gets the ramdisk size in KB."""
        match = re.search(r"Freeing initrd memory: (\d+)K", self.logcat_log)
        if not match:
            return 0

        return int(match.group(1))

    def _get_crashkernel_sz_kb(self) -> int:
        """Gets the crashkernel size in KB."""
        match = re.search(
            r"crashkernel reserved: (0x[0-9a-f]+) - (0x[0-9a-f]+)",
            self.logcat_log,
        )
        if not match:
            return 0

        lower, upper = int(match.group(1), 16), int(match.group(2), 16)
        return (upper - lower) >> 10

    def _get_kernel_meminit_stat(self, stat_name) -> int:
        """Gets a specific memory init statistic."""
        if not self.kernel_meminit_stats:
            match = re.search(
                r"(\d+)K kernel code, (\d+)K rwdata, (\d+)K rodata, "
                r"(\d+)K init, (\d+)K bss, (\d+)K reserved",
                self.logcat_log,
            )
            if not match:
                return 0

            groups = [int(g) for g in match.groups()]
            self.kernel_meminit_stats = {
                "text": groups[0], "rwdata": groups[1], "rodata": groups[2],
                "init": groups[3], "bss": groups[4], "reserved": groups[5],
            }
        return self.kernel_meminit_stats.get(stat_name, 0)

    # pylint: disable=too-many-locals
    def _record_probe_data(
        self,
        android_device: AndroidDevice,
        workload: Workload,
        reboot_count: int,
        probe_sample_count: int,
    ) -> None:
        """Fetches, parses, and stores kernel memory usage data."""
        self._adb = Adb(android_device.serial)
        self.logcat_log = android_device.post_boot_logcat_log
        if not self.logcat_log:
            print(
                "WARNING: Unable to fetch kernel memory usage. "
                "The logcat log was empty. Refer to the README for next steps."
            )
            return

        kernel_text_sz_kb = self._get_kernel_meminit_stat("text")
        kernel_rwdata_sz_kb = self._get_kernel_meminit_stat("rwdata")
        kernel_rodata_sz_kb = self._get_kernel_meminit_stat("rodata")
        kernel_init_sz_kb = self._get_kernel_meminit_stat("init")
        kernel_bss_sz_kb = self._get_kernel_meminit_stat("bss")
        kernel_reserved_sz_kb = self._get_kernel_meminit_stat("reserved")

        kernel_binary_sz_kb = (
            kernel_text_sz_kb +
            kernel_rwdata_sz_kb +
            kernel_rodata_sz_kb +
            kernel_bss_sz_kb
        )

        ramdisk_sz_kb = self._get_ramdisk_sz_kb()
        carveouts_sz_kb = self._get_carveout_total_sz_kb()
        memmap_sz_kb = self._get_memmap_sz_kb()
        early_large_system_hash_sz_kb = (
            self._get_early_large_system_hash_sz_kb()
        )
        early_pcpu_sz_kb = self._get_early_pcpu_sz_kb()
        kfence_pool_sz_kb = self._get_kfence_pool_sz_kb()
        log_buf_len_kb = self._get_log_buf_len_kb()
        swiotlb_sz_kb = self._get_swiotlb_sz_kb()
        crashkernel_sz_kb = self._get_crashkernel_sz_kb()

        remaining_reserved_mem = (
            kernel_reserved_sz_kb - kernel_binary_sz_kb - kernel_init_sz_kb -
            ramdisk_sz_kb - carveouts_sz_kb - memmap_sz_kb -
            early_large_system_hash_sz_kb - early_pcpu_sz_kb -
            kfence_pool_sz_kb - log_buf_len_kb - swiotlb_sz_kb -
            crashkernel_sz_kb
        )

        total_kernel_memory = (
            kernel_reserved_sz_kb - kernel_init_sz_kb -
            ramdisk_sz_kb - carveouts_sz_kb
        )

        parsed_data = {
            "ramdisk_sz_kb": ramdisk_sz_kb,
            "carveouts_sz_kb": carveouts_sz_kb,
            "memmap_sz_kb": memmap_sz_kb,
            "early_large_system_hash_sz_kb": early_large_system_hash_sz_kb,
            "early_pcpu_sz_kb": early_pcpu_sz_kb,
            "kfence_pool_sz_kb": kfence_pool_sz_kb,
            "log_buf_len_kb": log_buf_len_kb,
            "swiotlb_sz_kb": swiotlb_sz_kb,
            "crashkernel_sz_kb": crashkernel_sz_kb,
            "remaining_reserved_mem": remaining_reserved_mem,
            "total_kernel_memory": total_kernel_memory,
        }
        self._insert_data_into_db(
            parsed_data,
            android_device.device_name,
            workload.name,
            reboot_count,
            probe_sample_count,
            android_device.database_connection,
        )

    # pylint: disable=too-many-positional-arguments
    def _insert_data_into_db(
        self,
        parsed_data: Dict[str, Any],
        device_name: str,
        workload_name: str,
        reboot_count: int,
        probe_sample_count: int,
        database_connection: sqlite3.Connection,
    ) -> None:
        timestamp = datetime.now().strftime("%m_%d_%Y_%H%M%S.%f")[:-2]
        device_name = device_name.replace(' ', '_')

        # Create DB if it doesn't exist
        cursor = database_connection.cursor()
        cursor.execute(
            """\
            CREATE TABLE IF NOT EXISTS kernel_bootmem (
                id INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                reboot_count INTEGER NOT NULL,
                probe_sample_count INTEGER NOT NULL,
                device_name TEXT NOT NULL,
                workload_name TEXT,
                ramdisk_sz_kb INTEGER,
                carveouts_sz_kb INTEGER,
                memmap_sz_kb INTEGER,
                early_large_system_hash_sz_kb INTEGER,
                early_pcpu_sz_kb INTEGER,
                kfence_pool_sz_kb INTEGER,
                log_buf_len_kb INTEGER,
                swiotlb_sz_kb INTEGER,
                crashkernel_sz_kb INTEGER,
                remaining_reserved_mem INTEGER,
                total_kernel_memory INTEGER
            )""")
        row_data = (
            timestamp,
            reboot_count,
            probe_sample_count,
            device_name,
            workload_name,
            parsed_data["ramdisk_sz_kb"],
            parsed_data["carveouts_sz_kb"],
            parsed_data["memmap_sz_kb"],
            parsed_data["early_large_system_hash_sz_kb"],
            parsed_data["early_pcpu_sz_kb"],
            parsed_data["kfence_pool_sz_kb"],
            parsed_data["log_buf_len_kb"],
            parsed_data["swiotlb_sz_kb"],
            parsed_data["crashkernel_sz_kb"],
            parsed_data["remaining_reserved_mem"],
            parsed_data["total_kernel_memory"],
        )
        insert_into_column_placeholders = (
            ", ".join(["?"] * len(row_data))
        )
        sql = f"""\
        INSERT INTO kernel_bootmem (
            timestamp,
            reboot_count,
            probe_sample_count,
            device_name,
            workload_name,
            ramdisk_sz_kb,
            carveouts_sz_kb,
            memmap_sz_kb,
            early_large_system_hash_sz_kb,
            early_pcpu_sz_kb,
            kfence_pool_sz_kb,
            log_buf_len_kb,
            swiotlb_sz_kb,
            crashkernel_sz_kb,
            remaining_reserved_mem,
            total_kernel_memory
        ) VALUES ({insert_into_column_placeholders})
        """
        cursor.execute(sql, row_data)
