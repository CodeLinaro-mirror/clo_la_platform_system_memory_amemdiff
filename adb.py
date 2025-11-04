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
from typing import Dict, Any, TYPE_CHECKING

# Type hints are good but cause circular reference errors.
if TYPE_CHECKING:
    from runnables.runnable_data import RunnableData

import os
import subprocess

from utils_terminal import TerminalPrintColors
from utils import run_subprocess_cmd
# pylint: enable=wrong-import-position


class Adb:
    """A class to manage adb and fastboot paths and commands."""

    def __init__(self):
        """Initializes the Adb object."""
        self.adb_path_str = ""
        self.fastboot_path_str = ""

    def set_adb_as_root(
        self,
        runnable_data: RunnableData,
        suppress_stdout = True,
    ) -> bool:
        """Sets the adb connection to run as root.

        Args:
            serial: string of the AVD serial to connect
            to.

        Returns:
            boolean of True if running successfully as root.
            False if the root connection was unsuccessful.
        """
        serial = runnable_data.android_device_not_null.serial
        if not suppress_stdout:
            print("Running `adb root`...")

        # Set ADB connection as root.
        adb_root = subprocess.run(
            [self.get_adb_path(), "-s", serial, "root"],
            encoding="UTF-8",
            capture_output=True,
            check=False,
        )
        set_serial(runnable_data)
        if adb_root.returncode:
            return False

        return (
            "timeout expired" not in adb_root.stdout
            # "not found" not in adb_state.stdout and
            # "device offline" not in adb_state.stdout
        )


    def get_adb_path(self):
        """Provides the absolute fastboot binary path."""
        if self.adb_path_str:
            return self.adb_path_str

        self.adb_path_str = self._get_adb_path()
        return self.adb_path_str


    def _get_adb_path(self) -> str:
        """Checks if adb is available and prompts for a path if not."""
        try:
            subprocess.run(
                ["which", "adb"], capture_output=True, text=True, check=True)
            return "adb"
        except (subprocess.CalledProcessError, FileNotFoundError):
            username = os.environ.get("USER")
            standard_path = (
                f"/usr/local/google/home/{username}/Android/Sdk/platformf-tools"
                "/adb"
            )

            if (
                os.path.isfile(standard_path) and
                os.access(standard_path, os.X_OK)
            ):
                use_standard = input(
                    f"The 'adb' command was not found in your PATH. However, "
                    f"it was found at the standard location '{standard_path}'."
                    "\n\nUse this path? (Y/n): "
                ).lower()
                if use_standard in ["y", "yes", ""]:
                    return standard_path

            while True:
                adb_path = input(
                    "Please provide the full path to your adb binary: "
                )
                if os.path.isfile(adb_path) and os.access(adb_path, os.X_OK):
                    return adb_path

                print(
                    f"\nERROR: The path '{adb_path}' is not a valid executable "
                    "file. Please try again.\n"
                )


    def get_fastboot_path(self):
        """Provides the absolute fastboot binary path."""
        if self.fastboot_path_str:
            return self.fastboot_path_str

        self.fastboot_path_str = self._get_fastboot_path()
        return self.fastboot_path_str


    def _get_fastboot_path(self) -> str:
        """Checks if fastboot is available and prompts for a path if not."""
        try:
            subprocess.run(
                ["which", "fastboot"],
                capture_output=True,
                text=True,
                check=True,
            )
            return "fastboot"
        except (subprocess.CalledProcessError, FileNotFoundError):
            username = os.environ.get("USER")
            standard_path = (
                f"/usr/local/google/home/{username}/Android/Sdk/platform-tools/"
                "fastboot"
            )

            if os.path.isfile(standard_path) and os.access(
                standard_path, os.X_OK
            ):
                use_standard = input(
                    f"{TerminalPrintColors.BOLD}{TerminalPrintColors.GREEN}"
                    "The 'fastboot' command was not found in your PATH. "
                    "However, it was found at the standard location "
                    f"'{standard_path}'.\n\nUse this path? (Y/n): "
                    f"{TerminalPrintColors.RESET}"
                ).lower()
                if use_standard in ["y", "yes", ""]:
                    return standard_path

            while True:
                fastboot_path = input(
                    "Please provide the full path to your fastboot binary: "
                )
                if os.path.isfile(fastboot_path) and os.access(
                    fastboot_path, os.X_OK
                ):
                    return fastboot_path

                print(
                    f"\nERROR: The path '{fastboot_path}' is not a valid"
                    " executable file. Please try again.\n"
                )

adb = Adb()

def _get_android_devices_with_pagesize() -> Dict[str, Any]:
    """Fetches available android devices and their page sizes."""
    result = subprocess.run(
        [adb.get_adb_path(), "devices"],
        capture_output=True,
        text=True,
        check=True,
    )
    lines = result.stdout.strip().split('\n')
    devices = {}
    for line in lines[1:]:
        if "device" in line:
            device_id = line.split('\t')[0]
            try:
                pagesize_result = subprocess.run(
                    [
                        adb.get_adb_path(),
                        "-s",
                        device_id,
                        "shell",
                        "getconf",
                        "PAGESIZE",
                    ],
                    capture_output=True, text=True, check=True
                )
                pagesize = pagesize_result.stdout.strip()
                devices[device_id] = {"page_size": pagesize}
            except (subprocess.CalledProcessError, FileNotFoundError):
                devices[device_id] = {"page_size": "unknown"}
    return devices


def prompt_for_serial() -> str:
    """Prompts the user to select a device and returns the serial."""
    while True:
        serials = _get_android_devices_with_pagesize()
        devices = list(serials.keys())

        title = "Select the serial"
        if not devices:
            title = "No devices found. Please connect a device and refresh."

        print(
            f"{TerminalPrintColors.BOLD}{TerminalPrintColors.GREEN}{title}"
            f"{TerminalPrintColors.RESET}"
        )

        for i, device_id in enumerate(devices):
            pagesize = serials.get(
                device_id, {}).get("page_size", "N/A")
            print(f"    {i + 1}: {device_id} (page size: {pagesize})")

        print("\n    r: Refresh device list")
        print("    q: Quit")

        choice = input("Enter your choice: ").strip().lower()

        if choice == "q":
            raise SystemExit("User cancelled device selection.")

        if choice == "r":
            print("Refreshing device list...")
            continue

        try:
            choice_index = int(choice) - 1
            if 0 <= choice_index < len(devices):
                return devices[choice_index]

            print("Invalid choice. Please try again.\n")
        except ValueError:
            print("Invalid input. Please enter a number, 'r', or 'q'.\n")


def set_serial(runnable_data: RunnableData) -> None:
    """Sets the serial and ensures continuous connection."""
    existing_serial = (
        runnable_data.android_device_not_null.serial)
    if existing_serial:
        # Check if the existing device is still online.
        try:
            get_state_completed_process = run_subprocess_cmd(
                [
                    adb.get_adb_path(),
                    "-s",
                    existing_serial,
                    "get-state",
                ],
                ignore_error_and_return=True,
            )
            if (
                not get_state_completed_process.returncode and
                get_state_completed_process.stdout.strip() == "device"
            ):
                # The device is still valid.
                return
        except (
            subprocess.CalledProcessError,
            subprocess.TimeoutExpired,
            FileNotFoundError):
            # The command failed, meaning the device is likely gone.
            pass

        print(
            f"\nDevice '{existing_serial}' is offline or disconnected. "
            "Switching to ADB as root can cause this. Please double-check "
            "connection, refresh the list, and continue."
        )

    # If we're here, we need to select a device.
    runnable_data.android_device.serial = (
        prompt_for_serial())
