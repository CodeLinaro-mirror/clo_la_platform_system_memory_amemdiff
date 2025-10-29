import unittest
from unittest.mock import patch, MagicMock, call

from android_device import AndroidDevice
from run_config import RunConfig

class AndroidDeviceTest(unittest.TestCase):

    @patch('android_device.Adb')
    def test_serial_setter_and_page_size(self, mock_adb):
        mock_adb_instance = mock_adb.return_value
        mock_adb_instance.adb_command.side_effect = [
            MagicMock(stdout='16384\n'),
            MagicMock(stdout='test_fingerprint\n'),
        ]

        device = AndroidDevice()
        device.serial = 'test_serial'

        self.assertEqual(device.serial, 'test_serial')
        self.assertEqual(device.page_size, 16384)
        self.assertEqual(device.build_fingerprint, 'test_fingerprint')

        mock_adb.assert_called_once_with('test_serial')
        expected_calls = [
            call(['shell', 'getconf', 'PAGESIZE']),
            call(['shell', 'getprop', 'ro.build.fingerprint']),
        ]
        mock_adb_instance.adb_command.assert_has_calls(expected_calls)

    # pylint: disable=too-many-positional-arguments
    @patch("time.sleep")
    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial."
        "RunnablePromptDeviceSerial.process")
    @patch(
        "runnables.apply_device_configs.runnable_apply_device_configs."
        "RunnableApplyDeviceConfigs.process")
    @patch(
        "runnables.run_workload.runnable_run_workload."
        "RunnableRunWorkload.process")
    @patch(
        "runnables.run_workload.runnable_run_workload."
        "RunnableRunWorkload.post_process")
    @patch(
        "runnables.run_system_probe.runnable_run_system_probe."
        "RunnableRunSystemProbe.process")
    @patch(
        "runnables.calculate_result_data_across_runs."
        "runnable_calculate_result_data_across_runs."
        "RunnableCalculateResultDataAcrossRuns.process")
    @patch("android_device.Adb")
    def test_get_results_workflow(
        self,
        mock_adb,
        mock_calc_results,
        _mock_run_probe,
        _mock_workload_post,
        _mock_workload_process,
        mock_apply_configs,
        mock_prompt_serial,
        mock_time_sleep,
    ):
        mock_adb_instance = mock_adb.return_value
        mock_adb_instance.adb_command.side_effect = [
            MagicMock(stdout='16384\n'),
            MagicMock(stdout='test_fingerprint\n'),
            MagicMock(), # for reboot
        ]

        device = AndroidDevice(
            serial="test_serial", device_name="test_device_name")
        run_config = RunConfig(
            workloads=[],
            runs_per_workload=1,
            system_probes=[],
            device_configs=[],
            num_reboots=1,
            cli_flags=MagicMock(),
        )

        results = device.get_results(run_config)

        self.assertIsNotNone(results)
        mock_prompt_serial.assert_called_once()
        mock_apply_configs.assert_called_once()
        mock_calc_results.assert_called_once()
        mock_time_sleep.assert_called_once_with(300)
        mock_adb_instance.root.assert_called_once()
        mock_adb_instance.adb_command.assert_any_call(['reboot'], check=False)


if __name__ == "__main__":
    unittest.main()
