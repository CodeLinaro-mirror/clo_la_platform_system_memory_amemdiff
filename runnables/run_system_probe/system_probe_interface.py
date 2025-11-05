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
from typing import Any, List, Type, Callable, TYPE_CHECKING

# Type hints are good but cause circular reference errors.
if TYPE_CHECKING:
    from runnables.runnable_data import RunnableData
    from android_device import AndroidDevice

import os

from abc import ABC, abstractmethod
from dataclasses import dataclass
from adb import adb
from utils_terminal import TerminalPrintColors
from utils import run_subprocess_cmd
# pylint: enable=wrong-import-position


def _get_pids_of_package_name(
    package_name: str,
    device_serial: str,
) -> List[int]:
    """Gets the PID of a running application package."""
    # Add a delay to give the app time to start.
    pid_cmd = [
        adb.get_adb_path(),
        "-s",
        device_serial,
        "shell",
        "pidof",
        package_name,
    ]
    completed_process = run_subprocess_cmd(pid_cmd)

    if completed_process.returncode != 0:
        raise RuntimeError(
            f"Couldn't find any packages named '{package_name}'.")

    return [int(pid.strip()) for pid in completed_process.stdout.split(" ")]


@dataclass
class ProbeResultConfig:
    """A container for probe configuration and data."""
    system_probe_name: str = "SystemProbeShowmap"
    workload_used: str = ""
    is_aggregate: bool = False


class SystemProbeResult(ABC):
    """Abstract class for probes which fetch system memory details."""

    def __init__(
        self,
        android_device: AndroidDevice,
        probe_result_config: ProbeResultConfig,
        data: Any = None
    ):
        self.android_device = android_device
        self.probe_result_config = probe_result_config
        self.data = data

    @abstractmethod
    def get_csv_data(self) -> str:
        """Returns the data in a CSV string format."""

    def write_out(self, directory: str):
        """Writes this result to a directory as CSV.

         Args:
             directory: the directory to write CSV files to. Creates it,
                        if doesn't already exist.
         """
        if not os.path.isdir(directory):
            os.mkdir(directory)

        file_name = (
            "device_"
            f"{self.android_device.device_name}_"
            f"{self.probe_result_config.workload_used}_"
            f"{self.probe_result_config.system_probe_name}.csv"
        )
        with open(
            os.path.join(directory, file_name),
            "w",
            encoding="UTF-8",
        ) as f:
            f.write(self.get_csv_data())

        with open(
            os.path.join(
                directory,
                f"device_{self.android_device.device_name}_details.txt",
            ),
            "w",
            encoding="UTF-8",
        ) as f:
            f.write(str(self))

    def compare_against(
        self,
        target_result: SystemProbeResult,
        system_prob_type: Type[SystemProbeResult],
    ) -> SystemProbeResult:
        """Calculates the difference between this result and a target result.


        This method compares the `data` of the current `SystemProbeResult`
        instance (`self`) with a `target_result`. It computes the difference
        for numeric values and fields within nested objects/dataclasses.
        Non-numeric fields are retained from the `self` instance.

        The result of the comparison is a new `SystemProbeResult` instance
        containing the calculated differences.

        Args:
            target_result: The `SystemProbeResult` to compare against. The
        values in this result are subtracted from the values in `self`.
            system_prob_type: The specific `SystemProbeResult` class (e.g.,
        `ShowmapData`, `ProcMeminfoData`) to use for creating the returned
        diff result object.

         Returns:
             A new `SystemProbeResult` instance containing the difference
        data. The `system_probe_name` of the new result will have a '_diff'
        suffix.
         """
        diff_data = {}

        assert (
            self.probe_result_config.system_probe_name ==
            target_result.probe_result_config.system_probe_name
        )

        # Assuming data is a dictionary.
        # pylint: disable=too-many-nested-blocks
        for key, value in self.data.items():
            if key in target_result.data:
                target_value = target_result.data[key]

                if (
                    isinstance(value, (int, float)) and
                    isinstance(target_value, (int, float))
                ):
                    diff_data[key] = value - target_value
                elif (
                    hasattr(value, '__dict__') and
                    hasattr(target_value, '__dict__')
                ):
                    # Handle dataclasses/objects.
                    diff_obj = {}
                    for field in value.__dict__:
                        if hasattr(target_value, field):
                            val1 = getattr(value, field)
                            val2 = getattr(target_value, field)
                            if (
                                isinstance(val1, (int, float)) and
                                isinstance(val2, (int, float))
                            ):
                                diff_obj[field] = val1 - val2
                            else:
                                # Keep non-numeric as is.
                                diff_obj[field] = val1
                    diff_data[key] = type(value)(**diff_obj)

        diff_system_probe_result = system_prob_type(
            android_device=self.android_device,
            probe_result_config=ProbeResultConfig(
                system_probe_name=(
                    f"{self.probe_result_config.system_probe_name}_diff"),
                workload_used=self.probe_result_config.workload_used,
                is_aggregate=True
            ),
            data=diff_data,
        )
        diff_system_probe_result.android_device.description = (
            f"{self.android_device.device_name} - "
            f"{target_result.android_device.device_name}"
        )
        return diff_system_probe_result

    @staticmethod
    def aggregate_across_all_results(
        all_results: List[SystemProbeResult],
        aggregate_function: Callable[List[Any]],
        aggregate_name: str,
    ) -> SystemProbeResult:
        """Aggregoxates data across several results."""

    def __str__(self) -> str:
        # Indent the multi-line string from the nested object.
        indented_device_str = str(self.android_device).replace('\n', '\n\t')

        return (
            "SystemProbeResult(\n"
            f"\tandroid_device: {indented_device_str}\n"
            "\tsystem_probe_name: "
            f"{self.probe_result_config.system_probe_name}\n"
            f"\tworkload_used: {self.probe_result_config.workload_used}\n"
            f"\tdata type: {type(self.data)}\n"
            f"\tis_aggregate: {self.probe_result_config.is_aggregate}\n"
            f")"
        )


