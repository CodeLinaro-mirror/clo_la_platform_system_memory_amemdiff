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
import unittest
from unittest import mock

from android_device import AndroidDevice
from run_config import RunConfig
from runnables.apply_device_configs.device_configs import DeviceConfig
from runnables.apply_device_configs.runnable_apply_device_configs import (
    RunnableApplyDeviceConfigs,
)
from runnables.runnable_data import RunnableData


class RunnableApplyDeviceConfigsTest(unittest.TestCase):

    def test_process_applies_configs_and_sets_serial(self):
        # Mock AndroidDevice
        mock_android_device = mock.Mock(spec=AndroidDevice)
        mock_android_device.serial = "test_serial"

        # Mock RunConfig
        mock_run_config = mock.Mock(spec=RunConfig)

        # Mock DeviceConfig
        mock_device_config = mock.Mock(spec=DeviceConfig)
        mock_device_config.apply = mock.Mock()
        mock_run_config.device_configs = [mock_device_config]

        # Mock RunnableData
        runnable_data = RunnableData()
        runnable_data.android_device = mock_android_device
        runnable_data.run_config = mock_run_config
        runnable_data.run_number = 0
        runnable_data.run_id = "test_run_id"
        runnable_data.results_dir = "/tmp"

        # Create an instance of the runnable
        runnable = RunnableApplyDeviceConfigs()

        # Mock adb.set_serial where it's used in the runnable
        with mock.patch(
            "runnables.apply_device_configs."
            "runnable_apply_device_configs."
            "set_serial"
        ) as mock_set_serial:
            # Call the process method
            runnable.process(runnable_data)

            # Assert that apply was called on the device config
            mock_device_config.apply.assert_called_once_with(runnable_data)

            # Assert that set_serial was called
            mock_set_serial.assert_called_once_with(runnable_data)


if __name__ == "__main__":
    unittest.main()
