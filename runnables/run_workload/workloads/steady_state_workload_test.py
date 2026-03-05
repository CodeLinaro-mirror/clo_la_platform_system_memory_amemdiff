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
from unittest.mock import patch

from runnables.run_workload.workloads.steady_state_workload import (
    SteadyStateWorkload)
from runnables.runnable_data import RunnableData
from android_device import AndroidDevice

class SteadyStateWorkloadTest(unittest.TestCase):
    def setUp(self):
        self.workload = SteadyStateWorkload()
        self.mock_db_connection = unittest.mock.MagicMock()

    def test_creates_new_process(self):
        self.assertFalse(self.workload.creates_new_process())

    @patch('runnables.run_workload.workloads.steady_state_workload.Adb')
    def test_run_workload(self, mock_adb):
        """Tests that the workload runs the correct adb commands."""
        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(
            serial="test_serial",
            database_connection=self.mock_db_connection,
        )

        # pylint: disable=protected-access
        self.workload._run_workload(runnable_data)

        mock_adb.assert_called_once_with("test_serial")
        adb_instance = mock_adb.return_value
        self.assertEqual(adb_instance.adb_command.call_count, 4)
        adb_instance.adb_command.assert_any_call(
            ["shell", "am", "force-stop", "all"])
        adb_instance.adb_command.assert_any_call(
            ["shell", "am", "force-stop", "current"])
        adb_instance.adb_command.assert_any_call(
            ["shell", "am", "kill", "all"])
        adb_instance.adb_command.assert_any_call(
            ["shell", "am", "clear-recent-apps"])

    @patch('runnables.run_workload.workloads.steady_state_workload.Adb')
    def test_stop_and_close_workload(self, mock_adb):
        """Tests that stopping the workload runs the correct adb commands."""
        runnable_data = RunnableData()
        runnable_data.android_device = AndroidDevice(
            serial="test_serial",
            database_connection=self.mock_db_connection,
        )

        self.workload.stop_and_close_workload(runnable_data)

        mock_adb.assert_called_once_with("test_serial")
        adb_instance = mock_adb.return_value
        self.assertEqual(adb_instance.adb_command.call_count, 4)
        adb_instance.adb_command.assert_any_call(
            ["shell", "am", "force-stop", "all"])
        adb_instance.adb_command.assert_any_call(
            ["shell", "am", "force-stop", "current"])
        adb_instance.adb_command.assert_any_call(
            ["shell", "am", "kill", "all"])
        adb_instance.adb_command.assert_any_call(
            ["shell", "am", "clear-recent-apps"])

if __name__ == '__main__':
    unittest.main()
