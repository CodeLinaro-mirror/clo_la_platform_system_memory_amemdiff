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

import time

from runnables.run_workload.workloads.workload_interface import Workload
from utils import run_subprocess_cmd
from adb import adb
# pylint: enable=wrong-import-position


class SteadyStateWorkload(Workload):
    """Workload for putting the device into a steady state.

    All running apps are closed to bring the device to a steady state.
    """
    def __init__(self) -> None:
        """Initializes the SteadyStateWorkload object."""
        super().__init__(
            "SteadyStateWorkload",
            "Device not actively running any apps or major processes.",
        )

    def _run_workload(self, runnable_data: RunnableData) -> None:
        """Closes all running apps to reach a steady state."""
        self._ensure_running_apps_are_closed(
            runnable_data.android_device_not_null.serial)
        time.sleep(10)

    def creates_new_process(self) -> bool:
        """Whether this workload creates a new PID, such as launching an app."""
        return False

    def stop_and_close_workload(self, runnable_data: RunnableData) -> None:
        """Stop and close the workload.

        Typically just close the app and return to the home screen.
        """
        self._ensure_running_apps_are_closed(
            runnable_data.android_device_not_null.serial)

    def _ensure_running_apps_are_closed(self, serial: str) -> None:
        """Ensures all running apps are closed."""
        _ = run_subprocess_cmd([
            adb.get_adb_path(),
            "-s",
            serial,
            "shell",
            "am",
            "force-stop",
            "all",
        ])
        _ = run_subprocess_cmd([
            adb.get_adb_path(),
            "-s",
            serial,
            "shell",
            "am",
            "force-stop",
            "current",
        ])
        _ = run_subprocess_cmd([
            adb.get_adb_path(),
            "-s",
            serial,
            "shell",
            "am",
            "kill",
            "all",
        ])
        _ = run_subprocess_cmd([
            adb.get_adb_path(),
            "-s",
            serial,
            "shell",
            "am",
            "clear-recent-apps",
        ])
