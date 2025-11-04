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
import unittest
from runnables.runnable_data import RunnableData


class RunnableDataTest(unittest.TestCase):
    """Unit tests for RunnableData."""

    def test_all_fields_have_not_null_property(self):
        """Checks that every field has a corresponding _not_null property."""
        runnable_data = RunnableData()
        self.assertEqual(
            len([attr for attr in dir(runnable_data) if '_not_null' in attr]),
            len(
                [
                    attr for attr in dir(runnable_data)
                    if not attr.startswith('_') and '_not_null' not in attr
                ]
            ),
        )

    def test_not_null_properties_raise_error_when_none(self):
        """Checks that _not_null properties raise AssertionError."""
        runnable_data = RunnableData()
        # Get all public instance attributes
        fields = [attr for attr in dir(runnable_data) if '_not_null' in attr]

        for field in fields:
            with self.assertRaises(
                AssertionError,
                msg=(
                    f"'blahblahblah' did not raise "
                    f"AssertionError when '{field}' was None."
                )
            ):
                getattr(runnable_data, field)



if __name__ == '__main__':
    unittest.main()
