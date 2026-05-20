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
from typing import TYPE_CHECKING

# Type hints are good but cause circular reference errors.
if TYPE_CHECKING:
    from runnables.runnable_data import RunnableData

from abc import ABC, abstractmethod
from utils.utils_terminal import TerminalPrintColors
# pylint: enable=wrong-import-position


class Workload(ABC):
    """Interface for workloads."""
    def __init__(self, name: str, description: str) -> None:
        """Initializes the Workload object."""
        self.name = name
        self.description = description

    def run_workload(self, runnable_data: RunnableData) -> None:
        """Runs the workload."""
        print(
            f"\t{TerminalPrintColors.LIGHT_GREY}",
            f"    └── {self.name}...",
            TerminalPrintColors.RESET,
            end="",
            flush=True,
        )
        self._run_workload(runnable_data)
        print(
            TerminalPrintColors.LIGHT_GREY,
            "DONE.",
            TerminalPrintColors.RESET,
            flush=True,
        )

    @abstractmethod
    def _run_workload(self, runnable_data: RunnableData) -> None:
        """The actual workload implementation."""

    @abstractmethod
    def stop_and_close_workload(self, runnable_data: RunnableData) -> None:
        """Stop and close the workload.

        Typically just close the app and return to the home screen.
        """

    @abstractmethod
    def creates_new_process(self) -> bool:
        """Weather this workload creates a new process.

        Some workloads may create a new process or affect
        an existing system process. True for new processes,
        False for existing ones.
        """
