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
from runnables.runnable_data import RunnableData
from adb import prompt_for_device_serial, AdbError


def process(runnable_data: RunnableData):
    """Runnable to ensure a stable connection with the device."""
    device = runnable_data.android_device_not_null
    if not device.serial:
        device.serial = prompt_for_device_serial(device)

    while True:
        try:
            device.update_progress("Checking status of device...")
            state = device.get_state()
            if state == "device":
                device.update_progress("Device connected. Attempting root...")
                device.root()
                device.update_progress("Running as root.")
                break
            raise AdbError(
                f"Device status is '{state}'."
            )
        except AdbError as e:
            device.update_progress("Connection failed. Retrying...")
            device.logger.error(
                "Could not connect to device. Please check the "
                "device connection. Error: %s", e,
            )

        serial = prompt_for_device_serial(device)
        device.serial = serial
