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
import threading
from unittest.mock import MagicMock

from runnables.run_workload.workloads.steady_state_workload import (
    SteadyStateWorkload)
from runnables.runnable_data import RunnableData
from android_device import AndroidDevice

class SteadyStateWorkloadTest(unittest.TestCase):
    def setUp(self):
        self.workload = SteadyStateWorkload()
        self.db_lock = threading.Lock()
        self.mock_db_connection = unittest.mock.MagicMock()
        self.progress_updater = MagicMock()
        self.logger = MagicMock()

    def test_creates_new_process(self):
        self.assertFalse(self.workload.creates_new_process())

    def test_run_workload(self):
        """Tests that the workload runs the correct adb commands."""
        mock_adb = MagicMock()
        # Mock responses for AndroidDevice init
        mock_adb.adb_command.side_effect = [
            # PAGESIZE
            MagicMock(stdout="16384\n"),
            # fingerprint
            MagicMock(stdout="test_fingerprint\n"),
            # workload commands
            MagicMock(), MagicMock(), MagicMock(), MagicMock()
        ]

        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.mock_db_connection,
            serial="test_serial",
            device_name="test_device",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        # pylint: disable=protected-access
        self.workload._run_workload(runnable_data)

        # 2 for init + 4 for workload = 6
        self.assertEqual(mock_adb.adb_command.call_count, 6)
        mock_adb.adb_command.assert_any_call(
            ["shell", "am", "force-stop", "all"],
            device=runnable_data.android_device,
        )
        mock_adb.adb_command.assert_any_call(
            ["shell", "am", "force-stop", "current"],
            device=runnable_data.android_device,
        )
        mock_adb.adb_command.assert_any_call(
            ["shell", "am", "kill", "all"],
            device=runnable_data.android_device,
        )
        mock_adb.adb_command.assert_any_call(
            ["shell", "am", "clear-recent-apps"],
            device=runnable_data.android_device,
        )

    def test_stop_and_close_workload(self):
        """Tests that stopping the workload runs the correct adb commands."""
        mock_adb = MagicMock()
        # Mock responses for AndroidDevice init
        mock_adb.adb_command.side_effect = [
            # PAGESIZE
            MagicMock(stdout="16384\n"),
            # fingerprint
            MagicMock(stdout="test_fingerprint\n"),
            # workload commands
            MagicMock(), MagicMock(), MagicMock(), MagicMock()
        ]

        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.mock_db_connection,
            serial="test_serial",
            device_name="test_device",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        self.workload.stop_and_close_workload(runnable_data)

        # 2 for init + 4 for workload = 6
        self.assertEqual(mock_adb.adb_command.call_count, 6)
        mock_adb.adb_command.assert_any_call(
            ["shell", "am", "force-stop", "all"],
            device=runnable_data.android_device,
        )
        mock_adb.adb_command.assert_any_call(
            ["shell", "am", "force-stop", "current"],
            device=runnable_data.android_device,
        )
        mock_adb.adb_command.assert_any_call(
            ["shell", "am", "kill", "all"],
            device=runnable_data.android_device,
        )
        mock_adb.adb_command.assert_any_call(
            ["shell", "am", "clear-recent-apps"],
            device=runnable_data.android_device,
        )

if __name__ == '__main__':
    unittest.main()
