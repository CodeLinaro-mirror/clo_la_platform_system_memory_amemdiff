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

from runnables.run_system_probe.system_probe_interface import SystemProbeResult
from utils import make_and_write_file
from utils_compute_aggregate_data import aggregate_dictionary_values


PROCESSES_TO_DISPLAY = 7


def get_device_aggregates(
    results: List[SystemProbeResult],
) -> Dict[int, Dict[str, SystemProbeResult]]:
    """Restructures result data into a per-device, per-system-probe dict."""
    device_aggregates_dict = defaultdict(dict)
    for result in results:
        if not result.probe_result_config.is_aggregate:
            continue
        device_name = result.android_device.device_name
        device_aggregates_dict[
            device_name
        ][result.__class__.__name__] = result
    return device_aggregates_dict


def _format_line(level, name, value, total_value, *concat_strs):
    """Formats a single line for the memory summary report with indentation."""
    indent = "    " * level
    percentage_str = ""
    if total_value and value is not None:
        percentage = (value / total_value) * 100
        percentage_str = f"({round(percentage): >2}%)"

    value_str = ""
    if value is not None:
        value_str = f"{int(value):,} KB"

    name = f"{name[:28]}..." if len(name) > 28 else name
    line = f"{indent}{name:<40} {value_str:>15} {percentage_str:>8}"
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


def _build_userspace_summary_tree(
    procrank_result: SystemProbeResult,
    dumpsys_result: SystemProbeResult,
    mem_total: int,
) -> List[Dict[str, Any]]:
    """Builds the userspace portion of the memory summary tree."""
    userspace_children = []
    # Lambda function tweaked slightly so the unit test is deterministic.
    sorted_procrank = sorted(
        procrank_result.items(),
        key=lambda item: (item[1]["pss"], item[0]),
        reverse=True,
    )
    for index, (proc_name, procrank_entry) in enumerate(sorted_procrank):
        if index > PROCESSES_TO_DISPLAY:
            break

        if proc_name not in dumpsys_result:
            proc_node = {
                "name": proc_name,
                "value": procrank_entry['pss'],
                "total_value": mem_total,
            }
            userspace_children.append(proc_node)
            continue

        private_clean = dumpsys_result[proc_name]["TOTAL"]['private_clean']
        private_dirty = dumpsys_result[proc_name]["TOTAL"]['private_dirty']
        pss_total = dumpsys_result[proc_name]["TOTAL"]['pss_total']
        shared = pss_total - (private_clean + private_dirty)

        proc_node = {
            "name": proc_name,
            "value": pss_total,
            "total_value": mem_total,
            "children": [
                {"name": "shared", "value": shared, "total_value": pss_total},
                {"name": "private_clean", "value": private_clean,
                 "total_value": procrank_entry['pss']},
                {"name": "private_dirty", "value": private_dirty,
                 "total_value": procrank_entry['pss']},
            ],
        }
        userspace_children.append(proc_node)
    return userspace_children


def _build_memory_summary_tree(
    procrank_result: Dict[str, any],
    dumpsys_result: Dict[str, any],
    meminfo_result: Dict[str, any],
) -> Dict[str, Any]:
    """Builds the complete memory summary tree."""
    mem_total = meminfo_result['mem_total']
    mem_free = meminfo_result['mem_free']
    mem_available = meminfo_result.get('mem_available', mem_free)
    mem_used = mem_total - mem_available
    userspace_memory = sum(entry['pss'] for entry in procrank_result.values())
    kernel_and_system = mem_used - userspace_memory

    userspace_children = _build_userspace_summary_tree(
        procrank_result, dumpsys_result, mem_total)

    return {
        "name": "MemTotal", "value": mem_total, "total_value": mem_total,
        "children": [
            {"name": "MemFree", "value": mem_free, "total_value": mem_total},
            {"name": "MemAvailable", "value": mem_available,
             "total_value": mem_total},
            {"name": "MemUsed", "value": mem_used, "total_value": mem_total,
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


def _get_memory_increase_percent_string(
        device_aggregates: Dict[int, SystemProbeResult],
) -> float:
    device_one = list(device_aggregates.keys())[0]
    device_two = list(device_aggregates.keys())[1]
    d1_meminfo = device_aggregates[device_one]["ProcMeminfoData"].data
    d2_meminfo = device_aggregates[device_two]["ProcMeminfoData"].data
    device_1_mem_used = (
        d1_meminfo['mem_total'] - d1_meminfo['mem_available']
    )
    device_2_mem_used = (
        d2_meminfo['mem_total'] - d2_meminfo['mem_available']
    )
    mem_used_diff = device_2_mem_used - device_1_mem_used
    device_1_mem_total = d1_meminfo['mem_total']
    mem_used_increase_percentage = mem_used_diff / device_1_mem_total
    if device_1_mem_total > 0:
        mem_used_increase_percentage = mem_used_diff / device_1_mem_total
    return (
        f"Memory used increase  =  {mem_used_diff:,} / {device_1_mem_total:,}"
        f"  =  {mem_used_increase_percentage:.2%}"
    )


def write_results_summary(
        results: List[SystemProbeResult],
        output_directory: str,
) -> None:
    """Creates a results_summary.txt file with a system memory overview."""
    device_aggregates: Dict[str, Dict[str, SystemProbeResult]] = (
        get_device_aggregates(results)
    )
    full_summary_str = ""

    # Memory increase percent.
    full_summary_str += _get_memory_increase_percent_string(
        device_aggregates
    )
    full_summary_str += "\n\n"

    # Memory breakdown, diff between device 1 and 2.
    device_name_1, device_name_2 = list(device_aggregates.keys())[:2]
    aggregate_diff = aggregate_dictionary_values(
        [
            {k: v.data for k, v in device_aggregates[device_name_1].items()},
            {k: v.data for k, v in device_aggregates[device_name_2].items()},
        ],
        lambda x : x[1] - x[0],
    )
    device_aggregates[f"{device_name_2} - {device_name_1}"] = aggregate_diff

    # Memory breakdown, per-device.
    for device_name, probes in device_aggregates.items():
        probes = {
            k: v if isinstance(v, dict) else v.data
            for k, v
            in probes.items()
        }
        memory_tree = _build_memory_summary_tree(
            probes["ProcrankData"],
            probes["DumpsysMeminfoData"],
            probes["ProcMeminfoData"],
        )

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
