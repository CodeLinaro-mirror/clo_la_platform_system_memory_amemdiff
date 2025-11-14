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
from dataclasses import dataclass, fields
from typing import Dict, List, Any, Callable, TYPE_CHECKING

from adb import Adb, AdbError
from runnables.run_system_probe.system_probe_interface import \
    SystemProbe, SystemProbeResult, ProbeResultConfig
from utils_terminal import TerminalPrintColors

if TYPE_CHECKING:
    from android_device import AndroidDevice
    from runnables.runnable_data import RunnableData

@dataclass
class ProcrankEntry:
    pid: int
    vss: int
    rss: int
    pss: int
    uss: int
    swap: int
    pswap: int
    uswap: int
    zswap: int
    cmdline: str


class ProcrankData(SystemProbeResult):
    """System probe to fetch procrank data."""

    def get_csv_data(self) -> str:
        """Converts the procrank data into a CSV formatted string."""
        output = io.StringIO()
        if not self.data:
            return ""

        # Get field names from the ProcrankEntry dataclass
        fieldnames = [field.name for field in fields(ProcrankEntry)]
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for _, entry in self.data.items():
            writer.writerow(entry.__dict__)
        return output.getvalue()

    @staticmethod
    def aggregate_across_all_results(
        all_results: List[ProcrankData],
        aggregate_function: Callable[[List[Any]], Any],
        aggregate_name: str,
    ) -> SystemProbeResult:
        """Aggregates data across multiple ProcrankData results."""
        # This is complex. Let's aggregate by cmdline.
        # We will sum the values for each process name.
        process_map: Dict[str, Dict[str, List[int]]] = {}

        for result in all_results:
            for cmdline, entry in result.data.items():
                if cmdline not in process_map:
                    process_map[entry.cmdline] = {
                        'vss': [], 'rss': [], 'pss': [], 'uss': [],
                        'swap': [], 'pswap': [], 'uswap': [], 'zswap': []
                    }
                process_map[cmdline]['vss'].append(entry.vss)
                process_map[cmdline]['rss'].append(entry.rss)
                process_map[cmdline]['pss'].append(entry.pss)
                process_map[cmdline]['uss'].append(entry.uss)
                process_map[cmdline]['swap'].append(entry.swap)
                process_map[cmdline]['pswap'].append(entry.pswap)
                process_map[cmdline]['uswap'].append(entry.uswap)
                process_map[cmdline]['zswap'].append(entry.zswap)

        aggregated_data = {}
        for cmdline, values in process_map.items():
            aggregated_entry = ProcrankEntry(
                pid=0, # PID is not meaningful in aggregate
                cmdline=cmdline,
                vss=int(aggregate_function(values['vss'])),
                rss=int(aggregate_function(values['rss'])),
                pss=int(aggregate_function(values['pss'])),
                uss=int(aggregate_function(values['uss'])),
                swap=int(aggregate_function(values['swap'])),
                pswap=int(aggregate_function(values['pswap'])),
                uswap=int(aggregate_function(values['uswap'])),
                zswap=int(aggregate_function(values['zswap'])),
            )
            aggregated_data[cmdline] = aggregated_entry

        return ProcrankData(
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
class SystemProbeProcrank(SystemProbe):
    """System probe to fetch memory details using procrank.

    Command used to fetch memory details:
    `procrank`

    This system probe is able to run the procrank command,
    parse its output, and place procrank data into the
    ProcrankData dataclass.
    """

    def __init__(self) -> None:
        """Initializes the SystemProbeProcrank object."""
        super().__init__(
            "SystemProbeProcrank",
            "Parses procrank.",
        )

    def _run_analysis(
        self, runnable_data: RunnableData) -> SystemProbeResult | None:
        """Runs and parses procrank and returns the results."""
        adb = Adb(runnable_data.android_device_not_null.serial)
        parsed_output = self._execute_and_parse_procrank(adb)
        if not parsed_output:
            print(
                TerminalPrintColors.RED,
                f"Problem with running {self.name}. No output.",
                TerminalPrintColors.RESET,
            )
            return None

        return ProcrankData(
            android_device=runnable_data.android_device_not_null,
            probe_result_config=ProbeResultConfig(
                system_probe_name=self.name,
                workload_used=(
                    runnable_data.workload.name
                    if runnable_data.workload else None
                ),
            ),
            data=parsed_output,
        )

    def requires_pid_to_run(self) -> bool:
        """Whether this system probe requires a PID to run properly."""
        return False

    def _parse_procrank(self, procrank_output: str) -> Dict[str, ProcrankEntry]:
        lines = procrank_output.strip().split('\n')
        entries = {}
        header_found = False
        for line in lines:
            if not header_found:
                if 'PID' in line and 'cmdline' in line:
                    header_found = True
                continue

            if '------' in line:
                continue
            if 'TOTAL' in line:
                break # Stop before the total line

            parts = line.split()
            if len(parts) < 10:
                continue

            try:
                # Helper to parse values like '1234K' into 1234
                def parse_mem_value(s: str) -> int:
                    s_upper = s.upper()
                    if s_upper.endswith('K'):
                        return int(s_upper[:-1])
                    if s_upper.endswith('M'):
                        return int(s_upper[:-1]) * 1024
                    if s_upper.endswith('G'):
                        return int(s_upper[:-1]) * 1024 * 1024
                    return int(s)

                entry = ProcrankEntry(
                    pid=int(parts[0]),
                    vss=parse_mem_value(parts[1]),
                    rss=parse_mem_value(parts[2]),
                    pss=parse_mem_value(parts[3]),
                    uss=parse_mem_value(parts[4]),
                    swap=parse_mem_value(parts[5]),
                    pswap=parse_mem_value(parts[6]),
                    uswap=parse_mem_value(parts[7]),
                    zswap=parse_mem_value(parts[8]),
                    cmdline=' '.join(parts[9:])
                )
                entries[entry.cmdline] = entry
            except (ValueError, IndexError):
                # Ignore lines that can't be parsed
                continue
        return entries

    def _execute_and_parse_procrank(
        self, adb: Adb) -> Dict[str, ProcrankEntry] | None:
        """Executes 'adb shell procrank' and parses the output."""
        try:
            result = adb.adb_command(["shell", "procrank"])
            return self._parse_procrank(result.stdout)
        except AdbError as e:
            print(f"\n\n========= Issue calling procrank =========\n\n"
                  f"error: {e}\n\n"
                  "Procrank might not be available on this device or build. "
                  "Try `adb shell procrank` to check.")
            return None
