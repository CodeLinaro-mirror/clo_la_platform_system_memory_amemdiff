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
import subprocess
import os

from typing import List


def run_subprocess_cmd(
    command: List[str],
    ignore_error_and_return = False,
    timeout = 30,
) -> subprocess.CompletedProcess:
    """Runs command in a subprocess and returns the CompletedProcess."""
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
        encoding='utf-8',
        timeout=timeout,
    )

    if not ignore_error_and_return and result.returncode:
        joined_command = " ".join(command)
        error_message = (
            f"\n\n========= Issue calling command =========\n\n"
            f"Cmd: `{joined_command}`\n\n"
            f"stderr: {result.stderr}\n\n")
        raise RuntimeError(error_message)

    return result


def make_and_write_file(
    directory: str,
    file_name: str,
    data: str,
) -> None:
    """Recursively creates any parent directories and then the file."""
    os.makedirs(directory, exist_ok=True)

    with open(
        os.path.join(directory, file_name),
        "w",
        encoding="UTF-8",
    ) as f:
        f.write(data)
