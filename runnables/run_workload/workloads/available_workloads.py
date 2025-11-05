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

"""Provides a dictionary of all available workloads."""

# pylint: disable=line-too-long
from runnables.run_workload.workloads.open_calendar_workload import OpenCalendarWorkload
from runnables.run_workload.workloads.open_chrome_workload import OpenChromeWorkload
from runnables.run_workload.workloads.open_phone_workload import OpenPhoneWorkload
from runnables.run_workload.workloads.open_play_store_workload import OpenPlayStoreWorkload
from runnables.run_workload.workloads.steady_state_workload import SteadyStateWorkload
# pylint: disable=line-too-long


AVAILABLE_WORKLOADS = {
      OpenCalendarWorkload.__name__: OpenCalendarWorkload,
      OpenChromeWorkload.__name__: OpenChromeWorkload,
      OpenPhoneWorkload.__name__: OpenPhoneWorkload,
      OpenPlayStoreWorkload.__name__: OpenPlayStoreWorkload,
      SteadyStateWorkload.__name__: SteadyStateWorkload,
}
