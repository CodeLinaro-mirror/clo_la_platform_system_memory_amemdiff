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
from copy import deepcopy
from typing import Any, Dict, List, Callable


def aggregate_dictionary_values(
        dictionaries: List[Dict[Any, Any]],
        aggregate_function: Callable[[List[Any]], Any],
):
    """Recursively computes aggregated values in a list of dictionaries.

    This function is able to aggregate data points across a list of
    dictionaries by recursively accessing the dictionary's values
    until a numeric value is found. It handles missing keys by only
    aggregating the values that are present.

    See the unit test file for more examples.
    """
    if not dictionaries:
        return {}
    if len(dictionaries) == 1:
        return deepcopy(dictionaries[0])

    all_keys = set(key for d in dictionaries for key in d.keys())
    aggregated_dict = {}

    for key in all_keys:
        # Collect all values for the current key from all dictionaries.
        values = [d[key] for d in dictionaries if key in d]

        if not values:
            continue

        # If there's only one value for a key, no aggregation is needed.
        if len(values) == 1:
            aggregated_dict[key] = deepcopy(values[0])
            continue

        first_value = values[0]

        # Continue recursion.
        if isinstance(first_value, dict):
            # All values for this key must be dicts to be aggregated.
            if all(isinstance(v, dict) for v in values):
                aggregated_dict[key] = aggregate_dictionary_values(
                    values, aggregate_function
                )
            else:
                # Mixed types, take the first value.
                aggregated_dict[key] = deepcopy(first_value)

        # Aggregate numeric primitives.
        elif isinstance(first_value, (int, float)):
            # All values for this key must be numeric to be aggregated.
            if all(isinstance(v, (int, float)) for v in values):
                aggregated_dict[key] = aggregate_function(values)
            else:
                # Mixed types, take the first value.
                aggregated_dict[key] = deepcopy(first_value)

        # Assign non-numeric primitives.
        else:
            aggregated_dict[key] = deepcopy(first_value)

    return aggregated_dict
