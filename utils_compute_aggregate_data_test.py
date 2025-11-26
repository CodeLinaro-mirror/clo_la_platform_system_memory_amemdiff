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
from statistics import mean

from utils_compute_aggregate_data import aggregate_dictionary_values


class UtilsAggregateDataTest(unittest.TestCase):
    TEST_DATA_1 = {
        "proc1": {
            "mmap1": {'field1': 10, 'field2': 20},
            "mmap2": {'field1': 30, 'field2': 40},
        },
        "proc2": {
            "mmap1": {'field1': 50, 'field2': 60},
            "mmap2": {'field1': 70, 'field2': 80},
        },
    }
    TEST_DATA_2 = {
        "proc1": {
            "mmap1": {'field1': 90, 'field2': 100},
            "mmap2": {'field1': 110, 'field2': 120},
        },
        "proc2": {
            "mmap1": {'field1': 130, 'field2': 140},
            "mmap2": {'field1': 150, 'field2': 160},
        },
    }
    TEST_DATA_3 = {
        "proc1": {
            "mmap1": {'field1': 170, 'field2': 180},
            "mmap2": {'field1': 190, 'field2': 200},
        },
        "proc2": {
            "mmap1": {'field1': 210, 'field2': 220},
            "mmap2": {'field1': 230, 'field2': 240},
        },
    }
    TEST_DATA_MISSING_KEYS_1 = {
        "proc1": {
            "mmap1": {'field1': 10, 'field2': 20},
            "mmap2": {'field1': 30, 'field2': 40},
        },
        "proc2": {"mmap1": {'field1': 50, 'field2': 60}},
    }
    TEST_DATA_MISSING_KEYS_2 = {
        "proc1": {"mmap1": {'field1': 90, 'field2': 100}},
        "proc2": {
            "mmap1": {'field1': 130, 'field2': 140},
            "mmap2": {'field1': 150, 'field2': 160},
        },
    }

    def test_aggregate_dictionary_values_sum(self):
        """Tests summing dictionary values."""
        sum_result = aggregate_dictionary_values(
            [self.TEST_DATA_1, self.TEST_DATA_2, self.TEST_DATA_3],
            sum,
        )
        expected = {
            'proc1': {
                'mmap1': {'field1': 270, 'field2': 300},
                'mmap2': {'field1': 330, 'field2': 360},
            },
            'proc2': {
                'mmap1': {'field1': 390, 'field2': 420},
                'mmap2': {'field1': 450, 'field2': 480},
            },
        }
        self.assertEqual(sum_result, expected)

    def test_aggregate_dictionary_values_mean(self):
        """Tests averaging dictionary values."""
        avg_result = aggregate_dictionary_values(
            [self.TEST_DATA_1, self.TEST_DATA_2, self.TEST_DATA_3],
            mean,
        )
        self.assertEqual(avg_result, self.TEST_DATA_2)

    def test_aggregate_dictionary_values_max(self):
        """Tests getting the max of dictionary values."""
        max_result = aggregate_dictionary_values(
            [self.TEST_DATA_1, self.TEST_DATA_2, self.TEST_DATA_3],
            max,
        )
        self.assertEqual(max_result, self.TEST_DATA_3)

    def test_aggregate_dictionary_values_subtraction(self):
        """Tests subtracting the second value from the first."""
        subtraction_result = aggregate_dictionary_values(
            [self.TEST_DATA_1, self.TEST_DATA_2],
            lambda x : x[1] - x[0],
        )
        self.assertEqual(
            subtraction_result,
            {
                'proc1': {
                    'mmap1': {'field1': 80, 'field2': 80},
                    'mmap2': {'field1': 80, 'field2': 80}
                },
                'proc2': {
                    'mmap1': {'field1': 80, 'field2': 80},
                    'mmap2': {'field1': 80, 'field2': 80}
                }
            }
        )

    def test_aggregate_dictionary_values_empty_list(self):
        """Tests aggregation with an empty list."""
        result = aggregate_dictionary_values([], mean)
        self.assertEqual(result, {})

    def test_aggregate_dictionary_values_single_dict(self):
        """Tests aggregation with a single dictionary."""
        result = aggregate_dictionary_values(
            [self.TEST_DATA_1], mean
        )
        self.assertEqual(result, self.TEST_DATA_1)

    def test_aggregate_dictionary_values_deeply_nested(self):
        """Tests averaging deeply nested dictionary values."""
        avg_result = aggregate_dictionary_values(
            [
                {"another layer": self.TEST_DATA_1},
                {"another layer": self.TEST_DATA_2},
                {"another layer": self.TEST_DATA_3},
            ],
            mean,
        )
        expected = {"another layer": self.TEST_DATA_2}
        self.assertEqual(avg_result, expected)

    def test_aggregate_dictionary_values_missing_keys(self):
        """Tests averaging dictionary values with missing keys."""
        avg_result = aggregate_dictionary_values(
            [self.TEST_DATA_MISSING_KEYS_1, self.TEST_DATA_MISSING_KEYS_2],
            mean,
        )
        expected = {
            'proc1': {
                'mmap1': {'field1': 50, 'field2': 60},
                'mmap2': {'field1': 30, 'field2': 40},
            },
            'proc2': {
                'mmap1': {'field1': 90, 'field2': 100},
                'mmap2': {'field1': 150, 'field2': 160},
            },
        }
        self.assertEqual(avg_result, expected)


if __name__ == "__main__":
    unittest.main()
