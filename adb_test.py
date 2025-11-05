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
from unittest.mock import patch, MagicMock
from adb import (
    _get_android_devices_with_pagesize, prompt_for_serial, set_serial, adb)
from runnables.runnable_data import RunnableData
from android_device import AndroidDevice

class AdbTest(unittest.TestCase):

    def setUp(self):
        """Reset the state of the global adb instance before each test."""
        adb.adb_path_str = ""
        adb.fastboot_path_str = ""

    @patch('subprocess.run')
    def test_get_adb_path_found_in_path(self, mock_subprocess_run):
        mock_subprocess_run.return_value = MagicMock(returncode=0)

        path = adb.get_adb_path()

        self.assertEqual(path, 'adb')
        mock_subprocess_run.assert_called_once_with(
            ['which', 'adb'], capture_output=True, text=True, check=True
        )

    @patch('subprocess.run', side_effect=FileNotFoundError)
    @patch('builtins.input', return_value='/custom/path/to/adb')
    @patch('os.path.isfile', return_value=True)
    @patch('os.access', return_value=True)
    def test_get_adb_path_prompt_for_path(
        self,
        _mock_access,
        _mock_isfile,
        _mock_input,
        _mock_subprocess_run,
    ):
        path = adb.get_adb_path()

        self.assertEqual(path, '/custom/path/to/adb')

    @patch('adb.set_serial')
    @patch('subprocess.run')
    def test_set_adb_as_root_success(
        self,
        mock_subprocess_run,
        mock_set_serial,
    ):
        runnable_data = RunnableData()
        mock_subprocess_run.side_effect = [
            MagicMock(returncode=0),                # which adb
            MagicMock(returncode=0, stdout='16384'),# getconf PAGESIZE
            MagicMock(returncode=0, stdout=''),     # adb root
            MagicMock(returncode=0, stdout='device')# get-state
        ]
        runnable_data.android_device = AndroidDevice(serial='test_serial')

        result = adb.set_adb_as_root(runnable_data)

        self.assertTrue(result)
        mock_set_serial.assert_called_once_with(runnable_data)

    @patch('subprocess.run')
    def test_get_android_devices_with_pagesize(self, mock_subprocess_run):
        mock_subprocess_run.side_effect = [
            MagicMock(returncode=0), # which adb
            MagicMock(
                returncode=0,
                stdout='List of devices attached\n'
                       'emulator-5554\tdevice\n'
                       'emulator-5556\tdevice\n'
            ),
            MagicMock(returncode=0, stdout='4096\n'),
            MagicMock(returncode=0, stdout='16384\n')
        ]

        devices = _get_android_devices_with_pagesize()

        expected_devices = {
            'emulator-5554': {'page_size': '4096'},
            'emulator-5556': {'page_size': '16384'}
        }
        self.assertEqual(devices, expected_devices)

    @patch(
        'adb._get_android_devices_with_pagesize',
        return_value={'emulator-5554': {'page_size': '4096'}}
    )
    @patch('builtins.input', return_value='1')
    def test_prompt_for_serial(self, _mock_input, _mock_get_devices):
        serial = prompt_for_serial()
        self.assertEqual(serial, 'emulator-5554')

    @patch('subprocess.run')
    def test_set_serial_existing_device_online(self, mock_subprocess_run):
        runnable_data = RunnableData()
        mock_subprocess_run.side_effect = [
            MagicMock(returncode=0),           # which adb
            MagicMock(
                returncode=0, stdout='16384'), # getconf PAGESIZE
            MagicMock(
                returncode=0,
                stdout='some.build.12345'),    # getprop ro.build.fingerprint
            MagicMock(
                returncode=0, stdout='device') # get-state
        ]
        # Calls `which adb` and `getconf PAGESIZE`
        runnable_data.android_device = AndroidDevice(serial='test_serial')

        # Calls `get-state`
        set_serial(runnable_data)

        self.assertEqual(runnable_data.android_device.serial, 'test_serial')

    @patch('subprocess.run')
    @patch('adb.prompt_for_serial', return_value='new_serial')
    def test_set_serial_existing_device_offline(
        self,
        mock_prompt,
        mock_subprocess_run,
    ):
        runnable_data = RunnableData()
        mock_subprocess_run.side_effect = [
            MagicMock(returncode=0),            # which adb
            MagicMock(
                returncode=0, stdout='16384'),  # getconf PAGESIZE
            MagicMock(
                returncode=0,
                stdout='some.build.12345'),     # getprop ro.build.fingerprint
            MagicMock(
                returncode=1,
                stderr='device not found'),     # get-state fails
            MagicMock(returncode=0),            # which adb for new serial
            MagicMock(
                returncode=0, stdout='4096'),   # getconf PAGESIZE
        ]
        runnable_data.android_device = AndroidDevice(serial='test_serial')

        set_serial(runnable_data)

        self.assertEqual(runnable_data.android_device.serial, 'new_serial')
        mock_prompt.assert_called_once()

if __name__ == '__main__':
    unittest.main()
