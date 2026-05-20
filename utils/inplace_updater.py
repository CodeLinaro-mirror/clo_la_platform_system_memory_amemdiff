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

"""Provides in-place updaters for terminal output."""

import threading
from typing import Optional


class NullInPlaceUpdater:
    """An in-place updater that does nothing. Used as a default/fallback."""

    def __init__(self, total_threads: int = 1, *args, **kwargs):
        pass

    def update(
        self,
        thread_id: int,
        message: str,
        progress: Optional[float] = None,
        total: Optional[float] = None,
    ) -> None:
        if (progress is None) != (total is None):
            raise ValueError(
                "Both progress and total must be provided, or both must be None."
            )


class MultithreadedInPlaceUpdater:
    """Manages in-place terminal updates for multiple threads."""

    def __init__(self, total_threads: int):
        self.total_threads = total_threads
        self.lock = threading.Lock()
        # Pre-allocate terminal lines so cursor movements
        # don't overwrite history.
        print("\n" * self.total_threads, end="", flush=True)

    def update(
        self,
        thread_id: int,
        message: str,
        progress: Optional[float] = None,
        total: Optional[float] = None,
    ) -> None:
        """Atomically updates a specific thread's line in the terminal."""
        if (progress is None) != (total is None):
            raise ValueError(
                "Both progress and total must be provided, or both must be None."
            )

        message = message.replace("\n", " ")

        with self.lock:
            lines_up = self.total_threads - thread_id
            move_up = f"\033[{lines_up}A"
            move_down = f"\033[{lines_up}B"

            bar_str = ""
            if total is not None and total > 0:
                bar_len = 20
                filled = max(0, min(bar_len, int(bar_len * progress // total)))
                bar_character = "█" * filled + "-" * (bar_len - filled)
                percent = max(0, min(100, int(100 * progress / total)))
                bar_str = f" |{bar_character}| {percent:3}%"

            # \r moves to start of line, \033[K clears from cursor
            # to end of line.
            output = f"{move_up}\r\033[K{message}{bar_str}{move_down}"
            print(output, end="", flush=True)
