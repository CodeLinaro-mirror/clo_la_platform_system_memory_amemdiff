import unittest
from unittest.mock import patch, MagicMock
from adb import Adb, AdbError, prompt_for_device_serial

class AdbTest(unittest.TestCase):

    def setUp(self):
        # Reset cached paths before each test
        # pylint: disable=protected-access
        Adb._adb_path = None
        Adb._fastboot_path = None

    @patch('subprocess.run')
    def test_find_executable_in_path(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        # pylint: disable=protected-access
        path = Adb._find_executable('adb')
        self.assertEqual(path, 'adb')
        mock_run.assert_called_once_with(
            ['which', 'adb'], capture_output=True, check=True, text=True)

    @patch('subprocess.run', side_effect=AdbError)
    @patch('os.path.isfile', return_value=True)
    @patch('os.access', return_value=True)
    @patch('os.environ.get', return_value="test_user")
    @patch('builtins.input', return_value='y')
    def test_find_executable_standard_path(
        self,
        _mock_input,
        _mock_environ,
        _mock_access,
        _mock_isfile,
        _mock_run,
    ):
        # pylint: disable=protected-access
        path = Adb._find_executable('adb')
        self.assertIn('/Android/Sdk/platform-tools/adb', path)

    @patch('subprocess.run', side_effect=AdbError)
    @patch('os.path.isfile', side_effect=[False, True])
    @patch('os.access', return_value=True)
    @patch('builtins.input', return_value='y')
    @patch('os.environ.get')
    def test_find_executable_android_host_out_path(
        self, mock_env_get, _mock_input, _mock_access, _mock_isfile, _mock_run
    ):
        def env_get(key):
            if key == 'ANDROID_HOST_OUT':
                return '/fake/android/out'
            if key == 'USER':
                return 'testuser'
            return None
        mock_env_get.side_effect = env_get
        # pylint: disable=protected-access
        path = Adb._find_executable('adb')
        self.assertEqual(path, '/fake/android/out/bin/adb')

    @patch('subprocess.run', side_effect=AdbError)
    @patch('os.path.isfile', side_effect=[False, True, True])
    @patch('os.access', return_value=True)
    @patch('builtins.input', return_value='/custom/path/adb')
    def test_find_executable_prompt_path(
        self, _mock_input, _mock_access, _mock_isfile, _mock_run):
        # pylint: disable=protected-access
        path = Adb._find_executable('adb')
        self.assertEqual(path, '/custom/path/adb')

    @patch('adb.Adb._find_executable', side_effect=['/fake/adb', '/fake/fastboot'])
    def test_adb_lazy_path_resolution(self, mock_find):
        adb = Adb()
        self.assertIsNone(Adb._adb_path)
        self.assertIsNone(Adb._fastboot_path)

        with patch('subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            adb.adb_command(['shell', 'ls'], serial='test_serial')
            self.assertEqual(Adb._adb_path, '/fake/adb')
            mock_find.assert_any_call('adb')

        with patch('subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            adb.fastboot_command(['devices'])
            self.assertEqual(Adb._fastboot_path, '/fake/fastboot')
            mock_find.assert_any_call('fastboot')

    @patch('adb.Adb._find_executable', return_value='adb')
    @patch('subprocess.run')
    def test_adb_command(self, mock_run, _mock_find):
        adb = Adb()
        adb.adb_command(['shell', 'ls'], serial='test_serial')
        mock_run.assert_called_once_with(
            ['adb', '-s', 'test_serial', 'shell', 'ls'],
            capture_output=True, check=True, text=True
        )

    @patch('adb.Adb._find_executable', return_value='adb')
    @patch('subprocess.run')
    def test_root_already_root(self, mock_run, _mock_find):
        adb = Adb()
        mock_run.return_value = MagicMock(
            returncode=0, stdout='adbd is already running as root')
        adb.root(serial='test_serial')
        self.assertEqual(mock_run.call_count, 1)
        mock_run.assert_called_once_with(
            ['adb', '-s', 'test_serial', 'root'],
            capture_output=True, check=False, text=True
        )

    @patch('adb.Adb._find_executable', return_value='adb')
    @patch('subprocess.run')
    def test_root_restarting(self, mock_run, _mock_find):
        adb = Adb()
        mock_run.return_value = MagicMock(
            returncode=0, stdout='restarting adbd as root')
        adb.root(serial='test_serial')
        self.assertEqual(mock_run.call_count, 2)
        mock_run.assert_any_call(
            ['adb', '-s', 'test_serial', 'root'],
            capture_output=True, check=False, text=True
        )
        mock_run.assert_any_call(
            ['adb', '-s', 'test_serial', 'wait-for-device'],
            capture_output=True, check=True, text=True
        )

    @patch(
        'adb.Adb.list_devices',
        return_value={'emulator-5554': {'page_size': '4096'}},
    )
    @patch('builtins.input', return_value='1')
    def test_prompt_for_serial(self, _mock_input, _mock_list_devices):
        serial = prompt_for_device_serial()
        self.assertEqual(serial, 'emulator-5554')

if __name__ == '__main__':
    unittest.main()
