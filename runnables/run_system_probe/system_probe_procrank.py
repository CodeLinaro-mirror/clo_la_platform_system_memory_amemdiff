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
class SystemProbeProcrank(SystemProbe):
    """System probe to fetch memory details using procrank.

    Command used to fetch memory details:
    `procrank`

    This system probe is able to run the procrank command,
    parse its output, and place procrank data into the database.
    """

    def __init__(self) -> None:
        """Initializes the SystemProbeProcrank object."""
        super().__init__(
            "SystemProbeProcrank",
            "Parses procrank.",
        )

    def _record_probe_data(
        self,
        android_device: AndroidDevice,
        workload: Workload,
        reboot_count: int,
        probe_sample_count: int,
    ) -> None:
        """Fetches, parses, and stores procrank data."""
        parsed_data = self._execute_and_parse_procrank(android_device)
        if not parsed_data:
            print(
                TerminalPrintColors.RED,
                f"Problem with running {self.name}. No output.",
                TerminalPrintColors.RESET,
            )
            return

        self._insert_data_into_db(
            parsed_data,
            android_device,
            workload.name,
            reboot_count,
            probe_sample_count,
        )

    def _parse_procrank(
        self,
        procrank_output: str,
    ) -> Dict[str, Dict[str, str | int | float]]:
        lines = procrank_output.strip().split("\n")
        entries = {}
        header_found = False
        for line in lines:
            if not header_found:
                if "PID" in line and "cmdline" in line:
                    header_found = True
                continue

            if "------" in line:
                continue
            if "TOTAL" in line:
                break

            parts = line.split()
            if len(parts) < 10:
                continue

            try:
                # Helper to parse values like "1234K" into 1234
                def parse_mem_value(s: str) -> int:
                    s_upper = s.upper()
                    if s_upper.endswith("K"):
                        return int(s_upper[:-1])
                    if s_upper.endswith("M"):
                        return int(s_upper[:-1]) * 1024
                    if s_upper.endswith("G"):
                        return int(s_upper[:-1]) * 1024 * 1024
                    return int(s)

                entry = {
                    "pid": int(parts[0]),
                    "vss": parse_mem_value(parts[1]),
                    "rss": parse_mem_value(parts[2]),
                    "pss": parse_mem_value(parts[3]),
                    "uss": parse_mem_value(parts[4]),
                    "swap": parse_mem_value(parts[5]),
                    "pswap": parse_mem_value(parts[6]),
                    "uswap": parse_mem_value(parts[7]),
                    "zswap": parse_mem_value(parts[8]),
                    "cmdline": " ".join(parts[9:])
                }
                entries[entry["cmdline"]] = entry
            except (ValueError, IndexError):
                # Ignore lines that can't be parsed
                continue
        return entries

    def _execute_and_parse_procrank(
        self, device: AndroidDevice) -> Dict[str, Dict[str, str | int | float]] | None:
        """Executes 'adb shell procrank' and parses the output."""
        try:
            result = device.adb_command(["shell", "procrank"])
            return self._parse_procrank(result.stdout)
        except AdbError as e:
            print(f"\n\n========= Issue calling procrank =========\n\n"
                  f"error: {e}\n\n"
                  "Procrank might not be available on this device or build. "
                  "Try `adb shell procrank` to check.")
            return None

    def _insert_data_into_db(
        self,
        parsed_data: Dict[str, Dict[str, str | int | float]],
        device: AndroidDevice,
        workload_name: str,
        reboot_count: int,
        probe_sample_count: int,
    ):
        timestamp = datetime.now().strftime("%m_%d_%Y_%H%M%S.%f")[:-2]
        device_name = device.device_name.replace(" ", "_")

        # Create DB if it doesn't exist
        with device.db_lock:
            cursor = device.db_connection.cursor()
            cursor.execute("""\
            CREATE TABLE IF NOT EXISTS procrank (
                id INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                reboot_count INTEGER NOT NULL,
                probe_sample_count INTEGER NOT NULL,
                device_name TEXT NOT NULL,
                workload_name TEXT,
                cmdline TEXT NOT NULL,
                pid INTEGER,
                vss INTEGER,
                rss INTEGER,
                pss INTEGER,
                uss INTEGER,
                swap INTEGER,
                pswap INTEGER,
                uswap INTEGER,
                zswap INTEGER
            )""")

            for key, value in parsed_data.items():
                cursor.execute(
                    """\
                    INSERT INTO procrank (
                        timestamp,
                        reboot_count,
                        probe_sample_count,
                        device_name,
                        workload_name,
                        cmdline,
                        pid,
                        vss,
                        rss,
                        pss,
                        uss,
                        swap,
                        pswap,
                        uswap,
                        zswap
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        timestamp,
                        reboot_count,
                        probe_sample_count,
                        device_name,
                        workload_name,
                        key,
                        value["pid"],
                        value["vss"],
                        value["rss"],
                        value["pss"],
                        value["uss"],
                        value["swap"],
                        value["pswap"],
                        value["uswap"],
                        value["zswap"]
                    ),
                )
            device.db_connection.commit()
        # end with device.db_lock
