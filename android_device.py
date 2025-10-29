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

import time
from typing import List, Optional

# pylint: disable=line-too-long
from adb import Adb, AdbError
from run_config import RunConfig
from runnables.apply_device_configs.runnable_apply_device_configs import (
    RunnableApplyDeviceConfigs,
)
from runnables.calculate_result_data_across_runs.runnable_calculate_result_data_across_runs import (
    RunnableCalculateResultDataAcrossRuns,
)
from runnables.prompt_device_serial.runnable_prompt_device_serial import (
    RunnablePromptDeviceSerial,
)
from runnables.run_system_probe.runnable_run_system_probe import (
    RunnableRunSystemProbe,
)
from runnables.run_system_probe.system_probe_interface import SystemProbeResult
from runnables.run_workload.runnable_run_workload import RunnableRunWorkload
from utils_terminal import TerminalPrintColors
# pylint: enable=line-too-long


class AndroidDevice:
    """A connected android device and its interactions."""

    def __init__(
        self,
        description: str = "",
        device_name: str = "",
        serial: str = "",
    ) -> None:
        """Initializes the AndroidDevice object."""
        self.description = description
        self.device_name = device_name
        self._serial = ""
        self._environ_prepared = False
        self.page_size: int = 0
        self.build_fingerprint = ""
        self._adb: Optional[Adb] = None
        self.serial = serial

    @property
    def serial(self) -> str:
        """The serial of the android device."""
        return self._serial

    @serial.setter
    def serial(self, serial: str):
        self._serial = serial
        if self._serial:
            self._adb = Adb(self._serial)
            self._set_page_size()
            self._set_build_fingerprint()

    def _set_page_size(self) -> None:
        if not self._adb:
            return
        try:
            result = self._adb.adb_command(["shell", "getconf", "PAGESIZE"])
            self.page_size = int(result.stdout)
        except (AdbError, ValueError):
            self.page_size = 0

    def _set_build_fingerprint(self) -> None:
        if not self._adb:
            return
        try:
            result = self._adb.adb_command(
                ["shell", "getprop", "ro.build.fingerprint"])
            self.build_fingerprint = result.stdout.strip()
        except AdbError:
            self.build_fingerprint = ""

    def __str__(self) -> str:
        return (
            "AndroidDevice(\n"
            f"\tdescription='{self.description}',\n"
            f"\tdevice_name={self.device_name},\n"
            f"\tserial='{self.serial}',\n"
            f"\tpage_size={self.page_size}, \n"
            f"\tbuild_fingerprint={self.build_fingerprint}, \n"
            f")"
        )

    def reboot(self) -> None:
        """Reboots the device"""
        if not self._adb:
            raise AdbError("Cannot reboot device, ADB not initialized.")
        print("Rebooting device and waiting 5 minutes...")
        self._adb.adb_command(["reboot"], check=False)

    def get_results(self, run_config: RunConfig) -> List[SystemProbeResult]:
        """Runs specified workloads, system probes to generate results."""
        from runnables.runnable_data import RunnableData  # pylint: disable=import-outside-toplevel
        runnable_data = RunnableData()
        runnable_data.android_device = self
        runnable_data.run_config = run_config
        RunnablePromptDeviceSerial().process(runnable_data)
        RunnableApplyDeviceConfigs().process(runnable_data)

        # Circular reference errors caused by pylint's static analyzer.
        # pylint: disable=no-member
        print(
            TerminalPrintColors.BOLD,
            TerminalPrintColors.MAGENTA,
            f"\n\n├────────── Starting Analysis for device "
            f"{runnable_data.android_device_not_null.device_name} "
            f"({runnable_data.android_device_not_null.serial}) "
            f"(page size: {runnable_data.android_device_not_null.page_size:,}) "
            "─────────┤",
            TerminalPrintColors.RESET,
        )
        # pylint: enable=no-member

        for reboot_run in range(
            runnable_data.run_config_not_null.num_reboots
        ):
            self.reboot()
            time.sleep(300)

            # After reboot, adb needs to be set to root again.
            if not self._adb:
                self._adb = Adb(self.serial)

            while True:
                try:
                    print("Running adb as root after reboot...")
                    self._adb.root()
                    break
                except AdbError as e:
                    print(f"Failed to set root after reboot: {e}")
                    input(
                        "Please check device connection and "
                        "press Enter to retry..."
                    )

            print(
                f"  ├─ Reboot run #{reboot_run+1} of "
                f"{runnable_data.run_config_not_null.num_reboots}"
            )
            for workload in runnable_data.run_config_not_null.workloads:
                for _ in range(
                    runnable_data.run_config_not_null.runs_per_workload
                ):
                    runnable_data.workload = workload

                    system_probes_print_string = ",".join(
                        [
                            p.name for p in
                            runnable_data.run_config_not_null.system_probes
                        ]
                    )
                    print(
                        f"    └── [{system_probes_print_string}] + ",
                        f"{runnable_data.workload_not_null.name}",
                    )

                    # Run workload.
                    RunnableRunWorkload().process(runnable_data)

                    # Run system probes.
                    RunnableRunSystemProbe().process(runnable_data)

                    # Post process (typically just close the app).
                    RunnableRunWorkload().post_process(runnable_data)

                # end for _
            # end for workload

        RunnableCalculateResultDataAcrossRuns().process(runnable_data)

        return runnable_data.results_all
