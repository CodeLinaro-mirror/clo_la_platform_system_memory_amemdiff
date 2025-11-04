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
from unittest.mock import patch, MagicMock, call

from android_device import AndroidDevice
from run_config import RunConfig
from adb import adb

class AndroidDeviceTest(unittest.TestCase):

    def setUp(self):
        """Reset the state of the global adb instance before each test."""
        adb.adb_path_str = ""
        adb.fastboot_path_str = ""

    @patch('subprocess.run')
    def test_serial_setter_and_page_size(self, mock_subprocess_run):
        # The constructor will call get_adb_path(), which calls subprocess.run.
        # Then, the serial setter will call it again for getconf.
        mock_subprocess_run.side_effect = [
            MagicMock(returncode=0),                  # which adb
            MagicMock(returncode=0, stdout='16384\n'), # getconf PAGESIZE
            MagicMock(
                returncode=0,
                stdout='test_fingerprint\n',
            ) # getprop ro.build.fingerprint
        ]
        device = AndroidDevice()

        device.serial = 'test_serial'

        self.assertEqual(device.serial, 'test_serial')
        self.assertEqual(device.page_size, 16384)
        self.assertEqual(device.build_fingerprint, 'test_fingerprint')

        expected_calls = [
            call(['which', 'adb'], capture_output=True, text=True, check=True),
            call(
                ['adb', '-s', 'test_serial', 'shell', 'getconf', 'PAGESIZE'],
                capture_output=True,
                text=True,
                check=False,
                encoding='utf-8',
                timeout=30,
            ),
            call(
                [
                    'adb',
                    '-s',
                    'test_serial',
                    'shell',
                    'getprop',
                    'ro.build.fingerprint',
                ],
                capture_output=True,
                text=True,
                check=False,
                encoding='utf-8',
                timeout=30,
            ),
        ]
        mock_subprocess_run.assert_has_calls(expected_calls)


    # pylint: disable=too-many-positional-arguments
    @patch('time.sleep')
    @patch(
        'runnables.prompt_device_serial.runnable_prompt_device_serial.'
        'RunnablePromptDeviceSerial.process')
    @patch(
        'runnables.apply_device_configs.runnable_apply_device_configs.'
        'RunnableApplyDeviceConfigs.process')
    @patch(
        'runnables.run_workload.runnable_run_workload.RunnableRunWorkload.'
        'process')
    @patch(
        'runnables.run_workload.runnable_run_workload.RunnableRunWorkload.'
        'post_process')
    @patch(
        'runnables.run_system_probe.runnable_run_system_probe.'
        'RunnableRunSystemProbe.process')
    @patch(
        'runnables.calculate_result_data_across_runs.runnable_calculate_'
        'result_data_across_runs.RunnableCalculateResultDataAcrossRuns.process')
    @patch('subprocess.run') # Mock subprocess to handle the constructor call
    def test_get_results_workflow(
        self,
        mock_subprocess_run,
        mock_calc_results,
        _mock_run_probe,
        _mock_workload_post,
        _mock_workload_process,
        mock_apply_configs,
        mock_prompt_serial,
        mock_time_sleep,
    ):
        mock_subprocess_run.side_effect = [
            MagicMock(returncode=0, stdout=''),        # which adb
            MagicMock(returncode=0, stdout='16384\n'), # getconf PAGESIZE
            MagicMock(
                returncode=0,
                stdout='some.build.12345',
            ), # getprop ro.build.fingerprint
            MagicMock(returncode=0, stdout=''),        # get-state
            MagicMock(returncode=0, stdout='device'),  # get-state
            MagicMock(returncode=0, stdout=''),        # adb root
            MagicMock(returncode=0, stdout='device'),  # get-state
        ]
        device = AndroidDevice(
            serial='test_serial', device_name="test_device_name")
        run_config = RunConfig(
            workloads=[],
            runs_per_workload=1,
            system_probes=[],
            device_configs=[],
            num_reboots=1,
            cli_flags=MagicMock(),
        )

        results = device.get_results(run_config)

        self.assertIsNotNone(results)
        mock_prompt_serial.assert_called_once()
        mock_apply_configs.assert_called_once()
        mock_calc_results.assert_called_once()
        mock_time_sleep.assert_called_once_with(300)


if __name__ == '__main__':
    unittest.main()
