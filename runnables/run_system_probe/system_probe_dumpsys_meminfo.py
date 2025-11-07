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
from statistics import mean

from dataclasses import asdict, dataclass, fields
from typing import Dict, List, Any, Callable, TYPE_CHECKING

from adb import Adb, AdbError
from runnables.run_system_probe.system_probe_interface import (
    SystemProbe, SystemProbeResult, ProbeResultConfig)
from utils_terminal import TerminalPrintColors
from utils_compute_aggregate_data import aggregate_dictionary_values

if TYPE_CHECKING:
    from android_device import AndroidDevice
    from runnables.runnable_data import RunnableData


@dataclass
class DumpsysMeminfoEntry:
    """A dataclass to hold a row from the dumpsys meminfo output."""
    pss_total: int
    private_dirty: int
    private_clean: int
    swap_dirty: int
    rss_total: int
    heap_size: int
    heap_alloc: int
    heap_free: int


class DumpsysMeminfoData(SystemProbeResult):
    """System probe to fetch dumpsys meminfo data."""

    def get_csv_data(self) -> str:
        """Converts the dumpsys meminfo data into a CSV formatted string."""
        output = io.StringIO()
        if not self.data:
            return ""

        fieldnames = [field.name for field in fields(DumpsysMeminfoEntry)]
        if "process_name" in fieldnames:
            fieldnames.remove("process_name")
        fieldnames.insert(0, "process_name")
        fieldnames.insert(0, "map_name")

        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for process_name, dumpsys_data in self.data.items():
            for dumpsys_map_name, entry in dumpsys_data.items():
                row = asdict(entry)
                row["process_name"] = process_name
                row["map_name"] = dumpsys_map_name
                writer.writerow(row)
        return output.getvalue()

    @staticmethod
    def aggregate_across_all_results(
        all_results: List[DumpsysMeminfoData],
        _: Callable[[List[Any]], Any],
        aggregate_name: str,
    ) -> SystemProbeResult:
        """Aggregates data across multiple DumpsysMeminfoData results."""

        average_results = aggregate_dictionary_values(
            [r.data for r in all_results],
            mean,
            DumpsysMeminfoEntry,
        )

        return DumpsysMeminfoData(
            all_results[0].android_device,
            probe_result_config=ProbeResultConfig(
                system_probe_name=(
                    f"{all_results[0].probe_result_config.system_probe_name}_"
                    f"{aggregate_name}"
                ),
                workload_used=all_results[0].workload_used,
                is_aggregate=True,
            ),
            data=average_results,
        )


# pylint: disable=too-few-public-methods
class SystemProbeDumpsysMeminfo(SystemProbe):
    """System probe to fetch memory details using dumpsys meminfo.

    Command used to fetch memory details:
    `dumpsys meminfo <PID>`

    This system probe is able to run the dumpsys meminfo command,
    parse its output, and place meminfo data into the
    DumpsysMeminfoData dataclass.
    """

    def __init__(self) -> None:
        """Initializes the SystemProbeDumpsysMeminfo object."""
        super().__init__(
            "SystemProbeDumpsysMeminfo",
            "Parses `dumpsys meminfo <pid>` for top processes from procrank.",
        )

    def _run_analysis(
            self, runnable_data: RunnableData
    ) -> SystemProbeResult | None:
        """Runs and parses dumpsys meminfo and returns the results."""
        adb = Adb(runnable_data.android_device_not_null.serial)
        try:
            # Procrank is used to fetch PIDs which will feed into the dumpsys
            # meminfo command.
            procrank_cmd = (
                "procrank -w | "
                "head -n 20 | "
                "tail -n +2 | "
                "awk '{print $5 \" \" $1}'"
            )
            result = adb.adb_command(["shell", procrank_cmd])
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

        all_processes_meminfo: Dict[str, DumpsysMeminfoEntry] = {}
        for line in lines:
            parts = line.split()
            if len(parts) != 2:
                continue
            process_name, pid_str = parts
            try:
                pid = int(pid_str)
            except ValueError:
                continue

            parsed_output = self._execute_and_parse_dumpsys_meminfo_for_process(
                adb, pid, process_name)
            if parsed_output:
                all_processes_meminfo[process_name] = parsed_output

        if not all_processes_meminfo:
            print(
                TerminalPrintColors.RED,
                f"Problem with running {self.name}. No output.",
                TerminalPrintColors.RESET,
            )
            return None

        return DumpsysMeminfoData(
            android_device=runnable_data.android_device_not_null,
            probe_result_config=ProbeResultConfig(
                system_probe_name=self.name,
                workload_used=(
                    runnable_data.workload.name
                    if runnable_data.workload else None
                ),
            ),
            data=all_processes_meminfo,
        )

    def requires_pid_to_run(self) -> bool:
        """Whether this system probe requires a PID to run properly."""
        return False

    # pylint: disable=too-many-locals, too-many-branches
    def _parse_dumpsys_meminfo(
        self, dumpsys_output: str
    ) -> Dict[str, DumpsysMeminfoEntry]:
        """Parses the dumpsys meminfo output for a process."""
        entries: Dict[str, DumpsysMeminfoEntry] = {}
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
                break # We are done with the section we care about.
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
                entry = DumpsysMeminfoEntry(
                    pss_total=int(data_parts_str[0]),
                    private_dirty=int(data_parts_str[1]),
                    private_clean=int(data_parts_str[2]),
                    swap_dirty=int(data_parts_str[3]),
                    rss_total=int(data_parts_str[4]),
                    heap_size=int(data_parts_str[5]),
                    heap_alloc=int(data_parts_str[6]),
                    heap_free=int(data_parts_str[7]),
                )
                entries[category] = entry
            except (ValueError, IndexError):
                continue
        return entries

    def _execute_and_parse_dumpsys_meminfo_for_process(
        self, adb: Adb, pid: int, process_name: str
    ) -> Dict[str, DumpsysMeminfoEntry] | None:
        """Executes 'adb shell dumpsys meminfo <pid>' and parses the output."""
        try:
            result = adb.adb_command(["shell", "dumpsys", "meminfo", str(pid)])
            blah = self._parse_dumpsys_meminfo(result.stdout)
            return blah
        except AdbError as e:
            print(
                "\n\n========= Issue calling dumpsys meminfo for "
                f"{pid} ({process_name}) =========\n\n"
                f"error: {e}\n\n"
            )
            return None
