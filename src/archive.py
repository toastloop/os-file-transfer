import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from lib import params

def read_exact(fd, size):
    data = b''
    while len(data) < size:
        chunk = os.read(fd, size - len(data))
        if not chunk:
            raise EOFError("Unexpected end of file")
        data += chunk
    return data
def write_exact(fd, data):
    total_written = 0
    while total_written < len(data):
        written = os.write(fd, data[total_written:])
        if written <= 0:
            raise OSError("Write operation failed")
        total_written += written


def write_message(fd, message):
    write_exact(fd, message.encode('utf-8') + b'\n')


def encode_int(value):
    return value.to_bytes(4, byteorder='big')


def decode_int(data):
    return int.from_bytes(data, byteorder='big')

def create_checksum(file_path):
    file_fd = os.open(file_path, os.O_RDONLY)
    try:
        checksum = 0
        while True:
            chunk = os.read(file_fd, 4096)
            if not chunk:
                break
            checksum = (checksum + sum(chunk)) % (1 << 32)
        return checksum
    finally:        
        os.close(file_fd)

def create_archive(archive_name, file_list):
    archive_fd = os.open(
        archive_name,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
        0o644,
    )
    try:
        for file_path in file_list:
            if not os.path.isfile(file_path):
                write_message(2, f"Warning: {file_path} is not a valid file. Skipping.")
                continue
            file_name = os.path.basename(file_path)
            file_name_bytes = file_name.encode('utf-8')
            file_size = os.path.getsize(file_path)
            write_exact(archive_fd, encode_int(len(file_name_bytes)))
            write_exact(archive_fd, file_name_bytes)
            write_exact(archive_fd, encode_int(file_size))

            file_fd = os.open(file_path, os.O_RDONLY)
            file_checksum = 0
            try:
                while True:
                    chunk = os.read(file_fd, 4096)
                    if not chunk:
                        break
                    write_exact(archive_fd, chunk)
                    file_checksum = (file_checksum + sum(chunk)) % (1 << 32)
                write_exact(archive_fd, encode_int(file_checksum))
            finally:
                os.close(file_fd)
    finally:
        os.close(archive_fd)


def extract_archive(archive_name, output_dir):
    archive_fd = os.open(archive_name, os.O_RDONLY)
    try:
        while True:
            try:
                name_length_data = read_exact(archive_fd, 4)
            except EOFError:
                break
            name_length = decode_int(name_length_data)
            file_name = read_exact(archive_fd, name_length).decode('utf-8')
            file_size = decode_int(read_exact(archive_fd, 4))
            output_path = os.path.join(output_dir, file_name)

            output_fd = os.open(
                output_path,
                os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
                0o644,
            )
            try:
                remaining = file_size
                while remaining > 0:
                    chunk_size = min(4096, remaining)
                    chunk = read_exact(archive_fd, chunk_size)
                    write_exact(output_fd, chunk)
                    remaining -= len(chunk)
                checksum = create_checksum(output_path)
                expected_checksum = decode_int(read_exact(archive_fd, 4))
                if checksum != expected_checksum:
                    write_message(2, f"Warning: Checksum mismatch for {file_name}. File may be corrupted.")
            finally:
                os.close(output_fd)
    finally:
        os.close(archive_fd)


def validate_archive(archive_name):
    archive_fd = os.open(archive_name, os.O_RDONLY)
    try:
        while True:
            try:
                name_length_data = read_exact(archive_fd, 4)
            except EOFError:
                break
            name_length = decode_int(name_length_data)
            read_exact(archive_fd, name_length).decode('utf-8')
            file_size = decode_int(read_exact(archive_fd, 4))
            new_checksum = 0
            remaining = file_size
            while remaining > 0:
                chunk_size = min(4096, remaining)
                chunk = read_exact(archive_fd, chunk_size)
                new_checksum = (new_checksum + sum(chunk)) % (1 << 32)
                remaining -= len(chunk)
            file_checksum = decode_int(read_exact(archive_fd, 4))
            if new_checksum != file_checksum:
                raise ValueError(f"Checksum mismatch for file in archive")
            if file_size < 0:
                raise ValueError("Invalid file size in archive")
            if name_length < 0:
                raise ValueError("Invalid file name length in archive")
            
    finally:
        os.close(archive_fd)


def check_archive(archive_name):
    try:
        validate_archive(archive_name)
        write_message(1, 'Archive is valid.')
    except (EOFError, OSError, UnicodeDecodeError, OverflowError, ValueError) as error:
        write_message(2, f'Archive is invalid: {error}')


def is_archive(archive_name):
    try:
        validate_archive(archive_name)
        return True
    except Exception:
        return False


def write_usage():
    write_message(2, 'Usage:')
    write_message(2, '  archive.py --create <archive-file> <file1> [file2 ...]')
    write_message(2, '  archive.py --extract <archive-file> --output <output-dir>')


def parse_args(argv):
    switches_var_defaults = (
        (('--create', '-c'), 'create_archive_name', '__MISSING__'),
        (('--extract', '-x'), 'extract_archive_name', '__MISSING__'),
        (('--output', '-o'), 'output_dir', '__MISSING__'),
    )

    params.argv = list(argv)
    try:
        parsed = params.parseParams(switches_var_defaults)
    except SystemExit as error:
        raise ValueError('Invalid command-line arguments.') from error

    create_archive_name = parsed.get('create_archive_name', '__MISSING__')
    extract_archive_name = parsed.get('extract_archive_name', '__MISSING__')
    output_dir = parsed.get('output_dir', '__MISSING__')
    create_files = parsed.get('files', [])

    has_create = create_archive_name != '__MISSING__'
    has_extract = extract_archive_name != '__MISSING__'
    has_output = output_dir != '__MISSING__'

    if has_create == has_extract:
        raise ValueError('Specify exactly one mode: --create or --extract.')

    if has_create:
        if has_output:
            raise ValueError('--output can only be used with --extract.')
        if not create_files:
            raise ValueError('Provide at least one input file for --create.')
        return ('create', create_archive_name, create_files, None)

    if has_extract:
        if create_files:
            raise ValueError('--extract does not accept input file list arguments.')
        if not has_output:
            raise ValueError('--extract requires --output <output-dir>.')
        return ('extract', extract_archive_name, None, output_dir)

    raise ValueError('No mode provided.')


def main(argv):
    try:
        mode, archive_name, file_list, output_dir = parse_args(argv)
    except ValueError as error:
        write_message(2, f'Error: {error}')
        write_usage()
        return 2

    try:
        if mode == 'create':
            create_archive(archive_name, file_list)
            write_message(1, f'Created archive: {archive_name}')
            return 0

        if not os.path.isdir(output_dir):
            os.makedirs(output_dir, exist_ok=True)
        extract_archive(archive_name, output_dir)
        write_message(1, f'Extracted archive to: {output_dir}')
        return 0
    except (OSError, EOFError, ValueError, UnicodeDecodeError, OverflowError) as error:
        write_message(2, f'Error: {error}')
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))