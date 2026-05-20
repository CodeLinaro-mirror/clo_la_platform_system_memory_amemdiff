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

from abc import ABC, abstractmethod

from adb import Adb, AdbError
from utils.utils_terminal import TerminalPrintColors
# pylint: enable=wrong-import-position

AVAILABLE_DEVICE_CONFIGS = {}

def register_config(config_class):
    """A decorator that registers a DeviceConfig class."""
    AVAILABLE_DEVICE_CONFIGS[config_class.__name__] = config_class
    return config_class

#pylint: disable=too-few-public-methods
class DeviceConfig(ABC):
    """Interface for device configurations."""

    def __init__(self, name: str, description: str, speed: str) -> None:
        """Initializes the DeviceConfig object."""
        self.name = name
        self.description = description
        self.speed = speed

    @abstractmethod
    def apply(self, runnable_data: RunnableData) -> None:
        """Applies the configuration to the device."""


#pylint: disable=too-few-public-methods
@register_config
class StayAwakeEnabled(DeviceConfig):
    """Developer option: stay awake."""

    def __init__(self) -> None:
        super().__init__(
            name="StayAwakeEnabled",
            description="Developer option: stay awake when charging.",
            speed="0 seconds",
        )

    def apply(self, runnable_data: RunnableData) -> None:
        print(
            f"{TerminalPrintColors.BLUE}"
            f"Applying device config: {self.name} - {self.description}"
            f"{TerminalPrintColors.RESET}"
        )
        adb = Adb(runnable_data.android_device_not_null.serial)
        adb.adb_command(
            [
                "shell",
                "settings",
                "put",
                "global",
                "stay_on_while_plugged_in",
                "3",
            ]
        )


#pylint: disable=too-few-public-methods
@register_config
class BackgroundProcessLimit1(DeviceConfig):
    """Developer option: background process limit."""

    def __init__(self) -> None:
        super().__init__(
            name="BackgroundProcessLimit1",
            description="Developer option: background process limit set to 1.",
            speed="0 seconds",
        )

    def apply(self, runnable_data: RunnableData) -> None:
        print(
            f"{TerminalPrintColors.BLUE}"
            f"Applying device config: {self.name} - {self.description}"
            f"{TerminalPrintColors.RESET}"
        )
        adb = Adb(runnable_data.android_device_not_null.serial)
        adb.adb_command(
            [
                "shell",
                "settings",
                "put",
                "global",
                "background_process_limit",
                "1",
            ]
        )


#pylint: disable=too-few-public-methods
@register_config
class DisableUart(DeviceConfig):
    """Disables UART on the device."""

    def __init__(self):
        super().__init__(
            name="DisableUart",
            description="Disables UART on the device.",
            speed="3 minutes",
        )

    def apply(self, runnable_data: RunnableData) -> None:
        print(
            f"{TerminalPrintColors.BLUE}"
            f"Applying device config: {self.name} - {self.description}"
            f"{TerminalPrintColors.RESET}"
        )
        serial = runnable_data.android_device_not_null.serial
        adb = Adb(serial)

        # Step 1: Reboot the device into bootloader mode.
        print("Attempting to reboot device into bootloader...")
        adb.adb_command(["reboot", "bootloader"])

        # Step 2: Wait for the device to appear in fastboot mode.
        print("Waiting for device to enter fastboot mode...")
        timeout_seconds = 60
        start_time = time.time()
        fastboot_serial = None
        time.sleep(2)

        while time.time() - start_time < timeout_seconds:
            try:
                fastboot_devices_result = adb.fastboot_command(["devices"])
                if fastboot_devices_result.stdout:
                    print(
                        "Device found in fastboot mode:"
                        f" {fastboot_devices_result.stdout}"
                    )
                    output_parts = fastboot_devices_result.stdout.split()
                    if output_parts:
                        fastboot_serial = output_parts[0].strip()
                        break
            except AdbError:
                pass  # Ignore errors while polling
            time.sleep(2)  # Wait 2 seconds before polling again.

        if not fastboot_serial:
            print("Timeout: Device did not appear in fastboot mode.")
            return

        # Step 3: Disable UART once the device is confirmed to be in fastboot.
        print("Attempting to disable UART...")
        adb.fastboot_command(
            ["-s", fastboot_serial, "oem", "uart", "disable"]
        )
        time.sleep(3)

        # Optional: Reboot back to the system.
        print("Process complete. Rebooting device to system...")
        adb.fastboot_command(["-s", fastboot_serial, "reboot"])

        # Step 4: Wait for the device to return.
        adb.wait_for_device_with_serial()

        # Dismiss the lock screen.
        time.sleep(10)
        adb.adb_command(["shell", "wm", "dismiss-keyguard"])
        print("Reboot complete.")
        time.sleep(2)


