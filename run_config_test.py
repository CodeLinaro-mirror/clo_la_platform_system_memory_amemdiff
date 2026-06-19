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
import argparse
import unittest
from unittest.mock import MagicMock, patch

import run_config
from runnables.run_workload.workloads.steady_state_workload import (
    SteadyStateWorkload)


class RunConfigTest(unittest.TestCase):
    """Unit tests for run_config."""

    @patch('run_config.sqlite3.connect')
    @patch('run_config.Adb')
    def test_get_run_config_defaults(
        self,
        _mock_adb,
        mock_sqlite_connect,
    ):
        args = argparse.Namespace(
            runs_per_workload=1,
            num_reboots=3,
            skip_device_configs=False,
            device_configs=[],
            system_probes=[],
            workloads=[],
            database_file_path="",
            showmap_process_name="",
        )

        mock_sqlite_connect.return_value = MagicMock(
            connection_name="test connection")
        mock_device_config = MagicMock()
        mock_system_probe = MagicMock()

        # For defaults, all available items are chosen.
        with patch(
            'run_config.AVAILABLE_DEVICE_CONFIGS',
            {'MockDeviceConfig': mock_device_config}
        ), \
        patch(
            'run_config.AVAILABLE_SYSTEM_PROBES',
            {'MockSystemProbe': mock_system_probe}
        ):

            config = run_config.get_run_config_unlocked(args)

            self.assertEqual(config.runs_per_workload, 1)
            self.assertEqual(len(config.device_configs), 1)
            self.assertIsInstance(config.device_configs[0], MagicMock)
            self.assertEqual(len(config.system_probes), 1)
            self.assertIsInstance(config.system_probes[0], MagicMock)
            self.assertEqual(len(config.workloads), 1)
            self.assertIsInstance(config.workloads[0], SteadyStateWorkload)
            self.assertEqual(config.cli_flags, args)
            self.assertIsInstance(config.database_connection, MagicMock)
            self.assertEqual(
                config.database_connection.connection_name, "test connection")

    @patch('run_config.Adb')
    def test_get_run_config_custom_args(self, _mock_adb):
        args = argparse.Namespace(
            runs_per_workload=5,
            num_reboots=3,
            skip_device_configs=False,
            device_configs=['MyDeviceConfig'],
            system_probes=['MySystemProbe'],
            workloads=['MyWorkload', 'SteadyStateWorkload'],
            database_file_path="",
            showmap_process_name="",
        )

        mock_device_config = MagicMock()
        mock_system_probe = MagicMock()
        mock_workload = MagicMock()

        with patch(
            'run_config.AVAILABLE_DEVICE_CONFIGS',
            {'MyDeviceConfig': mock_device_config}
        ), \
        patch(
            'run_config.AVAILABLE_SYSTEM_PROBES',
            {'MySystemProbe': mock_system_probe}
        ), \
        patch(
            'run_config.AVAILABLE_WORKLOADS',
            {
                'MyWorkload': mock_workload,
                'SteadyStateWorkload': SteadyStateWorkload
            }
        ):

            config = run_config.get_run_config_unlocked(args)

            self.assertEqual(config.runs_per_workload, 5)
            self.assertEqual(len(config.device_configs), 1)
            self.assertIsInstance(config.device_configs[0], MagicMock)
            self.assertEqual(len(config.system_probes), 1)
            self.assertIsInstance(config.system_probes[0], MagicMock)
            self.assertEqual(len(config.workloads), 2)
            # Check reordering of steady state workload
            self.assertIsInstance(config.workloads[0], SteadyStateWorkload)
            self.assertIsInstance(config.workloads[1], MagicMock)
            self.assertEqual(config.cli_flags, args)

    @patch('run_config.Adb')
    def test_get_run_config_skip_device_configs(self, _mock_adb):

        args = argparse.Namespace(
            runs_per_workload=1,
            num_reboots=3,
            skip_device_configs=True,
            device_configs=['MyDeviceConfig'], # This should be ignored
            system_probes=[],
            workloads=[],
            database_file_path="",
            showmap_process_name="",
        )

        mock_device_config = MagicMock()
        with patch(
            'run_config.AVAILABLE_DEVICE_CONFIGS',
            {'MockDeviceConfig': mock_device_config}
        ):
            config = run_config.get_run_config_unlocked(args)
            self.assertEqual(len(config.device_configs), 0)

if __name__ == '__main__':
    unittest.main()
