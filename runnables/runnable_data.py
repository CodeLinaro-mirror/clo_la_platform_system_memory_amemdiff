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
from typing import List, TYPE_CHECKING

# Type hints are good but cause circular reference errors.
if TYPE_CHECKING:
    from android_device import AndroidDevice

import argparse

from run_config import RunConfig
from runnables.run_system_probe.system_probe_interface import (
    SystemProbeResult)
from runnables.run_workload.workloads.workload_interface import Workload
# pylint: enable=wrong-import-position


class RunnableData:
    """All encapsulating state class for the current device run.

    Any state needed for a device to run - workloads, system probes,
    collecting results, etc - uses this class to prevent passing
    excessive amounts of parameters.
    """

    def __init__(self) -> None:
        """Initializes the RunnableData object."""
        self.args: argparse.Namespace | None = None
        self.run_config: RunConfig | None = None
        self.android_device: AndroidDevice | None = None
        self.workload: Workload | None = None
        self.results_all: List[SystemProbeResult] = []

    @property
    def args_not_null(self) -> argparse.Namespace:
        """Returns the parsed command-line arguments, ensuring it's not None."""
        if self.args is None:
            raise AssertionError(
                "The 'RunnableData.args' is None. Check it's being set prior "
                "to its use."
            )
        return self.args

    @property
    def android_device_not_null(self) -> AndroidDevice:
        """Returns the AndroidDevice object, ensuring it's not None."""
        if self.android_device is None:
            raise AssertionError(
                "The 'RunnableData.android_device' is None. Check it's being "
                "set prior to its use."
            )
        return self.android_device

    @property
    def run_config_not_null(self) -> RunConfig:
        """Returns the RunConfig object, ensuring it's not None."""
        if not self.run_config:
            raise AssertionError(
                "The 'RunnableData.run_config' is None. Check it's being set "
                "prior to its use."
            )
        return self.run_config

    @property
    def workload_not_null(self) -> Workload:
        """Returns the current Workload object, ensuring it's not None."""
        if not self.workload:
            raise AssertionError(
                "The 'RunnableData.workload' is None. Check it's being set "
                "prior to its use."
            )
        return self.workload

    @property
    def results_all_not_null(self) -> List[SystemProbeResult]:
        """Returns the list of all system probe results."""
        if not self.results_all:
            raise AssertionError(
                "The 'RunnableData.results_all' is empty. Use `runnable_data."
                "results_all` (omit _not_null) when appending data."
            )
        return self.results_all

    def __repr__(self):
        """Returns a string representation of the RunnableData object."""
        indented_device_str = str(self.android_device).replace('\n', '\n\t')
        return (
            f"RunnableData(\n"
            f"\targs={self.args},\n"
            f"\trun_config={self.run_config!r},\n"
            f"\tandroid_device={indented_device_str},\n"
            f"\tworkload={self.workload!r},\n"
            f"\tresults_all={self.results_all!r}\n)"
        )
