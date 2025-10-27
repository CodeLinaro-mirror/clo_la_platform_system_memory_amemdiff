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


class RunnableCalculateResultDataAcrossRuns(Runnable):
    """Runnable to aggregate results across N runs.

    Each device is typically ran N times to avoid some
    noise. This runnable currently averages each data point
    across those N runs into a single SystemProbeResult.
    """

    def process(self, runnable_data: RunnableData):
        """Average each SystemProbeResult across N runs.

         SystemProbeResult.data is the field containing a data
         dictionary which is then used as the average source.

         Note that this runnable iterates over all SystemProbeResults,
         even if one result is for device A, another result is for
         device B, and a third result has a different SystemProbeType
         implementation.
         """

        aggregate_results = []
        system_probe_classes = {
            type(sp) for sp in runnable_data.results_all_not_null
        }
        for sp_class in system_probe_classes:
            # Filter out other system probe types.
            results = [
                r
                for r
                in runnable_data.results_all_not_null
                if isinstance(r, sp_class)
            ]

            # Filter out existing aggregate results.
            results = [
                r for r in results if not r.probe_result_config.is_aggregate
            ]

            # Filter out results from different devices.
            results = [
                r
                for r
                in results
                if (
                    r.android_device.device_name ==
                    runnable_data.android_device_not_null.device_name
                )
            ]

            if not results:
                continue

            # Use the result's type to call the proper impl.
            aggregate_results.append(
                sp_class.aggregate_across_all_results(
                    results,
                    lambda x: sum(x) / len(x),
                    "mean",
                )
            )

        runnable_data.results_all_not_null.extend(aggregate_results)

    # pylint: disable=missing-function-docstring
    def post_process(self, runnable_data: RunnableData):
        pass
