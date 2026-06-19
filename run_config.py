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
import argparse
import json
import sqlite3
import threading

from dataclasses import dataclass
from typing import List, Dict
from adb import Adb

from runnables.apply_device_configs.device_configs import (
    AVAILABLE_DEVICE_CONFIGS,
    DeviceConfig,
)
from runnables.run_system_probe.available_system_probes import (
    AVAILABLE_SYSTEM_PROBES,
)
from runnables.run_system_probe.system_probe_interface import SystemProbe
from runnables.run_workload.workloads.available_workloads import (
    AVAILABLE_WORKLOADS,
)
from runnables.run_workload.workloads.steady_state_workload import (
    SteadyStateWorkload)
from runnables.run_workload.workloads.workload_interface import Workload


@dataclass
class RunConfig:
    """Config class to contain user settings for the amemdiff run."""
    workloads: List[Workload]
    runs_per_workload: int
    num_reboots: int
    system_probes: List[SystemProbe]
    device_configs: List[DeviceConfig]
    cli_flags: argparse.Namespace
    database_connection: sqlite3.Connection
    db_lock: threading.Lock

    def __str__(self):
        formatted_cli_flags = json.dumps(
            vars(self.cli_flags),
            indent=2,
        ).replace('\n', '\n  ')
        return (
            f"RunConfig(\n"
            f"  workloads={[w.name for w in self.workloads]},\n"
            f"  runs_per_workload={self.runs_per_workload},\n"
            f"  num_reboots={self.num_reboots},\n"
            f"  system_probes={[sp.name for sp in self.system_probes]},\n"
            f"  device_configs={[dc.name for dc in self.device_configs]}\n"
            f"  cli_flags={formatted_cli_flags}\n"
            f")"
        )


def _get_runs_per_workload(args: argparse.Namespace) -> int:
    return args.runs_per_workload


def _get_num_reboots(args: argparse.Namespace) -> int:
    return args.num_reboots


def _get_chosen_device_configs(args: argparse.Namespace) -> List[DeviceConfig]:
    """All device configs by default."""
    if args.skip_device_configs:
        return []

    if args.device_configs:
        return [AVAILABLE_DEVICE_CONFIGS[dc] for dc in args.device_configs]

    return list(AVAILABLE_DEVICE_CONFIGS.values())


def _get_system_probe_custom_settings(
    args: argparse.Namespace,
) -> Dict[str, str]:
    system_probe_custom_settings = {}
    system_probe_custom_settings["showmap_process_name"] = (
        args.showmap_process_name)
    return system_probe_custom_settings


def _get_chosen_system_probes(args: argparse.Namespace) -> List[SystemProbe]:
    """All system probes by default"""
    if args.system_probes:
        return [AVAILABLE_SYSTEM_PROBES[sp] for sp in args.system_probes]

    return list(AVAILABLE_SYSTEM_PROBES.values())


def _get_chosen_workloads(args: argparse.Namespace) -> List[Workload]:
    """Only SteadyStateworkload by default."""
    if args.workloads:
        return [AVAILABLE_WORKLOADS[wn] for wn in args.workloads]

    return [SteadyStateWorkload]


def get_run_config_unlocked(args: argparse.Namespace) -> RunConfig:
    """Returns a run config based defaults or overriding args."""
    _ = Adb()

    # Initialize SQLite DB and its lock.
    database_connection = sqlite3.connect(":memory:", check_same_thread=False)
    db_lock = threading.Lock()

    # Device configs.
    device_config_classes = _get_chosen_device_configs(args)
    device_configs = [dc() for dc in device_config_classes]

    # Workloads
    workload_classes = _get_chosen_workloads(args)
    workloads = [wc() for wc in workload_classes]

    # Reorder workloads to always run the steady state workload first.
    steady_state_workload = next(
        (w for w in workloads if isinstance(w, SteadyStateWorkload)),
        None,
    )
    if steady_state_workload:
        workloads.remove(steady_state_workload)
        workloads.insert(0, steady_state_workload)

    # System probes.
    system_probe_classes = _get_chosen_system_probes(args)
    system_probes = [sp() for sp in system_probe_classes]
    system_probe_custom_settings = _get_system_probe_custom_settings(args)
    for sp in system_probes:
        sp.custom_settings = system_probe_custom_settings

    # N runs for each workload.
    runs_per_workload = _get_runs_per_workload(args)
    num_reboots = _get_num_reboots(args)

    return RunConfig(
        workloads=workloads,
        runs_per_workload=runs_per_workload,
        num_reboots=num_reboots,
        system_probes=system_probes,
        device_configs=device_configs,
        cli_flags=args,
        database_connection=database_connection,
        db_lock=db_lock,
    )
