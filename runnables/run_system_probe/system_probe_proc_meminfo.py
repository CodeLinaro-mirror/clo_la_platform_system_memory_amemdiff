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

"""System probe to fetch /proc/meminfo data."""

# pylint: disable=wrong-import-position
from __future__ import annotations
from typing import Dict, List, Any, Callable, TYPE_CHECKING

# Type hints are good but cause circular reference errors.
if TYPE_CHECKING:
    from android_device import AndroidDevice
    from runnables.runnable_data import RunnableData

import io
import csv

from adb import adb
from runnables.run_system_probe.system_probe_interface import (  # pylint: disable=ungrouped-imports
    SystemProbe, SystemProbeResult, ProbeResultConfig)
from utils import run_subprocess_cmd
from utils_terminal import TerminalPrintColors
# pylint: enable=wrong-import-position


class ProcMeminfoData(SystemProbeResult):
    """System probe to fetch /proc/meminfo data."""

    def get_csv_data(self) -> str:
        """Converts the /proc/meminfo data into a CSV formatted string.

        Example output:
            name,value
            MemTotal,7752984
            MemFree,595552
            MemAvailable,3469004
            Buffers,49752
            ...
        """
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["name", "value"])
        writer.writeheader()
        for key, value in self.data.items():
            writer.writerow({"name": key, "value": value})
        return output.getvalue()

    def _get_normalized_key_names(self, data: Dict[str, List[Any]]):
        return data

    @staticmethod
    def aggregate_across_all_results(
        all_results: List[ProcMeminfoData],
        aggregate_function: Callable[List[Any]],
        aggregate_name: str,
    ) -> SystemProbeResult:
        """Aggregates data across multiple ProcMeminfoData results.

        This function takes a list of ProcMeminfoData objects and applies a
        specified aggregation function (e.g., mean, sum) to the numeric values
        of the /proc/meminfo data. The aggregation is performed per metric name
        (e.g., 'MemTotal', 'MemFree') across all provided results.

        Args:
            all_results: A list of ProcMeminfoData objects to be aggregated.
            aggregate_function: A callable that takes a list of numeric
        values and returns a single aggregated value.
            aggregate_name: A string suffix to be appended to the system
        probe name to identify the aggregation type (e.g., 'mean', 'diff').

        Returns:
            A new SystemProbeResult (specifically a ProcMeminfoData instance)
        containing the aggregated data. The new instance will have a modified
        system probe name that includes the aggregate_name.
        """
        series_list = {}
        for result in all_results:
            for key, value in result.data.items():
                if key not in series_list:
                    series_list[key] = [value]
                else:
                    series_list[key].append(value)

        aggregate_result_data = {}
        for field_name, values in series_list.items():
            aggregate_result_data[field_name] = aggregate_function(values)

        return ProcMeminfoData(
            all_results[0].android_device,
            probe_result_config=ProbeResultConfig(
                system_probe_name=(
                    f"{all_results[0].probe_result_config.system_probe_name}_"
                    f"{aggregate_name}"
                ),
                workload_used=all_results[0].workload_used,
                is_aggregate=True,
            ),
            data=aggregate_result_data,
        )


# pylint: disable=too-few-public-methods
class SystemProbeProcMeminfo(SystemProbe):
    """System probe for the /proc/meminfo command."""

    def __init__(self) -> None:
        """Initializes the SystemProbeProcMeminfo object."""
        super().__init__(
            "SystemProbeProcMeminfo",
            "Parses /proc/meminfo.",
        )

    def _run_analysis(
        self, runnable_data: RunnableData) -> SystemProbeResult | None:
        """Runs and parses /proc/meminfo and returns the results."""
        parsed_output = self._execute_and_parse_proc_meminfo(
            runnable_data.android_device_not_null.serial)
        if not parsed_output:
            print(
                TerminalPrintColors.RED,
                f"Problem with running {self.name}. No output.",
                TerminalPrintColors.RESET,
            )
            return None

        return ProcMeminfoData(
            android_device=runnable_data.android_device_not_null,
            probe_result_config=ProbeResultConfig(
                system_probe_name=self.name,
            ),
            data=parsed_output,
        )

    def requires_pid_to_run(self) -> bool:
        """Whether this system probe requires a PID to run properly."""
        return False

    def _parse_proc_meminfo(self, proc_meminfo_output: str) -> Dict[str, int]:
        meminfo = {}
        for line in proc_meminfo_output.strip().split("\n"):
            parts = line.split(":")
            if len(parts) == 2:
                key = parts[0].strip()
                value_str = parts[1].strip()
                value_parts = value_str.split()
                if len(value_parts) > 0 and value_parts[0].isdigit():
                    meminfo[key] = int(value_parts[0])
        return meminfo

    def _execute_and_parse_proc_meminfo(
        self, serial: str) -> Dict[str, int] | None:
        """Executes 'adb shell cat /proc/meminfo' and parses the output.

        returns:
            A dictionary of the parsed data if successful, otherwise None.
        """
        adb_result = run_subprocess_cmd([
            adb.get_adb_path(),
            "-s",
            serial,
            "shell",
            "cat",
            "/proc/meminfo",
        ])

        if adb_result.returncode != 0 or not adb_result.stdout:
            print(f"\n\n========= Issue calling cat /proc/meminfo =========\n\n"
                    f"stderr: {adb_result.stderr}\n\n")
            return None

        return self._parse_proc_meminfo(adb_result.stdout)