#pylint: disable=too-few-public-methods
@register_config
class DisableMendelExperiments(DeviceConfig):
    """Disables Mendel experiments on the device."""

    def __init__(self) -> None:
        super().__init__(
            name="DisableMendelExperiments",
            description="Disables mendel experiments on the device.",
            speed="0 seconds",
        )

    def apply(self, runnable_data: RunnableData) -> None:
        print(
            f"{TerminalPrintColors.BLUE}"
            f"Applying device config: {self.name} - {self.description}"
            f"{TerminalPrintColors.RESET}"
        )
        serial = runnable_data.android_device_not_null.serial
        adb = Adb(serial)

        # Step 1: Disable Mendel experiments.
        adb.adb_command(
            ["shell", "device_config", "set_sync_disabled_for_tests", "none"]
        )

        # Step 2: Reboot the device.
        print("Rebooting device to apply Mendel experiment settings...")
        adb.adb_command(["reboot"])

        # Step 3: Wait for the device to return.
        adb.wait_for_device_with_serial()

        # Dismiss the lock screen.
        time.sleep(10)
        adb.adb_command(["shell", "wm", "dismiss-keyguard"])
        print("Reboot complete.")
        time.sleep(2)


#pylint: disable=too-few-public-methods
@register_config
class DisableGmsCore(DeviceConfig):
    """Disables GMS core on the device."""

    def __init__(self) -> None:
        super().__init__(
            name="DisableGmsCore",
            description="Disables GMS core on the device.",
            speed="0 seconds",
        )

    def apply(self, runnable_data: RunnableData) -> None:
        print(
            f"{TerminalPrintColors.BLUE}"
            f"Applying device config: {self.name} - {self.description}"
            f"{TerminalPrintColors.RESET}"
        )
        adb = Adb(runnable_data.android_device_not_null.serial)
        adb.adb_command(
            [
                "shell",
                "am",
                "broadcast",
                "-a",
                "com.google.gservices.intent.action.GSERVICES_OVERRIDE",
                "-e",
                "finsky.play_services_auto_update_enabled",
                "false",
            ]
        )


#pylint: disable=too-few-public-methods
@register_config
class SkipSetupWizard(DeviceConfig):
    """Skips the setup wizard on the device."""

    def __init__(self) -> None:
        super().__init__(
            name="SkipSetupWizard",
            description="Skips the setup wizard on the device.",
            speed="0 seconds",
        )

    def apply(self, runnable_data: RunnableData) -> None:
        print(
            f"{TerminalPrintColors.BLUE}"
            f"Applying device config: {self.name} - {self.description}"
            f"{TerminalPrintColors.RESET}"
        )
        serial = runnable_data.android_device_not_null.serial
        adb = Adb(serial)

        # Four corner exit requires ADB as root.
        while True:
            try:
                adb.root()
                break
            except AdbError as e:
                print(f"Error setting root: {e}")
                input("Check device and press Enter to retry...")

        adb.adb_command(
            [
                "shell",
                "am",
                "start",
                "-a",
                "com.android.setupwizard.FOUR_CORNER_EXIT",
            ],
            check=False,
        )


#pylint: disable=too-few-public-methods
@register_config
class DisablePersistentLogging(DeviceConfig):
    """Disables persistent logging on the device."""

    def __init__(self) -> None:
        super().__init__(
            name="DisablePersistentLogging",
            description="Disables persistent logging on the device.",
            speed="0 seconds",
        )

    def apply(self, runnable_data: RunnableData) -> None:
        print(
            f"{TerminalPrintColors.BLUE}"
            f"Applying device config: {self.name} - {self.description}"
            f"{TerminalPrintColors.RESET}"
        )
        adb = Adb(runnable_data.android_device_not_null.serial)
        adb.adb_command(["shell", "logpersist.stop"])


#pylint: disable=too-few-public-methods
@register_config
class SetBrightnessTo100(DeviceConfig):
    """Disables automatic brightness and sets screen brightness to 100%."""

    def __init__(self) -> None:
        super().__init__(
            name="SetBrightnessTo100",
            description=(
                "Disables automatic brightness and sets screen brightness to "
                "100%."
            ),
            speed="0 seconds",
        )

    def apply(self, runnable_data: RunnableData) -> None:
        print("Setting screen brightness to 100%.")
        adb = Adb(runnable_data.android_device_not_null.serial)
        adb.adb_command(
            [
                "shell",
                "settings",
                "put",
                "system",
                "screen_brightness_mode",
                "0",
            ]
        )
        adb.adb_command(
            [
                "shell",
                "settings",
                "put",
                "system",
                "screen_brightness",
                "255",
            ]
        )
