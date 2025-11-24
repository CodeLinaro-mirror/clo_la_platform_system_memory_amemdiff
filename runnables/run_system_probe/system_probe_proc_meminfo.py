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

from __future__ import annotations
import io
import csv
from typing import Dict, List, Any, Callable, TYPE_CHECKING

from adb import Adb, AdbError
from runnables.run_system_probe.system_probe_interface import (
    SystemProbe, SystemProbeResult, ProbeResultConfig)
from utils_terminal import TerminalPrintColors

if TYPE_CHECKING:
    from android_device import AndroidDevice
    from runnables.runnable_data import RunnableData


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
        for name, value in self.data.items():
            writer.writerow(
                {"name": name, "value": value})
        return output.getvalue()

    @staticmethod
    def aggregate_across_all_results(
        all_results: List[ProcMeminfoData],
        aggregate_function: Callable[[List[Any]], Any],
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
            A new ProcMeminfoData instance containing the aggregate data.
        The new instance will have a modified system probe name that
        includes a "_name" suffix.
        """
        aggregated_data = {}
        if not all_results:
            return ProcMeminfoData(
                None,
                probe_result_config=ProbeResultConfig(
                    system_probe_name=f"_{aggregate_name}",
                    is_aggregate=True,
                ),
                data={},
            )

        # Assuming all results have the same keys.
        for key in all_results[0].data.keys():
            values = [r.data.get(key, 0) for r in all_results]
            aggregated_data[key] = aggregate_function(values)

        return ProcMeminfoData(
            all_results[0].android_device,
            probe_result_config=ProbeResultConfig(
                system_probe_name=(
                    f"{all_results[0].probe_result_config.system_probe_name}_"
                    f"{aggregate_name}"
                ),
                workload_used=all_results[0].probe_result_config.workload_used,
                is_aggregate=True,
            ),
            data=aggregated_data,
        )


# pylint: disable=too-few-public-methods
class SystemProbeProcMeminfo(SystemProbe):
    """System probe to fetch memory details using /proc/meminfo.

    Command used to fetch memory details:
    `cat /proc/meminfo`

    This system probe is able to read /proc/meminfo data,
    parse its output, and place meminfo data into the
    ProcMeminfoData dataclass.
    """

    def __init__(self) -> None:
        """Initializes the SystemProbeProcMeminfo object."""
        super().__init__(
            "SystemProbeProcMeminfo",
            "Parses /proc/meminfo.",
        )

    def _run_analysis(
        self, runnable_data: RunnableData) -> SystemProbeResult | None:
        """Runs and parses /proc/meminfo and returns the results."""
        adb = Adb(runnable_data.android_device_not_null.serial)
        parsed_output = self._execute_and_parse_proc_meminfo(adb)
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
                if len(value_parts) > 0 and value_parts[0].isdigit():
                    meminfo_data[key] = int(value_parts[0])

        return meminfo_data

    def _execute_and_parse_proc_meminfo(
        self, adb: Adb) -> Dict[str, int] | None:
        """Executes 'adb shell cat /proc/meminfo' and parses the output.

        returns:
            A dictionary of the parsed data if successful, otherwise None.
        """
        try:
            result = adb.adb_command(["shell", "cat", "/proc/meminfo"])
            return self._parse_proc_meminfo(result.stdout)
        except AdbError as e:
            print(f"\n\n========= Issue calling cat /proc/meminfo =========\n\n"
                    f"error: {e}\n\n")
            return None
