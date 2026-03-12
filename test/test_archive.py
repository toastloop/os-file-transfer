import os
import sys
import tempfile
import unittest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from src import archive


class ArchiveTests(unittest.TestCase):
    def test_round_trip_create_extract_and_validate(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source_dir = os.path.join(temp_dir, 'src_files')
            output_dir = os.path.join(temp_dir, 'out_files')
            os.makedirs(source_dir, exist_ok=True)
            os.makedirs(output_dir, exist_ok=True)

            file_a = os.path.join(source_dir, 'a.txt')
            file_b = os.path.join(source_dir, 'b.bin')

            with open(file_a, 'wb') as handle:
                handle.write(b'hello world\n')
            with open(file_b, 'wb') as handle:
                handle.write(bytes(range(256)) * 8)

            archive_path = os.path.join(temp_dir, 'data.arc')
            archive.create_archive(archive_path, [file_a, file_b])

            self.assertTrue(archive.is_archive(archive_path))
            archive.extract_archive(archive_path, output_dir)

            extracted_a = os.path.join(output_dir, 'a.txt')
            extracted_b = os.path.join(output_dir, 'b.bin')
            self.assertTrue(os.path.isfile(extracted_a))
            self.assertTrue(os.path.isfile(extracted_b))

            with open(file_a, 'rb') as expected, open(extracted_a, 'rb') as actual:
                self.assertEqual(expected.read(), actual.read())
            with open(file_b, 'rb') as expected, open(extracted_b, 'rb') as actual:
                self.assertEqual(expected.read(), actual.read())

    def test_is_archive_false_after_corruption(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            source_file = os.path.join(temp_dir, 'source.txt')
            archive_path = os.path.join(temp_dir, 'data.arc')

            with open(source_file, 'wb') as handle:
                handle.write(b'checksum target payload')

            archive.create_archive(archive_path, [source_file])
            self.assertTrue(archive.is_archive(archive_path))

            fd = os.open(archive_path, os.O_RDWR)
            try:
                file_size = os.path.getsize(archive_path)
                os.lseek(fd, file_size - 1, os.SEEK_SET)
                last_byte = os.read(fd, 1)
                os.lseek(fd, file_size - 1, os.SEEK_SET)
                os.write(fd, bytes([last_byte[0] ^ 0x01]))
            finally:
                os.close(fd)

            self.assertFalse(archive.is_archive(archive_path))

    def test_parse_args_create_and_extract(self):
        create_result = archive.parse_args(['--create', 'bundle.arc', 'f1.txt', 'f2.txt'])
        self.assertEqual(create_result, ('create', 'bundle.arc', ['f1.txt', 'f2.txt'], None))

        extract_result = archive.parse_args(['--extract', 'bundle.arc', '--output', 'out'])
        self.assertEqual(extract_result, ('extract', 'bundle.arc', None, 'out'))

    def test_parse_args_rejects_invalid_mode_combinations(self):
        with self.assertRaises(ValueError):
            archive.parse_args([])

        with self.assertRaises(ValueError):
            archive.parse_args(['--create', 'bundle.arc'])

        with self.assertRaises(ValueError):
            archive.parse_args(['--extract', 'bundle.arc'])

        with self.assertRaises(ValueError):
            archive.parse_args(['--create', 'a.arc', 'f1', '--extract', 'b.arc'])


if __name__ == '__main__':
    unittest.main()
