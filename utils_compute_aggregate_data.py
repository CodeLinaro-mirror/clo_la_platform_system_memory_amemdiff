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
from dataclasses import is_dataclass, fields
from typing import Any, Dict, List, Callable


def aggregate_dataclass_values(
        dataclasses: List[Any],
        aggregate_function,
        dataclass_type,
):
    """Aggregate values across dataclasses."""
    if sum(1 if not is_dataclass(d) else 0 for d in dataclasses) > 0:
        raise TypeError("")
    if not dataclasses:
        return {}

    numeric_fields = []
    for f in fields(dataclasses[0]):
        if f.type in ("int", "float", int, float):
            numeric_fields.append(f.name)

    result = {
        field: aggregate_function(
            [getattr(obj, field) for obj in dataclasses]
        )
        for field in numeric_fields
    }
    return dataclass_type(**result)


def aggregate_dictionary_values(
        dictionaries: List[Dict[Any, Any]],
        aggregate_function: Callable[[List[int]], int],
        dataclass_type,
):
    """Recursively flatten and compute dictionary values.

    The below example shows one process, where each process contains
    its own data. This function is able to aggregate data points
    across processes by recursively accessing the dictionary's values
    until a dataclass is found. Therefore in order for aggregation to
    work, a dataclass must be contained somewhere in the nesting of each
    dictionary.

    See the unit test file for more examples.

    Example dictionaries input:
    [
        {"proc1": {
            "mmap1": TestDataclass(field1=10, field2=20),
            "mmap2": TestDataclass(field1=30, field2=40),
        }},
        {"proc1": {
            "mmap1": TestDataclass(field1=10, field2=20),
            "mmap2": TestDataclass(field1=30, field2=40),
        }},
        {"proc1": {
            "mmap1": TestDataclass(field1=10, field2=20),
            "mmap2": TestDataclass(field1=30, field2=40),
        }}
    ]

    Example dictionary output (SUM):
    {"proc1": {
        "mmap1": TestDataclass(field1=30, field2=60),
        "mmap2": TestDataclass(field1=90, field2=120),
    }}
    """
    if not dictionaries:
        return {}
    if len(dictionaries) < 2:
        return dictionaries[0]

    dict1 = deepcopy(dictionaries[0])
    dict2 = deepcopy(dictionaries[1])
    aggregate_dict = deepcopy(dict2)
    for key in dict2.keys():

        # Keys across dictionaries might not match perfectly.
        if (
                len([d for d in dictionaries if key not in d]) > 0
                or key not in dict1
                or key not in aggregate_dict
        ):
            continue

        # Compute aggregate value.
        if is_dataclass(dict1[key]) and is_dataclass(dict2[key]):
            aggregate_dict[key] = aggregate_dataclass_values(
                [d[key] for d in dictionaries],
                aggregate_function,
                dataclass_type,
            )

        # Continue recursion.
        elif not is_dataclass(dict1[key]) and not is_dataclass(dict2[key]):
            aggregate_dict[key] = aggregate_dictionary_values(
                [d[key] for d in dictionaries],
                aggregate_function,
                dataclass_type,
            )

        # Dictionaries should flatten simultaneously; if one value is a
        # dataclass, so should the other.
        elif (
                is_dataclass(dict1[key]) and not is_dataclass(dict2[key])
                or not is_dataclass(dict1[key]) and is_dataclass(dict2[key])
        ):
            raise ValueError(
                "Provided dictionaries are not the same shape; "
                "cannot compare two dictionaries of different shapes."
            )

    return aggregate_dict
