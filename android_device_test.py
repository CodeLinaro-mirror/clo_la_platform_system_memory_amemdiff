import unittest
import textwrap
import sqlite3
import threading
from unittest.mock import patch, MagicMock, call

from android_device import AndroidDevice
from run_config import RunConfig
from adb import AdbError

class AndroidDeviceTest(unittest.TestCase):
    def setUp(self):
        self.db_lock = threading.Lock()
        self.db_connection = sqlite3.connect(":memory:")
        self.progress_updater = MagicMock()
        self.logger = MagicMock()

    def tearDown(self):
        self.db_connection.close()

    def test_serial_setter_and_page_size(self):
        mock_adb = MagicMock()
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="16384\n"),
            MagicMock(stdout="test_fingerprint\n"),
        ]

        device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.db_connection,
            serial="test_serial",
            device_name="test_device_name",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        self.assertEqual(device.serial, "test_serial")
        self.assertEqual(device.page_size, 16384)
        self.assertEqual(device.build_fingerprint, "test_fingerprint")

        expected_calls = [
            call(["shell", "getconf", "PAGESIZE"], serial="test_serial"),
            call(["shell", "getprop", "ro.build.fingerprint"], serial="test_serial"),
        ]
        mock_adb.adb_command.assert_has_calls(expected_calls)

    # pylint: disable=unused-argument
    @patch("android_device.time.sleep")
    def test_reboot_records_logcat(self, mock_sleep):
        """Tests that logcat is recorded after reboot."""
        mock_adb = MagicMock()
        logcat_reboot_output = textwrap.dedent("""\
        [    0.000000] OF: reserved mem: 0x00000000dda10000..0x00000000dda1ffff (64 KiB) nomap non-reusable log_itmon
        [    0.000000] OF: reserved mem: 0x00000000dda20000..0x00000000de01ffff (6144 KiB) nomap non-reusable log_s2d_extract
        [    0.000000] OF: reserved mem: 0x00000000e0000000..0x00000000e37fffff (57344 KiB) nomap non-reusable sec_pt
        """)
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="16384\n"),
            MagicMock(stdout="some.test.build.fingerprint"),
            MagicMock(stdout=logcat_reboot_output),
        ]
        device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.db_connection,
            serial="test_serial",
            device_name="test_device_name",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        device.record_logcat_logs()

        self.assertEqual(device.post_boot_logcat_log, logcat_reboot_output)

    @patch("android_device.time.sleep")
    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial.process")
    @patch(
        "runnables.apply_device_configs.runnable_apply_device_configs.process")
    @patch("runnables.run_workload.runnable_run_workload.process")
    @patch("runnables.run_workload.runnable_run_workload.post_process")
    @patch("runnables.run_system_probe.runnable_run_system_probe.process")
    def test_fetch_and_store_memory_data_workflow(
        self,
        _mock_run_probe,
        _mock_workload_post,
        _mock_workload_process,
        mock_apply_configs,
        mock_prompt_serial,
        mock_sleep,
    ):
        mock_adb = MagicMock()
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="16384\n"),
            MagicMock(stdout="test_fingerprint\n"),
            MagicMock(), # for reboot
            MagicMock(), # for wait-for-device
            MagicMock(), # for adb root
            MagicMock(), # for wait-for-device
        ]
        device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.db_connection,
            serial="test_serial",
            device_name="test_device_name",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )
        run_config = RunConfig(
            workloads=[],
            runs_per_workload=1,
            system_probes=[],
            device_configs=[],
            num_reboots=1,
            cli_flags=MagicMock(),
            database_connection=self.db_connection,
            db_lock=self.db_lock,
        )

        device.fetch_and_store_memory_data(run_config)

        mock_prompt_serial.assert_called_once()
        mock_apply_configs.assert_called_once()
        self.assertEqual(mock_adb.root.call_count, 2)
    # pylint: enable=unused-argument

    @patch("android_device.time.sleep")
    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial.process")
    @patch(
        "runnables.apply_device_configs.runnable_apply_device_configs.process")
    @patch("runnables.run_workload.runnable_run_workload.process")
    @patch("runnables.run_workload.runnable_run_workload.post_process")
    @patch("runnables.run_system_probe.runnable_run_system_probe.process")
    def test_fetch_and_store_memory_data_progress_updates(
        self,
        _mock_run_probe,
        _mock_workload_post,
        _mock_workload_process,
        _mock_apply_configs,
        _mock_prompt_serial,
        _mock_sleep,
    ):
        mock_adb = MagicMock()
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="16384\n"),
            MagicMock(stdout="test_fingerprint\n"),
            MagicMock(), # reboot
            MagicMock(), # wait-for-device
            MagicMock(), # logcat
        ]

        device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.db_connection,
            serial="test_serial",
            device_name="test_device_name",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        run_config = RunConfig(
            workloads=[],
            runs_per_workload=1,
            system_probes=[],
            device_configs=[],
            num_reboots=1,
            cli_flags=MagicMock(),
            database_connection=self.db_connection,
            db_lock=self.db_lock,
        )

        device.fetch_and_store_memory_data(run_config)

        expected_progress_calls = [
            call(1, "[test_device_name] Starting analysis", 0, 2),
            call(
                1,
                "[test_device_name] Preparing for analysis by rebooting the"
                " device. Reboot 1 of 1.",
                0,
                2,
            ),
            call(
                1,
                "[test_device_name] Reboot complete. Waiting for device to"
                " settle (300s).",
                1,
                2,
            ),
            call(1, "[test_device_name] Done.", 2, 2),
        ]
        self.progress_updater.update.assert_has_calls(expected_progress_calls)

    @patch("android_device.time.sleep")
    @patch("builtins.input", return_value="")
    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial.process")
    @patch(
        "runnables.apply_device_configs.runnable_apply_device_configs.process")
    @patch("runnables.run_workload.runnable_run_workload.process")
    @patch("runnables.run_workload.runnable_run_workload.post_process")
    @patch("runnables.run_system_probe.runnable_run_system_probe.process")
    def test_fetch_and_store_memory_data_root_failure_logs_error(
        self,
        _mock_run_probe,
        _mock_workload_post,
        _mock_workload_process,
        _mock_apply_configs,
        _mock_prompt_serial,
        _mock_input,
        _mock_sleep,
    ):
        mock_adb = MagicMock()
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="16384\n"),
            MagicMock(stdout="test_fingerprint\n"),
            MagicMock(), # reboot
            MagicMock(), # wait-for-device
            MagicMock(), # logcat
        ]
        mock_adb.root.side_effect = [None, AdbError("device offline"), None]

        device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.db_connection,
            serial="test_serial",
            device_name="test_device_name",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        run_config = RunConfig(
            workloads=[],
            runs_per_workload=1,
            system_probes=[],
            device_configs=[],
            num_reboots=1,
            cli_flags=MagicMock(),
            database_connection=self.db_connection,
            db_lock=self.db_lock,
        )

        device.fetch_and_store_memory_data(run_config)

        self.logger.error.assert_called_once_with(
            "Failed to set root after reboot: device offline"
        )

    @patch("android_device.time.sleep")
    @patch("builtins.input", return_value="")
    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial.process")
    @patch(
        "runnables.apply_device_configs.runnable_apply_device_configs.process")
    @patch("runnables.run_workload.runnable_run_workload.process")
    @patch("runnables.run_workload.runnable_run_workload.post_process")
    @patch("runnables.run_system_probe.runnable_run_system_probe.process")
    def test_fetch_and_store_memory_data_root_failure_prompts_user(
        self,
        _mock_run_probe,
        _mock_workload_post,
        _mock_workload_process,
        _mock_apply_configs,
        _mock_prompt_serial,
        mock_input,
        _mock_sleep,
    ):
        mock_adb = MagicMock()
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="16384\n"),
            MagicMock(stdout="test_fingerprint\n"),
            MagicMock(), # reboot
            MagicMock(), # wait-for-device
            MagicMock(), # logcat
        ]
        mock_adb.root.side_effect = [None, AdbError("device offline"), None]

        device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.db_connection,
            serial="test_serial",
            device_name="test_device_name",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        run_config = RunConfig(
            workloads=[],
            runs_per_workload=1,
            system_probes=[],
            device_configs=[],
            num_reboots=1,
            cli_flags=MagicMock(),
            database_connection=self.db_connection,
            db_lock=self.db_lock,
        )

        device.fetch_and_store_memory_data(run_config)

        mock_input.assert_called_once_with(
            "Please check device connection and press Enter to retry..."
        )

    @patch("android_device.time.sleep")
    @patch("builtins.input", return_value="")
    @patch(
        "runnables.prompt_device_serial.runnable_prompt_device_serial.process")
    @patch(
        "runnables.apply_device_configs.runnable_apply_device_configs.process")
    @patch("runnables.run_workload.runnable_run_workload.process")
    @patch("runnables.run_workload.runnable_run_workload.post_process")
    @patch("runnables.run_system_probe.runnable_run_system_probe.process")
    def test_fetch_and_store_memory_data_root_retry_succeeds(
        self,
        _mock_run_probe,
        _mock_workload_post,
        _mock_workload_process,
        _mock_apply_configs,
        _mock_prompt_serial,
        _mock_input,
        _mock_sleep,
    ):
        mock_adb = MagicMock()
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="16384\n"),
            MagicMock(stdout="test_fingerprint\n"),
            MagicMock(), # reboot
            MagicMock(), # wait-for-device
            MagicMock(), # logcat
        ]
        # 1st call (in record_logcat_logs): success
        # 2nd call (in loop): fails
        # 3rd call (in loop retry): success
        mock_adb.root.side_effect = [None, AdbError("device offline"), None]

        device = AndroidDevice(
            db_lock=self.db_lock,
            db_connection=self.db_connection,
            serial="test_serial",
            device_name="test_device_name",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        run_config = RunConfig(
            workloads=[],
            runs_per_workload=1,
            system_probes=[],
            device_configs=[],
            num_reboots=1,
            cli_flags=MagicMock(),
            database_connection=self.db_connection,
            db_lock=self.db_lock,
        )

        device.fetch_and_store_memory_data(run_config)

        self.assertEqual(mock_adb.root.call_count, 3)

    def test_record_device_details_in_sqlite_db(self):
        """Tests that device details are correctly written to the SQLite DB."""
        mock_adb = MagicMock()
        mock_adb.adb_command.side_effect = [
            MagicMock(stdout="4096\n"),
            MagicMock(stdout="test_fingerprint\n"),
        ]

        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_connection.cursor.return_value = mock_cursor

        AndroidDevice(
            db_lock=MagicMock(),
            db_connection=mock_connection,
            serial="test_serial",
            device_name="test_device_name",
            adb=mock_adb,
            progress_updater=self.progress_updater,
            device_index=1,
            logger=self.logger,
        )

        mock_connection.cursor.assert_called_once()
        create_table_call = call(
            """\
                CREATE TABLE IF NOT EXISTS device_details (
                    id INTEGER PRIMARY KEY,
                    device_name TEXT NOT NULL,
                    serial TEXT,
                    page_size INTEGER,
                    build_fingerprint TEXT
                )""")

        insert_call = call(
            """\
                INSERT INTO device_details (
                    device_name,
                    serial,
                    page_size,
                    build_fingerprint
                ) VALUES (?, ?, ?, ?)
                """,
            ("test_device_name", "test_serial", 4096, "test_fingerprint")
        )
        mock_cursor.execute.assert_has_calls([create_table_call, insert_call])
        mock_connection.commit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
