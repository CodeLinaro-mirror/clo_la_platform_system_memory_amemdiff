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

"""Tests for inplace_updater."""

import io
import sys
import threading
import unittest
from unittest.mock import patch

from utils import inplace_updater


class MultithreadedInPlaceUpdaterTest(unittest.TestCase):
    """Unit tests for MultithreadedInPlaceUpdater."""

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_two_threads_different_paces(self, mock_stdout):
        """Tests that two threads can update progress at different paces."""
        total_threads = 2
        updater = inplace_updater.MultithreadedInPlaceUpdater(
            total_threads=total_threads
        )

        # The init prints newlines to pre-allocate.
        self.assertEqual(mock_stdout.getvalue(), "\n" * total_threads)
        mock_stdout.seek(0)
        mock_stdout.truncate(0)

        steps = 5
        t0_events = [threading.Event() for _ in range(steps + 1)]
        t1_events = [threading.Event() for _ in range(steps + 1)]

        def thread_func(thread_id, steps, events):
            for i in range(steps + 1):
                events[i].wait()
                updater.update(
                    thread_id=thread_id,
                    message=f"Thread {thread_id}",
                    progress=float(i),
                    total=float(steps),
                )

        t1 = threading.Thread(target=thread_func, args=(0, steps, t0_events))
        t2 = threading.Thread(target=thread_func, args=(1, steps, t1_events))

        t1.start()
        t2.start()

        # Simulate different paces by triggering events in controlled order
        # Step 0
        t0_events[0].set()
        t1_events[0].set()

        # Thread 0 runs to 40% (step 2)
        t0_events[1].set()
        t0_events[2].set()

        # Thread 1 runs to 60% (step 3)
        t1_events[1].set()
        t1_events[2].set()
        t1_events[3].set()

        # Thread 0 finishes
        t0_events[3].set()
        t0_events[4].set()
        t0_events[5].set()

        # Thread 1 finishes
        t1_events[4].set()
        t1_events[5].set()

        t1.join()
        t2.join()

        output = mock_stdout.getvalue()

        # Thread 0 progress bar representations
        self.assertIn("Thread 0 |--------------------|   0%", output)
        self.assertIn("Thread 0 |████████████████████| 100%", output)

        # Thread 1 progress bar representations
        self.assertIn("Thread 1 |--------------------|   0%", output)
        self.assertIn("Thread 1 |████████████████████| 100%", output)

        # Verify ANSI escape codes are present.
        # Thread 0: id=0, lines_up = 2 - 0 = 2. -> \033[2A and \033[2B
        # Thread 1: id=1, lines_up = 2 - 1 = 1. -> \033[1A and \033[1B
        self.assertIn("\033[2A", output)
        self.assertIn("\033[2B", output)
        self.assertIn("\033[1A", output)
        self.assertIn("\033[1B", output)

        # Also verify some intermediate progress.
        # Thread 0 at 40% (2/5)
        self.assertIn("Thread 0 |████████------------|  40%", output)
        # Thread 1 at 60% (3/5)
        self.assertIn("Thread 1 |████████████--------|  60%", output)

        # Verify progress just before 100% (80% or 4/5 steps)
        self.assertIn("Thread 0 |████████████████----|  80%", output)
        self.assertIn("Thread 1 |████████████████----|  80%", output)

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_invalid_progress_or_total(self, mock_stdout):
        """Tests that invalid progress or total does not cause crashes and doesn't print bar."""
        updater = inplace_updater.MultithreadedInPlaceUpdater(total_threads=1)
        mock_stdout.seek(0)
        mock_stdout.truncate(0)

        # Case 1: progress is None, total is not None -> ValueError
        with self.assertRaises(ValueError):
            updater.update(thread_id=0, message="Msg", progress=None, total=100.0)

        # Case 2: total is None, progress is not None -> ValueError
        with self.assertRaises(ValueError):
            updater.update(thread_id=0, message="Msg", progress=10.0, total=None)

        # Case 3: total is 0
        updater.update(thread_id=0, message="Msg", progress=10.0, total=0.0)
        output = mock_stdout.getvalue()
        self.assertIn("Msg", output)
        self.assertNotIn("|", output)
        mock_stdout.seek(0)
        mock_stdout.truncate(0)

        # Case 4: total is negative
        updater.update(thread_id=0, message="Msg", progress=10.0, total=-10.0)
        output = mock_stdout.getvalue()
        self.assertIn("Msg", output)
        self.assertNotIn("|", output)
        mock_stdout.seek(0)
        mock_stdout.truncate(0)

        # Case 5: both None
        updater.update(thread_id=0, message="Msg", progress=None, total=None)
        output = mock_stdout.getvalue()
        self.assertIn("Msg", output)
        self.assertNotIn("|", output)
        mock_stdout.seek(0)
        mock_stdout.truncate(0)

        # Case 1: progress > total defaults to 100%
        updater.update(thread_id=0, message="Msg", progress=120.0, total=100.0)
        output = mock_stdout.getvalue()
        self.assertIn("Msg |████████████████████| 100%", output)
        mock_stdout.seek(0)
        mock_stdout.truncate(0)

        # Case 2: progress < 0 defaults to 0%
        updater.update(thread_id=0, message="Msg", progress=-20.0, total=100.0)
        output = mock_stdout.getvalue()
        self.assertIn("Msg |--------------------|   0%", output)

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_message_with_newlines_sanitized(self, mock_stdout):
        """Tests that newlines in messages are sanitized to prevent layout drift."""
        updater = inplace_updater.MultithreadedInPlaceUpdater(total_threads=1)
        mock_stdout.seek(0)
        mock_stdout.truncate(0)

        # Message with newlines
        updater.update(thread_id=0, message="Hello\nWorld\n", progress=50.0, total=100.0)
        output = mock_stdout.getvalue()

        # The output should contain "Hello World " (newlines replaced by spaces)
        self.assertIn("Hello World ", output)
        # Ensure no literal newlines are present in the output
        self.assertEqual(output.count("\n"), 0)

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_type_error_propagates(self, mock_stdout):
        """Tests that TypeErrors (due to bad types) are not silenced."""
        updater = inplace_updater.MultithreadedInPlaceUpdater(total_threads=1)

        # Case 1: progress is string, total is float
        with self.assertRaises(TypeError):
            updater.update(thread_id=0, message="Msg", progress="10", total=100.0)

        # Case 2: progress is float, total is string
        with self.assertRaises(TypeError):
            updater.update(thread_id=0, message="Msg", progress=10.0, total="100")


class NullInPlaceUpdaterTest(unittest.TestCase):
    """Unit tests for NullInPlaceUpdater."""

    def test_validation(self):
        """Tests that NullInPlaceUpdater validates arguments consistently."""
        updater = inplace_updater.NullInPlaceUpdater()

        # Both None -> OK
        updater.update(thread_id=0, message="Msg", progress=None, total=None)

        # Both not None -> OK
        updater.update(thread_id=0, message="Msg", progress=10.0, total=100.0)

        # Only progress is None -> ValueError
        with self.assertRaises(ValueError):
            updater.update(thread_id=0, message="Msg", progress=None, total=100.0)

        # Only total is None -> ValueError
        with self.assertRaises(ValueError):
            updater.update(thread_id=0, message="Msg", progress=10.0, total=None)


if __name__ == "__main__":
    unittest.main()
