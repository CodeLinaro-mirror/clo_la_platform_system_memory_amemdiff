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
from unittest.mock import MagicMock, patch
from runnables.prompt_device_serial.runnable_prompt_device_serial import RunnablePromptDeviceSerial
from runnables.runnable_data import RunnableData
from android_device import AndroidDevice
from adb import AdbError


class RunnablePromptDeviceSerialTest(unittest.TestCase):
    @patch("runnables.prompt_device_serial.runnable_prompt_device_serial.Adb")
    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial"
        ".prompt_for_device_serial"
    )
    def test_process_device_already_connected(self, mock_prompt, mock_adb):
        """Tests that the runnable works when a device is already connected."""
        runnable = RunnablePromptDeviceSerial()
        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(serial="12345")
        mock_adb_instance = mock_adb.return_value
        mock_adb_instance.get_state.return_value = "device"

        runnable.process(runnable_data)

        mock_adb.assert_called_once_with("12345")
        mock_adb_instance.get_state.assert_called_once()
        mock_adb_instance.root.assert_called_once()
        mock_prompt.assert_not_called()

    @patch("runnables.prompt_device_serial.runnable_prompt_device_serial.Adb")
    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial"
        ".prompt_for_device_serial"
    )
    def test_process_device_not_initially_connected(
        self, mock_prompt, mock_adb
    ):
        """Test serial prompt when no device is connected."""
        runnable = RunnablePromptDeviceSerial()
        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(serial=None)
        mock_prompt.return_value = "54321"
        mock_adb_instance = mock_adb.return_value
        mock_adb_instance.get_state.side_effect = ["offline", "device"]
        mock_adb_instance.root.return_value = None

        runnable.process(runnable_data)

        self.assertEqual(mock_prompt.call_count, 2)
        self.assertEqual(mock_adb.call_count, 1)
        self.assertEqual(mock_adb_instance.get_state.call_count, 2)
        mock_adb_instance.root.assert_called_once()

    @patch("runnables.prompt_device_serial.runnable_prompt_device_serial.Adb")
    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial"
        ".prompt_for_device_serial"
    )
    def test_process_adb_error(self, mock_prompt, mock_adb):
        """Tests that the runnable can handle an AdbError."""
        runnable = RunnablePromptDeviceSerial()
        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(serial="12345")
        mock_adb_instance = mock_adb.return_value
        mock_adb_instance.get_state.side_effect = [
            AdbError("some error"), "device"]
        mock_prompt.return_value = "54321"

        runnable.process(runnable_data)

        mock_adb.assert_called_once_with("12345")
        self.assertEqual(mock_adb_instance.get_state.call_count, 2)
        mock_adb_instance.root.assert_called_once()
        mock_prompt.assert_called_once()


if __name__ == '__main__':
    unittest.main()
