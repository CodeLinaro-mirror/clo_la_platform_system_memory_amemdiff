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
# pylint: disable=wrong-import-position
from __future__ import annotations
from typing import Any, List, Dict, Callable, TYPE_CHECKING

# Type hints are good but cause circular reference errors.
if TYPE_CHECKING:
    from android_device import AndroidDevice
    from runnables.runnable_data import RunnableData

import io
import csv
import sys
import re
import collections

from copy import deepcopy
from dataclasses import asdict, dataclass, fields

from adb import Adb, AdbError
from runnables.run_system_probe.system_probe_interface import (   # pylint: disable=ungrouped-imports
    SystemProbe, SystemProbeResult, ProbeResultConfig)
from utils_terminal import TerminalPrintColors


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


# pylint: disable=too-many-instance-attributes,invalid-name
@dataclass
class ShowmapRow:
    """Dataclass for a row in the showmap output."""
    virtual_size: int = 0
    RSS: int = 0
    PSS: int = 0
    shared_clean: int = 0
    shared_dirty: int = 0
    private_clean: int = 0
    private_dirty: int = 0
    swap: int = 0
    swapPSS: int = 0
    Anon_HugePages: int = 0
    Shmem_PmdMapped: int = 0
    File_PmdMapped: int = 0
    Shared_Hugetlb: int = 0
    Private_Hugetlb: int = 0
    Locked: int = 0
    object_count: int = 0
    object_name: str = ""
    # pylint: enable=too-many-instance-attributes,invalid-name


class ShowmapData(SystemProbeResult):
    """System probe to fetch /proc/[pid]/showmap data from system_server."""

    def get_csv_data(self) -> str:
        """Converts the showmap data into a CSV formatted string."""
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=HEADERS)
        writer.writeheader()
        for row in list(self.data.values()):
            writer.writerow(asdict(row))
        return output.getvalue()

    def _get_normalized_key_names(self, data: Dict[str, List[ShowmapRow]]):
        d = deepcopy(data)

        intended_key = "[anon:dalvik-main space]"
        key_to_replace = "[anon:dalvik-main space (region space)]"
        if key_to_replace in d:
            d[intended_key] = d[key_to_replace]
            del d[key_to_replace]

        return d

    @staticmethod
    def aggregate_across_all_results(
        all_results: List[ShowmapData],
        aggregate_function: Callable[List[Any]],
        aggregate_name: str,
    ) -> SystemProbeResult:
        """Aggregates data across multiple ShowmapData results.

        This function takes a list of ShowmapData objects and applies a
        specified aggregation function (e.g., mean, sum) to the numeric
        fields of the showmap data. The aggregation is performed per
        object name, across all provided results.

        Args:
            all_results: A list of ShowmapData objects to be aggregated.
            aggregate_function: A callable that takes a list of numeric
        values and returns a single aggregated value.
            aggregate_name: A string suffix to be appended to the system
        probe name to identify the aggregation type (e.g., 'mean', 'diff').

        Returns:
            A new SystemProbeResult (specifically a ShowmapData instance)
        containing the aggregated data. The new instance will have a
        modified system probe name that includes the aggregate_name.
        """
        # Structure: {
        #   object_name: { field_name: [value1, value2, ...], ... }, ...
        # }
        aggregated_data = collections.defaultdict(
            lambda: collections.defaultdict(list))

        # Collect all values for each field of each object across all results
        for result in all_results:
            for object_name, showmap_row in result.data.items():
                for field in fields(showmap_row):
                    field_name = field.name
                    value = getattr(showmap_row, field_name)
                    if isinstance(value, (int, float)):
                        aggregated_data[object_name][field_name].append(value)

        # Apply the aggregate function to the collected values.
        final_aggregated_rows = {}
        for object_name, fields_data in aggregated_data.items():
            aggregated_fields = {
                field_name: aggregate_function(values)
                for field_name, values in fields_data.items()
            }
            aggregated_fields['object_name'] = object_name
            final_aggregated_rows[object_name] = ShowmapRow(**aggregated_fields)

        # Create a new ShowmapData instance with the aggregated data.
        first_result = all_results[0]
        return ShowmapData(
            android_device=first_result.android_device,
            probe_result_config=ProbeResultConfig(
                system_probe_name=(
                    f"{first_result.probe_result_config.system_probe_name}_"
                    f"{aggregate_name}"
                ),
                workload_used=first_result.workload_used,
                is_aggregate=True,
            ),
            data=final_aggregated_rows,
        )


# pylint: disable=too-few-public-methods
class SystemProbeShowmap(SystemProbe):
    """System probe to fetch memory details using showmap.

    Command used to fetch memory details:
    `showmap <PID>`

    This system probe is able to run the showmap command,
    parse its output, and place showmap data into the
    ShowmapData dataclass.
    """

    def __init__(self) -> None:
        """Initializes the SystemProbeShowmap object."""
        super().__init__(
            "SystemProbeShowmap",
            "Showmap for pid(s).",
        )

    def _run_analysis(self, runnable_data: RunnableData) -> ShowmapData | None:
        """Runs and parses the showmap command and returns the results."""
        serial = runnable_data.android_device_not_null.serial
        adb = Adb(serial)

        # Showmap requires adb to be running as root.
        while True:
            try:
                adb.root(quiet_terminal_output=True)
                break
            except AdbError as e:
                print(f"Error setting root: {e}")
                input("Check device and press Enter to retry...")

        raw_showmap_output = self._execute_showmap(
            adb,
            self._showmap_config.pids[0],
        )
        if raw_showmap_output:
            showmap_data_dict = self._parse_showmap_output(raw_showmap_output)
            return ShowmapData(
                android_device=runnable_data.android_device_not_null,
                probe_result_config=ProbeResultConfig(
                    system_probe_name=self.name,
                ),
                data=showmap_data_dict,
            )

        print(
            f"\t{TerminalPrintColors.RED}",
            f"Problem with running {self.name}. No output.",
            TerminalPrintColors.RESET,
        )
        return None

    def requires_pid_to_run(self) -> bool:
        """Whether this system probe requires a PID to run properly."""
        return True

    def _execute_showmap(self, adb: Adb, pid: int) -> str | None:
        try:
            return adb.adb_command(["shell", "showmap", str(pid)]).stdout
        except AdbError:
            return None

    # pylint: disable=too-many-locals
    def _parse_showmap_output(self, output_str: str) -> Dict[str, Any]:
        """Parses the raw string showmap output into structured data.

        Args:
            output_str (str): The raw text output from the 'showmap' command.

        Returns:
            A dictionary of parsed data rows (ShowmapRow dataclasses) grouped by
            object name. The totals row is included under the 'TOTAL' key.
        """
        lines = output_str.strip().split('\n')
        parsed_data = {}

        # Regex to identify a valid data line (starts with whitespace then a
        # digit).
        data_line_regex = re.compile(r'^\s*\d+')

        for line in lines:
            line_strip = line.strip()
            if not line_strip:
                continue

            # The TOTAL line has the word "TOTAL" at the very end.
            if line_strip.endswith('TOTAL'):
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
                    total_data['object_name'] = 'TOTAL'
                    parsed_data['TOTAL'] = ShowmapRow(**total_data)
                else:
                    print(
                        "Warning: Could not parse TOTAL line due to unexpected "
                        "number of values.",
                        file=sys.stderr,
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
                row_values[HEADERS[-1]] = line[start_pos:].strip()

                showmap_row = ShowmapRow(**row_values)
                parsed_data[showmap_row.object_name] = showmap_row

        return parsed_data
