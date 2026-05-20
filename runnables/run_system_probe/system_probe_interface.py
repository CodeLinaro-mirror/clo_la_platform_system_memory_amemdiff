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
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Dict
from utils.utils_terminal import TerminalPrintColors

# Type hints are good but cause circular reference errors.
if TYPE_CHECKING:
    from android_device import AndroidDevice
    from runnables.run_workload.workloads.workload_interface import Workload
    from runnables.runnable_data import RunnableData


class SystemProbe(ABC):
    """Interface for system probes."""

    def __init__(
        self,
        name: str,
        description: str,
    ) -> None:
        self.name = name
        self.description = description
        self.custom_settings: Dict[str, str]

    def record_probe_data(self, runnable_data: RunnableData) -> None:
        """Starts the analysis and records probe data into the database."""
        system_probe_result = self._record_probe_data_with_decorator(
            runnable_data
        )
        if system_probe_result:
            system_probe_result.android_device = (
                runnable_data.android_device_not_null)
            system_probe_result.probe_result_config.workload_used = (
                runnable_data.workload_not_null.name)
            return system_probe_result

        return None

    @abstractmethod
    def _record_probe_data(
        self,
        android_device: AndroidDevice,
        workload: Workload,
        reboot_count: int,
        probe_sample_count: int,
    ) -> None:
        """Run the system probe to fetch and return memory data."""

    def _record_probe_data_with_decorator(
        self,
        runnable_data: RunnableData,
    ) -> None:
        print(
            f"\t{TerminalPrintColors.LIGHT_GREY}",
            f"    └── {self.name}...",
            TerminalPrintColors.RESET,
            end="",
        )
        result = self._record_probe_data(
            runnable_data.android_device_not_null,
            runnable_data.workload_not_null,
            runnable_data.reboot_count,
            runnable_data.probe_sample_count,
        )
        print(
            TerminalPrintColors.LIGHT_GREY,
            "DONE.",
            TerminalPrintColors.RESET,
            flush=True,
        )

        return result