# TODO(b/450666066): refactor default configs for system probes.
# pylint: disable=too-few-public-methods
class DefaultShowmapConfig:
    """Default config for /proc/[PID]/showmap.

    Specifies the PID to be used when fetching showmap data.
    """

    def __init__(self, runnable_data: RunnableData):
        self.pids = _get_pids_of_package_name(
            "system_server",
            runnable_data.android_device_not_null.serial,
        )


class SystemProbe(ABC):

    """Interface for system probes."""
    def __init__(self, name: str, description: str) -> None:
        self.name = name
        self.description = description
        # TODO(b/450666066): refactor default configs for system probes.
        self._showmap_config = None

    @abstractmethod
    def requires_pid_to_run(self) -> bool:
        """Whether this system probe requires a PID to run properly."""

    def run_analysis(
        self,
        runnable_data: RunnableData
    ) -> SystemProbeResult | None:
        """Starts the analysis and returns the result with proper fields set."""
        system_probe_result = self._run_analysis_with_decorator(runnable_data)
        if system_probe_result:
            system_probe_result.android_device = (
                runnable_data.android_device_not_null)
            system_probe_result.workload_used = (
                runnable_data.workload_not_null.name)
            return system_probe_result

        return None

    @abstractmethod
    def _run_analysis(
        self,
        runnable_data: RunnableData
    ) -> SystemProbeResult | None:
        """Run the system probe to fetch and return memory data."""

    def _run_analysis_with_decorator(
        self,
        runnable_data: RunnableData,
    ) -> SystemProbeResult | None:
        print(
            f"\t{TerminalPrintColors.LIGHT_GREY}",
            f"    └── {self.name}...",
            TerminalPrintColors.RESET,
            end="",
        )
        self._load_default_config(runnable_data)
        result = self._run_analysis(runnable_data)
        print(
            TerminalPrintColors.LIGHT_GREY,
            "DONE.",
            TerminalPrintColors.RESET,
            flush=True,
        )

        return result

    def _load_default_config(self, runnable_data: RunnableData):
        self._showmap_config = DefaultShowmapConfig(runnable_data)
