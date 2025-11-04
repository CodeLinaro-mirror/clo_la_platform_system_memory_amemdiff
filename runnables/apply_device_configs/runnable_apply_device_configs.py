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
from adb import set_serial
from runnables.runnable import Runnable
from runnables.runnable_data import RunnableData


class RunnableApplyDeviceConfigs(Runnable):
    """Runnable to enable/disable configs to improve system stability."""

    def process(self, runnable_data: RunnableData):
        """Apply all specified device configs."""
        for device_config in runnable_data.run_config_not_null.device_configs:
            device_config.apply(runnable_data)
            # The device address might have changed, so we get it again.
            set_serial(runnable_data)

    # pylint: disable=missing-function-docstring
    def post_process(self, runnable_data: RunnableData):
        pass
