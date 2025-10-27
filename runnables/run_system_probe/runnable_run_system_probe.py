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
from runnables.runnable import Runnable
from runnables.runnable_data import RunnableData


class RunnableRunSystemProbe(Runnable):
    """Runnable to run system probes set in the run config."""

    def process(self, runnable_data: RunnableData):
        """Runs all system probes and appends returned results."""
        for system_probe in runnable_data.run_config_not_null.system_probes:

            result = system_probe.run_analysis(
                runnable_data)
            if result is not None:
                runnable_data.result = result
                runnable_data.results_all.append(result)

    # pylint: disable=missing-function-docstring
    def post_process(self, runnable_data: RunnableData):
        pass
