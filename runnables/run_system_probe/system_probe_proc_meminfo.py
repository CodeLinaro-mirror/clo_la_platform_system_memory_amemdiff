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
class SystemProbeProcMeminfo(SystemProbe):
    """System probe to fetch memory details using /proc/meminfo.

    Command used to fetch memory details:
    `cat /proc/meminfo`

    This system probe is able to read /proc/meminfo data,
    parse its output, and place meminfo data into the
    database.
    """

    def __init__(self) -> None:
        """Initializes the SystemProbeProcMeminfo object."""
        super().__init__(
            "SystemProbeProcMeminfo",
            "Parses /proc/meminfo.",
        )

    def _record_probe_data(
        self,
        android_device: AndroidDevice,
        workload: Workload,
        reboot_count: int,
        probe_sample_count: int,
    ) -> None:
        """Fetches, parses, and stores /proc/meminfo data."""
        parsed_data = self._execute_and_parse_proc_meminfo(android_device)

        # Calculate mem_used.
        parsed_data["mem_used"] = (
            parsed_data.get("mem_total", 0)
            - parsed_data.get("mem_available", 0)
        )

        if not parsed_data:
            print(
                TerminalPrintColors.RED,
                f"Problem with running {self.name}. No output.",
                TerminalPrintColors.RESET,
            )
            return

        self._insert_data_into_db(
            android_device,
            parsed_data,
            workload.name,
            reboot_count,
            probe_sample_count,
        )

    def _parse_proc_meminfo(self, proc_meminfo_output: str) -> Dict[str, int]:
        meminfo_data = {}

        def to_snake_case(s: str) -> str:
            s = s.replace("(", "_").replace(")", "")
            return "".join(
                ["_" + c.lower() if c.isupper() else c for c in s]
            ).lstrip("_")

        for line in proc_meminfo_output.strip().split("\n"):
            parts = line.split(":")
            if len(parts) == 2:
                key = to_snake_case(parts[0].strip())
                value_str = parts[1].strip()
                value_parts = value_str.split()
                if value_parts and value_parts[0].isdigit():
                    meminfo_data[key] = int(value_parts[0])

        return meminfo_data

    def _execute_and_parse_proc_meminfo(
        self,
        device: AndroidDevice,
    ) -> Dict[str, int] | None:
        """Executes 'adb shell cat /proc/meminfo' and parses the output.

        Args:
          device: AndroidDevice object for the device under test.

        Returns:
            A dictionary of the parsed data if successful, otherwise None.
        """
        try:
            result = device.adb_command(["shell", "cat", "/proc/meminfo"])
            return self._parse_proc_meminfo(result.stdout)
        except AdbError as e:
            print(
                f"\n\n========= Issue calling cat /proc/meminfo =========\n\n"
                f"error: {e}\n\n")
            return None

    def _insert_data_into_db(
        self,
        device: AndroidDevice,
        parsed_data: Dict[str, int],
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
                CREATE TABLE IF NOT EXISTS proc_meminfo (
                    id INTEGER PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    reboot_count INTEGER NOT NULL,
                    probe_sample_count INTEGER NOT NULL,
                    device_name TEXT NOT NULL,
                    workload_name TEXT,
                    metric_name TEXT NOT NULL,
                    size INTEGER
                )""")

            for key, value in parsed_data.items():
                row_data = (
                    timestamp,
                    reboot_count,
                    probe_sample_count,
                    device_name,
                    workload_name,
                    key,
                    value,
                )
                insert_into_column_placeholders = ", ".join(["?"] * len(row_data))
                sql = f"""\
                INSERT INTO proc_meminfo (
                  timestamp,
                  reboot_count,
                  probe_sample_count,
                  device_name,
                  workload_name,
                  metric_name,
                  size
                ) VALUES ({insert_into_column_placeholders})
                """
                cursor.execute(sql, row_data)
            device.db_connection.commit()
        # end with device.db_lock
