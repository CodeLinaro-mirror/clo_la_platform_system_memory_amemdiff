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
from abc import ABC, abstractmethod
from runnables.runnable_data import RunnableData


class Runnable(ABC):
    """Abstract class containing atomic device interaction.

    Each runnable performs a specific task - opening an app,
    rebooting the device, extracting /proc/meminfo data,
    aggregating memory data, etc. Each runnable uses
    RunnableData as it's input/output to prevent long
    parameter lists or tightly coupled data dependencies
    between each runnable.
    """

    @abstractmethod
    def process(self, runnable_data: RunnableData):
        """Executes the main logic of the runnable's work."""

    @abstractmethod
    def post_process(self, runnable_data: RunnableData):
        """Performs any necessary clean up work."""
