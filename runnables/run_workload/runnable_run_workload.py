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
from time import sleep
from runnables.runnable import Runnable
from runnables.runnable_data import RunnableData


class RunnableRunWorkload(Runnable):
    """Runnable to execute workloads on the device."""

    def process(self, runnable_data: RunnableData):
        """Sequentially run each workload on the device."""
        runnable_data.workload_not_null.run_workload(runnable_data)

    def post_process(self, runnable_data: RunnableData):
        """Close the workload when done."""
        runnable_data.workload_not_null.stop_and_close_workload(
            runnable_data)
        sleep(0.75)
