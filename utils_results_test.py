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

from utils_results import _calculate_aggregate_diffs
from runnables.run_system_probe.system_probe_interface import (
    SystemProbeResult, ProbeResultConfig)


class MockAndroidDevice:
    def __init__(self, device_name):
        self.device_name = device_name


class MockSystemProbeResult(SystemProbeResult):
    def __init__(self, android_device, probe_result_config, data):
        super().__init__(android_device, probe_result_config, data)

    def get_csv_data(self) -> str:
        return ""


class CalculateAggregateDiffsTest(unittest.TestCase):
    def test__calculate_aggregate_diffs(self):
        # Create mock devices
        device_1 = MockAndroidDevice("device_1")
        device_2 = MockAndroidDevice("device_2")

        # Create mock probe results
        probe_config_1 = ProbeResultConfig(
            system_probe_name="probe_1",
            workload_used="workload_1",
            is_aggregate=True)
        probe_config_2 = ProbeResultConfig(
            system_probe_name="probe_1",
            workload_used="workload_1",
            is_aggregate=True)

        data_1 = {"metric_1": 10, "metric_2": 20}
        data_2 = {"metric_1": 5, "metric_2": 15}

        result_1 = MockSystemProbeResult(device_1, probe_config_1, data_1)
        result_2 = MockSystemProbeResult(device_2, probe_config_2, data_2)

        device_aggregates_dict = {
            "device_1": {"probe_1": result_1},
            "device_2": {"probe_1": result_2},
        }

        diff_results = _calculate_aggregate_diffs(device_aggregates_dict)

        # Check that there are two diff results
        # (device_1 - device_2 and device_2 - device_1).
        self.assertEqual(len(diff_results), 2)

        # Check the first diff result (device_1 - device_2)
        diff_result_1 = diff_results[0]
        self.assertEqual(diff_result_1.android_device.device_name, "device_1")
        self.assertEqual(
            diff_result_1.probe_result_config.system_probe_name, "probe_1_diff")
        self.assertEqual(diff_result_1.data["metric_1"], 5)
        self.assertEqual(diff_result_1.data["metric_2"], 5)

        # Check the second diff result (device_2 - device_1)
        diff_result_2 = diff_results[1]
        self.assertEqual(diff_result_2.android_device.device_name, "device_2")
        self.assertEqual(
            diff_result_2.probe_result_config.system_probe_name, "probe_1_diff")
        self.assertEqual(diff_result_2.data["metric_1"], -5)
        self.assertEqual(diff_result_2.data["metric_2"], -5)


if __name__ == "__main__":
    unittest.main()
