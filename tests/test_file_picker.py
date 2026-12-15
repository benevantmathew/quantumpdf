import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch


from quantumpdf import file_picker


class PickerTest(unittest.TestCase):
    def setUp(self):
        self.picker = file_picker

    def zenity(self, status, stdout):
        lookup = patch.object(self.picker.shutil, 'which', return_value='/test/bin/zenity')
        run = patch.object(self.picker.subprocess, 'run', return_value=subprocess.CompletedProcess([], status, stdout))
        self.addCleanup(lookup.stop)
        self.addCleanup(run.stop)
        lookup.start()
        return run.start()

    def test_single_has_title_and_preserves_whitespace(self):
        run = self.zenity(0, '/data/a space \n')
        self.assertEqual(self.picker.askopenfilename(title='Test picker', initialdir='/data'), '/data/a space ')
        self.assertEqual(run.call_args.args[0], ['/test/bin/zenity', '--file-selection', '--title=Test picker', '--filename=/data/'])

    def test_multiple_paths_keep_pipe_spaces_and_order(self):
        run = self.zenity(0, '/data/a | b.csv\x1f/data/ c.csv\n')
        paths = self.picker.askopenfilenames(filetypes=[('CSV', '*.csv'), ('All files', '*.*')])
        self.assertEqual(paths, ('/data/a | b.csv', '/data/ c.csv'))
        args = run.call_args.args[0]
        self.assertIn('--multiple', args)
        self.assertIn('--separator=\x1f', args)
        self.assertIn('--file-filter=CSV | *.csv', args)
        self.assertIn('--file-filter=All files | *', args)

    def test_folder_uses_directory_mode(self):
        run = self.zenity(0, '/data/a directory\n')
        self.assertEqual(self.picker.askdirectory(), '/data/a directory')
        self.assertIn('--directory', run.call_args.args[0])

    def test_save_applies_default_extension(self):
        run = self.zenity(0, '/some/new-file\n')
        self.assertEqual(self.picker.asksaveasfilename(defaultextension='.pdf'), '/some/new-file.pdf')
        self.assertIn('--save', run.call_args.args[0])

    def test_appended_extension_requires_overwrite_confirmation(self):
        with tempfile.TemporaryDirectory() as d:
            base = os.path.join(d, 'document')
            with open(base + '.pdf', 'w'):
                pass
            self.zenity(0, base + '\n')
            with patch.object(self.picker.messagebox, 'askyesno', return_value=False) as confirm:
                self.assertEqual(self.picker.asksaveasfilename(defaultextension='.pdf'), '')
            confirm.assert_called_once()

    def test_cancel_does_not_launch_second_dialog(self):
        self.zenity(1, '')
        with patch.object(self.picker.filedialog, 'askopenfilenames') as fallback:
            self.assertEqual(self.picker.askopenfilenames(), ())
            fallback.assert_not_called()

    def test_missing_executable_falls_back_to_tk(self):
        with patch.object(self.picker.shutil, 'which', return_value=None), patch.object(
            self.picker.filedialog, 'askdirectory', return_value='/tk/folder'
        ) as fallback:
            self.assertEqual(self.picker.askdirectory(title='Pick folder'), '/tk/folder')
            fallback.assert_called_once_with(title='Pick folder')


if __name__ == '__main__':
    unittest.main()