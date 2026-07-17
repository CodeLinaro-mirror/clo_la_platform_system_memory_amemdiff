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
from runnables.run_system_probe.system_probe_showmap import SystemProbeShowmap
from runnables.run_system_probe.system_probe_proc_meminfo import (
    SystemProbeProcMeminfo)
from runnables.run_system_probe.system_probe_procrank import (
    SystemProbeProcrank)
from runnables.run_system_probe.system_probe_dumpsys_meminfo import (
    SystemProbeDumpsysMeminfo)
from runnables.run_system_probe.system_probe_kernel_bootmem import (
    SystemProbeKernelBootmem)
from runnables.run_system_probe.system_probe_slab import SystemProbeSlab


# A dict of all available system probes that can be used.
AVAILABLE_SYSTEM_PROBES = {
      SystemProbeShowmap.__name__: SystemProbeShowmap,
      SystemProbeProcMeminfo.__name__: SystemProbeProcMeminfo,
      SystemProbeProcrank.__name__: SystemProbeProcrank,
      SystemProbeDumpsysMeminfo.__name__: SystemProbeDumpsysMeminfo,
      SystemProbeKernelBootmem.__name__: SystemProbeKernelBootmem,
      SystemProbeSlab.__name__: SystemProbeSlab,
}
