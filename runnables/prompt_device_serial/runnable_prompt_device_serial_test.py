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
import sqlite3
import logging
import threading
from unittest.mock import patch, MagicMock, call
from runnables.prompt_device_serial.runnable_prompt_device_serial import process
from runnables.runnable_data import RunnableData
from android_device import AndroidDevice
from adb import AdbError


class RunnablePromptDeviceSerialTest(unittest.TestCase):
    def setUp(self):
        self.db_lock = threading.Lock()
        self.db_connection = sqlite3.connect(":memory:")
        self.progress_updater = MagicMock()
        self.logger = MagicMock()
        # Suppress error logs to stderr during tests as it confuses TradeFed
        logging.getLogger("amemdiff").setLevel(logging.CRITICAL)

    def tearDown(self):
        self.db_connection.close()

    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial"
        ".prompt_for_device_serial"
    )
    def test_process_device_already_connected(self, mock_prompt):
        """Tests that the runnable works when a device is already connected."""
        mock_adb = MagicMock()
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="16384\n"), # PAGESIZE
            MagicMock(stdout="test_fingerprint\n"), # fingerprint
        ]
        mock_adb.get_state.return_value = "device"

        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.db_connection,
            serial="12345",
            device_name="test_device",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        process(runnable_data)

        mock_adb.get_state.assert_called_once_with(runnable_data.android_device)
        mock_adb.root.assert_called_once_with(runnable_data.android_device)
        mock_prompt.assert_not_called()

    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial"
        ".prompt_for_device_serial"
    )
    def test_process_device_not_initially_connected(
        self, mock_prompt
    ):
        """Test serial prompt when no device is connected."""
        mock_adb = MagicMock()
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="16384\n"), # PAGESIZE 1
            MagicMock(stdout="test_fingerprint\n"), # fingerprint 1
            MagicMock(stdout="16384\n"), # PAGESIZE 2
            MagicMock(stdout="test_fingerprint\n"), # fingerprint 2
        ]
        mock_adb.get_state.side_effect = ["offline", "device"]
        mock_prompt.return_value = "54321"

        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.db_connection,
            serial=None,
            device_name="test_device",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        process(runnable_data)

        self.assertEqual(mock_prompt.call_count, 2)
        mock_prompt.assert_has_calls([
            call(runnable_data.android_device),
            call(runnable_data.android_device),
        ])
        self.assertEqual(mock_adb.get_state.call_count, 2)
        mock_adb.root.assert_called_once_with(runnable_data.android_device)

    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial"
        ".prompt_for_device_serial"
    )
    def test_process_adb_error(self, mock_prompt):
        """Tests that the runnable can handle an AdbError."""
        mock_adb = MagicMock()
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="16384\n"), # PAGESIZE 1
            MagicMock(stdout="test_fingerprint\n"), # fingerprint 1
            MagicMock(stdout="16384\n"), # PAGESIZE 2
            MagicMock(stdout="test_fingerprint\n"), # fingerprint 2
        ]
        mock_adb.get_state.side_effect = [
            AdbError("some error"), "device"]
        mock_prompt.return_value = "54321"

        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.db_connection,
            serial="12345",
            device_name="test_device",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        process(runnable_data)

        self.assertEqual(mock_adb.get_state.call_count, 2)
        mock_adb.root.assert_called_once_with(runnable_data.android_device)
        mock_prompt.assert_called_once_with(runnable_data.android_device)


if __name__ == '__main__':
    unittest.main()
