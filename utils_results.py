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
import csv
import io
import itertools
import os
from typing import Dict, List
from collections import defaultdict
from dataclasses import is_dataclass

from runnables.run_system_probe.system_probe_interface import (
    SystemProbeResult, ProbeResultConfig
)
from utils import make_and_write_file
from utils_results_summary import (
    write_results_summary, get_device_aggregates)
from utils_compute_aggregate_data import aggregate_dictionary_values


PROCESSES_TO_DISPLAY = 7


def write_all_results(
        results: List[SystemProbeResult],
        output_directory: str,
):
    """Write all results to the output directory."""
    _write_all_n_runs(results, output_directory)
    _write_aggregates(results, output_directory)
    _write_intra_device_aggregate_diffs(results, output_directory)
    _write_device_details_files(results, output_directory)
    write_results_summary(results, output_directory)


def _calculate_aggregate_diffs(
    device_aggregates_dict: Dict[str, Dict[str, SystemProbeResult]]
) -> List[SystemProbeResult]:
    """Calculates diffs across device aggregates."""
    diff_results: List[SystemProbeResult] = []
    for device_1_name, device_2_name in itertools.permutations(
        device_aggregates_dict.keys(), 2
    ):
        device_1_probes = device_aggregates_dict[device_1_name]
        device_2_probes = device_aggregates_dict[device_2_name]

        for probe_type in device_1_probes.keys() & device_2_probes.keys():
            result1 = device_1_probes[probe_type]
            result2 = device_2_probes[probe_type]

            # result1 - result2
            diff_data = aggregate_dictionary_values(
                [result1.data, result2.data],
                lambda x: x[0] - x[1],
            )

            new_config = ProbeResultConfig(
                system_probe_name=(
                    f"{result1.probe_result_config.system_probe_name}_diff"),
                workload_used=result1.probe_result_config.workload_used,
                is_aggregate=True
            )

            diff_result = type(result1)(
                android_device=result1.android_device, # Use device 1 for naming
                probe_result_config=new_config,
                data=diff_data
            )
            diff_results.append(diff_result)
    return diff_results


def _write_intra_device_aggregate_diffs(
      results: List[SystemProbeResult],
      output_directory: str,
) -> None:
    """Write diffs between device aggregates."""
    device_aggregates_dict: Dict[str, Dict[str, SystemProbeResult]] = (
        get_device_aggregates(results)
    )
    for diff_result in _calculate_aggregate_diffs(device_aggregates_dict):
        diff_result.write_out(output_directory)


def _write_aggregates(
      results: List[SystemProbeResult],
      output_directory: str,
) -> None:
    """Write the aggregate data across N runs."""
    for result in results:
        if not result.probe_result_config.is_aggregate:
            continue
        result.write_out(output_directory)


def _group_non_aggregate_results(
    results: List[SystemProbeResult]
) -> Dict[tuple, List[SystemProbeResult]]:
    """Groups non-aggregate results by (system_probe_type, device_name)."""
    grouped_results = defaultdict(list)
    for r in results:
        if not r.probe_result_config.is_aggregate:
            key = (type(r), r.android_device.device_name)
            grouped_results[key].append(r)
    return grouped_results


def _convert_results_to_csv(filtered_results: List[SystemProbeResult]) -> str:
    """Converts a list of results to a CSV string."""
    data_by_key = defaultdict(list)
    for result in filtered_results:
        if is_dataclass(result.data):
            data_by_key[result.data.__class__.__name__].append(result)
        else:
            for key in result.data.keys():
                data_by_key[key].append(result)

    output = io.StringIO()
    fieldnames = ["name"] + [
        f"device{r.android_device.device_name}_{i}"
        for i, r in enumerate(filtered_results)
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for row_key, row_values in data_by_key.items():
        row = {"name": row_key}
        row.update(
            {
                f"device{r.android_device.device_name}_{i}": (
                    r.data if is_dataclass(r.data) else r.data[row_key]
                )
                for i, r in enumerate(row_values)
            }
        )
        writer.writerow(row)
    return output.getvalue()


def _write_all_n_runs(
      results: List[SystemProbeResult],
      output_directory: str,
) -> None:
    """Write all N runs worth of data."""
    for filtered_results in _group_non_aggregate_results(results).values():
        if not filtered_results:
            continue

        csv_output_str = _convert_results_to_csv(filtered_results)
        first_result = filtered_results[0]
        file_name = (
            f"device_{first_result.android_device.device_name}_"
            f"{first_result.probe_result_config.workload_used}_"
            f"{first_result.probe_result_config.system_probe_name}.csv"
        )
        make_and_write_file(output_directory, file_name, csv_output_str)


def _write_device_details_files(
    results: List[SystemProbeResult],
    output_directory: str,
) -> None:
    """Writes a file with details for each device."""
    for device in {result.android_device for result in results}:
        with open(
                os.path.join(
                    output_directory,
                    f"device_{device.device_name}_details.txt",
                ),
                "w",
                encoding="UTF-8",
        ) as f:
            f.write(str(device))
