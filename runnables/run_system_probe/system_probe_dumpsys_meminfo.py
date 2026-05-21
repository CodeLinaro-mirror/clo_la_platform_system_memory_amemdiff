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

from datetime import datetime
import sqlite3
from typing import Dict
from adb import AdbError
from android_device import AndroidDevice
from runnables.run_system_probe.system_probe_interface import SystemProbe
from runnables.run_workload.workloads.workload_interface import Workload
from utils.utils_terminal import TerminalPrintColors


# pylint: disable=too-few-public-methods
class SystemProbeDumpsysMeminfo(SystemProbe):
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
            "SystemProbeDumpsysMeminfo",
            "Parses `dumpsys meminfo <pid>` for top processes from procrank.",
        )

    # pylint: disable=too-many-locals
    def _record_probe_data(
        self,
        android_device: AndroidDevice,
        workload: Workload,
        reboot_count: int,
        probe_sample_count: int,
    ) -> None:
        """Fetches, parses, and stores dumpsys meminfo data."""
        try:
            # Procrank is used to fetch PIDs which will feed into the dumpsys
            # meminfo command.
            procrank_cmd = (
                "procrank -w | "
                "head -n 20 | "
                "tail -n +2 | "
                "awk '{print $5 \" \" $1}'"
            )
            result = android_device.adb_command(["shell", procrank_cmd])
            lines = [line for line in result.stdout.strip().split("\n") if line]
            if not lines:
                print(
                    TerminalPrintColors.RED,
                    "Problem with running procrank to get PIDs. No output.",
                    TerminalPrintColors.RESET,
                )
                return None
        except AdbError as e:
            print(
                TerminalPrintColors.RED,
                f"Problem with running procrank to get PIDs. error: {e}",
                TerminalPrintColors.RESET,
            )
            return None

        all_processes_meminfo: Dict[str, Dict[str, int]] = {}
        for line in lines:
            parts = line.split()
            if len(parts) != 2:
                continue
            process_name, pid_str = parts
            try:
                pid = int(pid_str)
            except ValueError:
                continue

            parsed_data = self._execute_and_parse_dumpsys_meminfo_for_process(
                android_device, pid, process_name)
            if parsed_data:
                all_processes_meminfo[process_name] = parsed_data

        if not all_processes_meminfo:
            print(
                TerminalPrintColors.RED,
                f"Problem with running {self.name}. No output.",
                TerminalPrintColors.RESET,
            )
            return None

        self._insert_data_into_db(
            all_processes_meminfo,
            android_device,
            workload.name,
            reboot_count,
            probe_sample_count,
        )
        return None

    # pylint: disable=too-many-locals, too-many-branches
    def _parse_dumpsys_meminfo(
        self,
        dumpsys_output: str
    ) -> Dict[str, Dict[str, int]]:
        """Parses the dumpsys meminfo output for a process."""
        entries: Dict[str, Dict[str, int]] = {}
        lines = dumpsys_output.strip().split("\n")
        in_app_mem_usage = False

        for line in lines:
            line = line.strip()
            if not line:
                continue
            if "Applications Memory Usage" in line:
                in_app_mem_usage = True
                continue
            if "App Summary" in line:
                in_app_mem_usage = False
                break
            if not in_app_mem_usage:
                continue

            parts = line.split()
            if len(parts) < 2:
                continue

            # Check for header line.
            if parts[0] == "Pss" and parts[1] == "Total":
                continue
            if parts[0] == "------":
                continue

            category_parts = []
            data_parts_str = []

            is_total_line = parts[0] == "TOTAL"

            start_of_data = -1
            if is_total_line:
                start_of_data = 1
                category_parts = ["TOTAL"]
            else:
                for i, part in enumerate(parts):
                    if part.isdigit():
                        start_of_data = i
                        category_parts = parts[:i]
                        break

            if start_of_data == -1:
                continue

            data_parts_str = parts[start_of_data:]
            category = " ".join(category_parts)

            # Pad data parts with 0 if they are missing.
            while len(data_parts_str) < 8:
                data_parts_str.append("0")

            try:
                entry = {
                    "pss_total": int(data_parts_str[0]),
                    "private_dirty": int(data_parts_str[1]),
                    "private_clean": int(data_parts_str[2]),
                    "swap_dirty": int(data_parts_str[3]),
                    "rss_total": int(data_parts_str[4]),
                    "heap_size": int(data_parts_str[5]),
                    "heap_alloc": int(data_parts_str[6]),
                    "heap_free": int(data_parts_str[7]),
                }
                entries[category] = entry
            except (ValueError, IndexError):
                continue
        return entries

    def _execute_and_parse_dumpsys_meminfo_for_process(
        self, device: AndroidDevice, pid: int, process_name: str
    ) -> Dict[str, Dict[str, int]] | None:
        """Executes 'adb shell dumpsys meminfo <pid>' and parses the output."""
        try:
            result = device.adb_command(["shell", "dumpsys", "meminfo", str(pid)])
            return self._parse_dumpsys_meminfo(result.stdout)
        except AdbError as e:
            print(
                "\n\n========= Issue calling dumpsys meminfo for "
                f"{pid} ({process_name}) =========\n\n"
                f"error: {e}\n\n"
            )
            return None

    def _insert_data_into_db(
        self,
        all_processes_meminfo: Dict[str, Dict[str, int]],
        device: AndroidDevice,
        workload_name: str,
        reboot_count: int,
        probe_sample_count: int,
    ) -> None:
        timestamp = datetime.now().strftime("%m_%d_%Y_%H%M%S.%f")[:-2]
        device_name = device.device_name.replace(" ", "_")

        # Create DB if it doesn't exist
        with device.db_lock:
            cursor = device.db_connection.cursor()
            cursor.execute(
                """\
                CREATE TABLE IF NOT EXISTS dumpsys_meminfo (
                    id INTEGER PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    reboot_count INTEGER NOT NULL,
                    probe_sample_count INTEGER NOT NULL,
                    device_name TEXT NOT NULL,
                    workload_name TEXT,
                    process_name TEXT,
                    memory_type TEXT,
                    pss_total INTEGER,
                    private_dirty INTEGER,
                    private_clean INTEGER,
                    swap_dirty INTEGER,
                    rss_total INTEGER,
                    heap_size INTEGER,
                    heap_alloc INTEGER,
                    heap_free INTEGER
                )""")
            for process_name, memory_data in all_processes_meminfo.items():
                for memory_type, memory_value in memory_data.items():
                    row_data = (
                        timestamp,
                        reboot_count,
                        probe_sample_count,
                        device_name,
                        workload_name,
                        process_name,
                        memory_type,
                        memory_value["pss_total"],
                        memory_value["private_dirty"],
                        memory_value["private_clean"],
                        memory_value["swap_dirty"],
                        memory_value["rss_total"],
                        memory_value["heap_size"],
                        memory_value["heap_alloc"],
                        memory_value["heap_free"],
                    )
                    insert_into_column_placeholders = (
                        ", ".join(["?"] * len(row_data))
                    )
                    sql = f"""\
                    INSERT INTO dumpsys_meminfo (
                      timestamp,
                      reboot_count,
                      probe_sample_count,
                      device_name,
                      workload_name,
                      process_name,
                      memory_type,
                      pss_total,
                      private_dirty,
                      private_clean,
                      swap_dirty,
                      rss_total,
                      heap_size,
                      heap_alloc,
                      heap_free
                    ) VALUES ({insert_into_column_placeholders})
                    """
                    cursor.execute(sql, row_data)
            device.db_connection.commit()
        # end with device.db_lock
