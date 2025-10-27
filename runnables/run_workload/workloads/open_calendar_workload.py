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


class OpenCalendarWorkload(Workload):
    """Workload for opening the calendar app."""

    def __init__(self) -> None:
        """Initializes the OpenCalendarWorkload object."""
        super().__init__(
            name="OpenCalendarWorkload",
            description="Opens the default calendar app.",
        )

    def _run_workload(self, runnable_data: RunnableData) -> None:
        """Opens the calendar app."""

        _ = run_subprocess_cmd([
            adb.get_adb_path(),
            "-s",
            runnable_data.android_device_not_null.serial,
            "shell",
            "am",
            "start",
            "-a",
            "android.intent.action.MAIN",
            "-c",
            "android.intent.category.APP_CALENDAR",
        ])
        # Wait for the app to open.
        time.sleep(5)

    def creates_new_process(self) -> bool:
        """Whether this workload creates a new PID, such as launching an app."""
        return True

    def stop_and_close_workload(self, runnable_data: RunnableData) -> None:
        """Stop and close the workload.

        Typically just close the app and return to the home screen.
        """
        _ = run_subprocess_cmd([
            adb.get_adb_path(),
            "-s",
            runnable_data.android_device_not_null.serial,
            "shell",
            "am",
            "clear-recent-apps",
        ])
        _ = run_subprocess_cmd([
            adb.get_adb_path(),
            "-s",
            runnable_data.android_device_not_null.serial,
            "shell",
            "am",
            "force-stop",
            "com.google.android.calendar",
        ])
