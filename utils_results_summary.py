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
from typing import Any, Dict, List
from collections import defaultdict

from runnables.run_system_probe.system_probe_interface import (
    SystemProbeResult,
)
from utils import make_and_write_file


OUTPUT_PROCESSES_TO_DISPLAY = 7
OUTPUT_MAX_PROCESS_NAME_LENGTH = 30
OUTPUT_NAME_WIDTH = 40
OUTPUT_VALUE_WIDTH = 15
OUTPUT_PERCENTAGE_WIDTH = 8


def _get_device_aggregates(
    results: List[SystemProbeResult],
) -> Dict[int, Any]:
    """Restructures result data into a per-device, per-system-probe dict."""
    device_aggregates_dict = defaultdict(dict)
    for result in results:
        if not result.probe_result_config.is_aggregate:
            continue
        device_name = result.android_device.device_name
        device_aggregates_dict[device_name][type(result)] = result
    return device_aggregates_dict


def _format_line(level, name, value, total_value, *concat_strs):
    """Formats a single line for the memory summary report with indentation."""
    indent = "    " * level
    percentage_str = ""
    if total_value and value is not None:
        percentage = round((value / total_value) * 100)
        percentage_str = f"({percentage: >2}%)"

    value_str = ""
    if value is not None:
        value_str = f"{int(value):,} KB"

    if len(name) > OUTPUT_MAX_PROCESS_NAME_LENGTH:
        name = f"{name[:OUTPUT_MAX_PROCESS_NAME_LENGTH]}..."
    line = (
        f"{indent}{name:<{OUTPUT_NAME_WIDTH}} "
        f"{value_str:>{OUTPUT_VALUE_WIDTH}} "
        f"{percentage_str:>{OUTPUT_PERCENTAGE_WIDTH}}"
    )
    for concat in concat_strs:
        line += f" {concat}"
    return line.rstrip() + "\n"


def _format_summary_tree(node: Dict[str, Any], level: int) -> str:
    """Recursively formats a memory tree node into a string.

    Each node in the tree is a dictionary that can contain:
    - "name": The name of the memory component.
    - "value": The memory value in KB.
    - "total_value": The total value for percentage calculation.
    - "children": A list of child nodes to be processed recursively.
    """
    summary_str = _format_line(
        level,
        node["name"],
        node.get("value"),
        node.get("total_value"),
    )
    for child in node.get("children", []):
        summary_str += _format_summary_tree(child, level + 1)
    return summary_str


def _get_required_probe_results(
    probes: Dict[str, SystemProbeResult]
) -> tuple[Any, Any, Any]:
    """Extracts procrank, dumpsys, and meminfo results from probes."""
    procrank_result = None
    dumpsys_result = None
    meminfo_result = None
    for probe_result in probes.values():
        name = probe_result.probe_result_config.system_probe_name
        if name == "SystemProbeProcrank_mean":
            procrank_result = probe_result
        elif name == "SystemProbeDumpsysMeminfo_mean":
            dumpsys_result = probe_result
        elif name == "SystemProbeProcMeminfo_mean":
            meminfo_result = probe_result
    return procrank_result, dumpsys_result, meminfo_result


def _build_userspace_summary_tree(
    procrank_result: SystemProbeResult,
    dumpsys_result: SystemProbeResult,
    mem_total: int,
) -> List[Dict[str, Any]]:
    """Builds the userspace portion of the memory summary tree."""
    userspace_children = []
    for index, (proc_name, procrank_entry) in enumerate(
        procrank_result.data.items()
    ):
        if index >= OUTPUT_PROCESSES_TO_DISPLAY:
            break

        if proc_name not in dumpsys_result.data:
            proc_node = {
                "name": proc_name,
                "value": procrank_entry.pss,
                "total_value": mem_total,
            }
            userspace_children.append(proc_node)
            continue

        private_clean = dumpsys_result.data[proc_name]["TOTAL"].private_clean
        private_dirty = dumpsys_result.data[proc_name]["TOTAL"].private_dirty
        pss_total = dumpsys_result.data[proc_name]["TOTAL"].pss_total
        shared = pss_total - (private_clean + private_dirty)

        proc_node = {
            "name": proc_name,
            "value": pss_total,
            "total_value": mem_total,
            "children": [
                {"name": "shared", "value": shared, "total_value": pss_total},
                {"name": "private_clean", "value": private_clean,
                 "total_value": procrank_entry.pss},
                {"name": "private_dirty", "value": private_dirty,
                 "total_value": procrank_entry.pss},
            ],
        }
        userspace_children.append(proc_node)
    return userspace_children


def _build_memory_summary_tree(
    procrank_result: SystemProbeResult,
    dumpsys_result: SystemProbeResult,
    meminfo_result: SystemProbeResult,
) -> Dict[str, Any]:
    """Builds the complete memory summary tree."""
    mem_total = meminfo_result.data.get("MemTotal", 0)
    if not mem_total:
        return {}

    mem_free = meminfo_result.data.get("MemFree", 0)
    mem_available = meminfo_result.data.get("MemAvailable", mem_free)
    mem_used = mem_total - mem_available
    userspace_memory = sum(entry.pss for entry in procrank_result.data.values())
    kernel_and_system = mem_used - userspace_memory

    userspace_children = _build_userspace_summary_tree(
        procrank_result, dumpsys_result, mem_total)

    return {
        "name": "MemTotal", "value": mem_total, "total_value": mem_total,
        "children": [
            {"name": "MemFree", "value": mem_free, "total_value": mem_total},
            {"name": "MemAvailable", "value": mem_available,
             "total_value": mem_total},
            {
                "name": "MemUsed", "value": mem_used, "total_value": mem_total,
                "children": [
                    {"name": "Kernel and System", "value": kernel_and_system,
                     "total_value": mem_used},
                    {
                        "name": "Userspace", "value": userspace_memory,
                        "total_value": mem_used,
                        "children": userspace_children
                    }
                ]
            }
        ]
    }


def write_results_summary(
        results: List[SystemProbeResult],
        output_directory: str,
) -> None:
    """Creates a results_summary.txt file with a system memory overview."""
    device_aggregates = _get_device_aggregates(results)
    full_summary_str = ""

    for device_name, probes in device_aggregates.items():
        procrank_result, dumpsys_result, meminfo_result = \
            _get_required_probe_results(probes)

        if not all([procrank_result, dumpsys_result, meminfo_result]):
            continue

        memory_tree = _build_memory_summary_tree(
            procrank_result, dumpsys_result, meminfo_result)
        if not memory_tree:
            continue

        summary_str = _format_summary_tree(memory_tree, 0)
        full_summary_str += f"--- Summary for device: {device_name} ---\n"
        full_summary_str += summary_str
        full_summary_str += "\n\n"

    if full_summary_str:
        make_and_write_file(
            output_directory, "results_summary.txt", full_summary_str
        )
