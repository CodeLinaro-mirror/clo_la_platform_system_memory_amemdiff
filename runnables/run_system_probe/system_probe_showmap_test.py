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
from unittest.mock import MagicMock
from runnables.run_system_probe.system_probe_showmap import (
    SystemProbeShowmap, ShowmapData)
from runnables.run_system_probe.system_probe_interface import ProbeResultConfig

# pylint: disable=protected-access
class SystemProbeShowmapTest(unittest.TestCase):
    def test_parse_showmap_output(self):
        # Arrange
        probe = SystemProbeShowmap()
        mock_output = """
 virtual                     shared   shared  private  private                   Anon      Shmem     File      Shared   Private
    size      RSS      PSS    clean    dirty    clean    dirty     swap  swapPSS HugePages PmdMapped PmdMapped Hugetlb  Hugetlb    Locked    # object
-------- -------- -------- -------- -------- -------- -------- -------- -------- --------- --------- --------- -------- -------- -------- ---- ------------------------------
     260        0        0        0        0        0        0       16       16         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libadb_pairing_auth.so
     568        4        4        0        0        4        0       24       24         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libadb_pairing_connection.so
     288       52       52        0        0       48        4       12       12         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libadb_pairing_server.so
     464       16        0        0       16        0        0        0        0         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libadbconnection_client.so
     208       64       18       56        8        0        0        0        0         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libbase.so
    1152      208       63      192       16        0        0       20        0         0         0         0        0        0        0    6 /apex/com.android.adbd/lib64/libc++.so
    1680      932      468      928        0        4        0       64       64         0         0         0        0        0        0    7 /apex/com.android.adbd/lib64/libcrypto.so
      12        0        0        0        0        0        0        4        4         0         0         0        0        0        0    3 /apex/com.android.adbd/lib64/libcrypto_utils.so
     100        4        4        0        0        4        0       12       12         0         0         0        0        0        0    5 /apex/com.android.adbd/lib64/libcutils.so
     356        8        0        0        8        0        0        0        0         0         0         0        0        0        0    4 /apex/com.android.adbd/lib64/libprocessgroup.so
     564      412       33      412        0        0        0        0        0         0         0         0        0        0        0    2 /apex/com.android.adservices/javalib/framework-adservices.jar
    1008      116      116        0        0        0      116        0        0         0         0         0        0        0        0    1 [anon:stack_and_tls:9185]
    1008       12       12        0        0        0       12        0        0         0         0         0        0        0        0    1 [anon:stack_and_tls:9186]
      16        8        8        0        0        0        8        0        0         0         0         0        0        0        0    1 [anon:stack_and_tls:main]
    8128     1852     1852        0        0     1596      256        0        0         0         0         0        0        0        0  254 [anon:thread signal stack]
 6074260       44       44        0        0        0       44       12       12         0         0         0        0        0        0 1627 [anon]
    5984        0        0        0        0        0        0        0        0         0         0         0        0        0        0  685 [page size compat]
    8188      136      128        0        8        0      128       16       16         0         0         0        0        0        0    1 [stack]
       4        4        0        4        0        0        0        0        0         0         0         0        0        0        0    1 [vdso]
       8        0        0        0        0        0        0        0        0         0         0         0        0        0        0    1 [vvar]
      16       16       12        8        0        8        0        0        0         0         0         0        0        0        0    2 anon_inode:bpf-map
-------- -------- -------- -------- -------- -------- -------- -------- -------- --------- --------- --------- -------- -------- -------- ---- ------------------------------
 virtual                     shared   shared  private  private                   Anon      Shmem     File      Shared   Private
    size      RSS      PSS    clean    dirty    clean    dirty     swap  swapPSS HugePages PmdMapped PmdMapped Hugetlb  Hugetlb    Locked    # object
-------- -------- -------- -------- -------- -------- -------- -------- -------- --------- --------- --------- -------- -------- -------- ---- ------------------------------
24030108   745412   389222   400752    55280   136680   152700    12392    10853         0         0         0        0        0   172085 6638 TOTAL
"""
        # Act
        parsed_data = probe._parse_showmap_output(mock_output)

        # Assert
        self.assertIn('TOTAL', parsed_data)
        self.assertEqual(parsed_data['TOTAL']['virtual_size'], 24030108)
        self.assertEqual(parsed_data['TOTAL']['RSS'], 745412)
        self.assertEqual(parsed_data['TOTAL']['PSS'], 389222)
        self.assertEqual(parsed_data['TOTAL']['object_name'], 'TOTAL')

        self.assertIn(
            '/apex/com.android.adbd/lib64/libadb_pairing_auth.so', parsed_data)
        lib_data = parsed_data[
            '/apex/com.android.adbd/lib64/libadb_pairing_auth.so']
        self.assertEqual(lib_data['virtual_size'], 260)
        self.assertEqual(lib_data['RSS'], 0)
        self.assertEqual(lib_data['PSS'], 0)
        self.assertEqual(lib_data['shared_clean'], 0)
        self.assertEqual(lib_data['shared_dirty'], 0)
        self.assertEqual(lib_data['private_clean'], 0)
        self.assertEqual(lib_data['private_dirty'], 0)
        self.assertEqual(lib_data['swap'], 16)
        self.assertEqual(lib_data['swapPSS'], 16)
        self.assertEqual(lib_data['object_count'], 5)
        self.assertEqual(
            lib_data['object_name'],
            '/apex/com.android.adbd/lib64/libadb_pairing_auth.so',
        )

class ShowmapDataTest(unittest.TestCase):
    def test_aggregate_across_all_results(self):
        # Arrange
        data1 = {
            'obj1': {'virtual_size': 10, 'RSS': 5, 'object_name': 'obj1'},
            'obj2': {'virtual_size': 20, 'RSS': 10, 'object_name': 'obj2'}
        }
        data2 = {
            'obj1': {'virtual_size': 10, 'RSS': 15, 'object_name': 'obj1'},
            'obj2': {'virtual_size': 30, 'RSS': 20, 'object_name': 'obj2'}
        }

        mock_device = MagicMock()
        probe_result_config = ProbeResultConfig(
            system_probe_name="Showmap",
            workload_used="workload",
        )

        result1 = ShowmapData(
            android_device=mock_device,
            probe_result_config=probe_result_config,
            data=data1,
        )
        result2 = ShowmapData(
            android_device=mock_device,
            probe_result_config=probe_result_config,
            data=data2,
        )

        # Act
        aggregated_result = ShowmapData.aggregate_across_all_results(
            [result1, result2],
            sum,
            'sum'
        )

        # Assert
        self.assertEqual(aggregated_result.data['obj1']['virtual_size'], 20)
        self.assertEqual(aggregated_result.data['obj1']['RSS'], 20)
        self.assertEqual(aggregated_result.data['obj2']['virtual_size'], 50)
        self.assertEqual(aggregated_result.data['obj2']['RSS'], 30)
        self.assertEqual(
            aggregated_result.probe_result_config.system_probe_name,
            "Showmap_sum",
        )

if __name__ == '__main__':
    unittest.main()
