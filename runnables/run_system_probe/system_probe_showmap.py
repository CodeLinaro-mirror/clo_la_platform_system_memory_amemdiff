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
import re
from typing import Any, Dict

from adb import AdbError
from android_device import AndroidDevice
from runnables.run_system_probe.system_probe_interface import SystemProbe
from runnables.run_workload.workloads.workload_interface import Workload


# Define headers based on the showmap output format.
# These are made unique for clarity by combining the two header lines from the
# output.
HEADERS = [
    "virtual_size",
    "RSS",
    "PSS",
    "shared_clean",
    "shared_dirty",
    "private_clean",
    "private_dirty",
    "swap",
    "swapPSS",
    "Anon_HugePages",
    "Shmem_PmdMapped",
    "File_PmdMapped",
    "Shared_Hugetlb",
    "Private_Hugetlb",
    "Locked",
    "object_count",
    "object_name",
]

# Define the end position for each column for fixed-width parsing.
# This is derived from the '--------' separator line in the command's output.
COLUMN_END_POS = [
    8, 17, 26, 35, 44, 53, 62, 71, 80, 90, 100, 110, 119, 128, 137, 142
]


# pylint: disable=too-few-public-methods
class SystemProbeShowmap(SystemProbe):
    """System probe to fetch memory details using showmap.

    Command used to fetch memory details:
    `showmap <PID>`

    This system probe is able to run the showmap command,
    parse its output, and place showmap data into the
    database.
    """

    def __init__(self) -> None:
        """Initializes the SystemProbeShowmap object."""
        super().__init__(
            "SystemProbeShowmap",
            "Showmap for pid(s).",
        )

    def _get_process_name_for_showmap(self, device: AndroidDevice) -> str:
        if (
            self.custom_settings
            and "showmap_process_name" in self.custom_settings
        ):
            user_specified_process_name = self.custom_settings[
                "showmap_process_name"
            ]
            try:
                pid = device.adb_command(
                    ["shell", "pidof", user_specified_process_name]
                ).stdout
                if pid.strip():
                    return user_specified_process_name
            except AdbError:
                # If pidof fails, use system_server.
                pass
        return "system_server"

    def _record_probe_data(
        self,
        device: AndroidDevice,
        workload: Workload,
        reboot_count: int,
        probe_sample_count: int,
    ) -> None:
        """Fetches, parses, and stores showmap data.

        Defaults to fetch showmap data from system_server.

        Args:
          device: device under test.
          workload: relevant device workload for which this probe will
            then extract memory results from.
          reboot_count: number of reboots that have occurred thus far.
          probe_sample_count: number of system probe samples that have
            been taken thus far.
        """
        # Showmap requires adb to be running as root.
        while True:
            try:
                device.root()
                break
            except AdbError as e:
                device.update_progress(
                    "Waiting for user intervention (root failed)...")
                device.logger.error("Error setting root: %s", e)
                # TODO(b/512927194): This is a problem now that amemdiff
                # is multithreaded. Specifically, the user may be prompted
                # briefly on one thread for a given device while the other
                # device+thread continue working just fine.
                input(
                    f"[{device.device_name}] Failed to set root. "
                    "Please check connection and press Enter to retry..."
                )

        process_name = self._get_process_name_for_showmap(device)
        raw_showmap_output = self._execute_showmap(
            device, process_name)
        if not raw_showmap_output:
            device.logger.error(
                "Problem with running %s. No output.", self.name,
            )
        else:
            parsed_data = self._parse_showmap_output(raw_showmap_output, device)
            self._insert_data_into_db(
                device,
                parsed_data,
                workload.name,
                reboot_count,
                probe_sample_count,
            )

    def _execute_showmap(
        self,
        device: AndroidDevice,
        process_name: str,
    ) -> str | None:
        try:
            user_specified_pid = device.adb_command(
                ["shell", "pidof", process_name]
            ).stdout
            return device.adb_command(
                ["shell", "showmap", user_specified_pid]
            ).stdout
        except AdbError:
            return None

    # pylint: disable=too-many-locals
    def _parse_showmap_output(
        self,
        output_str: str,
        device: AndroidDevice,
    ) -> Dict[str, Any]:
        """Parses the raw string showmap output into structured data.

        Args:
            output_str (str): The raw text output from the 'showmap' command.

        Returns:
            A dictionary of parsed data rows grouped by
            object name. The totals row is included under the 'TOTAL' key.
        """
        if not output_str:
            return {}

        lines = output_str.strip().split("\n")
        parsed_data = {}

        # Regex to identify a valid data line (starts with whitespace then a
        # digit).
        data_line_regex = re.compile(r"^\s*\d+")

        for line in lines:
            line_strip = line.strip()
            if not line_strip:
                continue

            # The TOTAL line has the word "TOTAL" at the very end.
            if line_strip.endswith("TOTAL"):
                parts = line_strip.split()

                # Exclude the "TOTAL" word.
                total_values = parts[:-1]
                num_numeric_headers = len(HEADERS) - 1
                if len(total_values) == num_numeric_headers:
                    total_data = {
                        HEADERS[i]: int(val)
                        for i, val
                        in enumerate(total_values)
                    }
                    total_data["object_name"] = "TOTAL"
                    parsed_data["TOTAL"] = total_data
                else:
                    device.logger.warning(
                        "Warning: Could not parse TOTAL line due to unexpected "
                        "number of values."
                    )
                    device.update_progress(
                        "Warning: Could not parse TOTAL line due to unexpected "
                        "number of values."
                    )
                continue

            if data_line_regex.match(line):
                row_values = {}
                start_pos = 0
                # Parse columns using fixed widths based on their end positions.
                for i, end_pos in enumerate(COLUMN_END_POS):
                    value_str = line[start_pos:end_pos].strip()
                    try:
                        # Assign parsed integer value or 0 if empty.
                        row_values[HEADERS[i]] = (
                            int(value_str) if value_str else 0)
                    except ValueError:
                        # Default to 0 if a value is unexpectedly not a number.
                        row_values[HEADERS[i]] = 0
                    start_pos = end_pos

                # The final column, 'object_name', takes the rest of the line.
                last_column = line[start_pos:].strip()
                parts = last_column.split(maxsplit=1)
                if len(parts) == 2 and parts[0].isdigit():
                    row_values[HEADERS[-2]] = int(parts[0])  # object_count
                    row_values[HEADERS[-1]] = parts[1]  # object_name
                else:
                    row_values[HEADERS[-1]] = last_column  # object_name

                showmap_row = row_values
                parsed_data[showmap_row["object_name"]] = showmap_row

        return parsed_data

    # pylint: disable=too-many-positional-arguments
    def _insert_data_into_db(
        self,
        device: AndroidDevice,
        parsed_data: Dict[str, int],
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
            CREATE TABLE IF NOT EXISTS showmap (
                id INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                reboot_count INTEGER NOT NULL,
                probe_sample_count INTEGER NOT NULL,
                device_name TEXT NOT NULL,
                workload_name TEXT,
                object_name TEXT,
                process_name TEXT,
                library_name TEXT,
                virtual_size INTEGER,
                RSS INTEGER,
                PSS INTEGER,
                shared_clean INTEGER,
                shared_dirty INTEGER,
                private_clean INTEGER,
                private_dirty INTEGER,
                swap INTEGER,
                swapPSS INTEGER,
                Anon_HugePages INTEGER,
                Shmem_PmdMapped INTEGER,
                File_PmdMapped INTEGER,
                Shared_Hugetlb INTEGER,
                Private_Hugetlb INTEGER,
                Locked INTEGER,
                object_count INTEGER
            )""")

            for object_name, value in parsed_data.items():
                process_name = object_name
                library_name = object_name
                if "==" in object_name:
                    process_name_matches = re.findall(
                        r"==(.*)-.*==", object_name)
                    process_name = (
                        process_name_matches[0]
                        if process_name_matches
                        else object_name
                    )
                    library_name_matches = re.findall(
                        r".*==(.*)", object_name)
                    library_name = (
                        library_name_matches[0] if
                        library_name_matches else
                        object_name
                    )
                row_data = (
                    timestamp,
                    reboot_count,
                    probe_sample_count,
                    device_name,
                    workload_name,
                    object_name,
                    process_name,
                    library_name,
                    value["virtual_size"],
                    value["RSS"],
                    value["PSS"],
                    value["shared_clean"],
                    value["shared_dirty"],
                    value["private_clean"],
                    value["private_dirty"],
                    value["swap"],
                    value["swapPSS"],
                    value["Anon_HugePages"],
                    value["Shmem_PmdMapped"],
                    value["File_PmdMapped"],
                    value["Shared_Hugetlb"],
                    value["Private_Hugetlb"],
                    value["Locked"],
                    value["object_count"],
                )
                insert_into_column_placeholders = ", ".join(
                    ["?"] * len(row_data))
                sql = f"""\
                INSERT INTO showmap (
                    timestamp,
                    reboot_count,
                    probe_sample_count,
                    device_name,
                    workload_name,
                    object_name,
                    process_name,
                    library_name,
                    virtual_size,
                    RSS,
                    PSS,
                    shared_clean,
                    shared_dirty,
                    private_clean,
                    private_dirty,
                    swap,
                    swapPSS,
                    Anon_HugePages,
                    Shmem_PmdMapped,
                    File_PmdMapped,
                    Shared_Hugetlb,
                    Private_Hugetlb,
                    Locked,
                    object_count
                ) VALUES ({insert_into_column_placeholders})
                """
                cursor.execute(sql, row_data)
            device.db_connection.commit()
        # end with device.db_lock
