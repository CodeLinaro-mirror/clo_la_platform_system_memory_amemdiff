#!/usr/bin/env python3
#
# Copyright (C) 2026 The Android Open Source Project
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

from datetime import datetime
from typing import Dict

from adb import AdbError
from android_device import AndroidDevice
from runnables.run_system_probe.system_probe_interface import SystemProbe
from runnables.run_workload.workloads.workload_interface import Workload


# pylint: disable=too-few-public-methods
class SystemProbeSlab(SystemProbe):
    """System probe to fetch slab memory details using /proc/slabinfo.

    Command used to fetch memory details:
    `cat /proc/slabinfo`

    This system probe is able to read /proc/slabinfo data,
    parse its output, and place slabinfo data into the
    database.
    """

    def __init__(self) -> None:
        """Initializes the SystemProbeSlab object."""
        super().__init__(
            "SystemProbeSlab",
            "Parses /proc/slabinfo.",
        )

    def _record_probe_data(
        self,
        device: AndroidDevice,
        workload: Workload,
        reboot_count: int,
        probe_sample_count: int,
    ) -> None:
        """Fetches, parses, and stores /proc/slabinfo data."""
        parsed_data = self._execute_and_parse_proc_slabinfo(device)
        if not parsed_data:
            device.logger.error(
                "Problem with running %s. No output.", self.name,
            )
            return

        self._insert_data_into_db(
            device,
            parsed_data,
            workload.name,
            reboot_count,
            probe_sample_count,
        )

    def _parse_proc_slabinfo(
        self, slabinfo_output: str
    ) -> Dict[str, Dict[str, int]]:
        """Parses /proc/slabinfo output.

        Args:
          slabinfo_output: Raw text output of /proc/slabinfo.

        Returns:
          A dictionary mapping slab name to a dictionary of parsed stats.
        """
        slab_data = {}
        lines = slabinfo_output.strip().split("\n")

        for line in lines:
            line_strip = line.strip()
            if (
                not line_strip
                or line_strip.startswith("#")
                or line_strip.startswith("slabinfo")
            ):
                continue

            parts = line_strip.split(":")
            if len(parts) < 3:
                continue

            part0_tokens = parts[0].strip().split()
            part2_tokens = parts[2].strip().split()

            if (
                len(part0_tokens) >= 6
                and len(part2_tokens) >= 3
                and part2_tokens[0] == "slabdata"
            ):
                try:
                    name = part0_tokens[0]
                    active_objs = int(part0_tokens[1])
                    num_objs = int(part0_tokens[2])
                    objsize = int(part0_tokens[3])
                    objperslab = int(part0_tokens[4])
                    pagesperslab = int(part0_tokens[5])
                    active_slabs = int(part2_tokens[1])
                    num_slabs = int(part2_tokens[2])

                    slab_data[name] = {
                        "active_objs": active_objs,
                        "num_objs": num_objs,
                        "objsize": objsize,
                        "objperslab": objperslab,
                        "pagesperslab": pagesperslab,
                        "active_slabs": active_slabs,
                        "num_slabs": num_slabs,
                        "active_size": active_objs * objsize,
                        "total_size": num_objs * objsize,
                    }
                except ValueError:
                    continue

        return slab_data

    def _execute_and_parse_proc_slabinfo(
        self,
        device: AndroidDevice,
    ) -> Dict[str, Dict[str, int]] | None:
        """Executes 'adb shell cat /proc/slabinfo' and parses the output.

        Args:
          device: AndroidDevice object for the device under test.

        Returns:
          A dictionary of the parsed data if successful, otherwise None.
        """
        try:
            result = device.adb_command(["shell", "cat", "/proc/slabinfo"])
            return self._parse_proc_slabinfo(result.stdout)
        except AdbError as e:
            device.logger.error("Issue calling cat /proc/slabinfo: %s", e)
            return None

    # pylint: disable=too-many-positional-arguments
    def _insert_data_into_db(
        self,
        device: AndroidDevice,
        parsed_data: Dict[str, Dict[str, int]],
        workload_name: str,
        reboot_count: int,
        probe_sample_count: int,
    ) -> None:
        timestamp = datetime.now().strftime("%m_%d_%Y_%H%M%S.%f")[:-2]
        device_name = device.device_name.replace(" ", "_")

        # Create DB table if it doesn't exist
        with device.db_lock:
            cursor = device.db_connection.cursor()
            cursor.execute(
                """\
                CREATE TABLE IF NOT EXISTS proc_slabinfo (
                    id INTEGER PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    reboot_count INTEGER NOT NULL,
                    probe_sample_count INTEGER NOT NULL,
                    device_name TEXT NOT NULL,
                    workload_name TEXT,
                    name TEXT NOT NULL,
                    active_objs INTEGER,
                    num_objs INTEGER,
                    objsize INTEGER,
                    objperslab INTEGER,
                    pagesperslab INTEGER,
                    active_slabs INTEGER,
                    num_slabs INTEGER,
                    active_size INTEGER,
                    total_size INTEGER
                )"""
            )

            for name, stats in parsed_data.items():
                row_data = (
                    timestamp,
                    reboot_count,
                    probe_sample_count,
                    device_name,
                    workload_name,
                    name,
                    stats.get("active_objs", 0),
                    stats.get("num_objs", 0),
                    stats.get("objsize", 0),
                    stats.get("objperslab", 0),
                    stats.get("pagesperslab", 0),
                    stats.get("active_slabs", 0),
                    stats.get("num_slabs", 0),
                    stats.get("active_size", 0),
                    stats.get("total_size", 0),
                )
                insert_into_column_placeholders = (
                    ", ".join(["?"] * len(row_data))
                )
                sql = f"""\
                INSERT INTO proc_slabinfo (
                  timestamp,
                  reboot_count,
                  probe_sample_count,
                  device_name,
                  workload_name,
                  name,
                  active_objs,
                  num_objs,
                  objsize,
                  objperslab,
                  pagesperslab,
                  active_slabs,
                  num_slabs,
                  active_size,
                  total_size
                ) VALUES ({insert_into_column_placeholders})
                """
                cursor.execute(sql, row_data)
            device.db_connection.commit()
        # end with device.db_lock
