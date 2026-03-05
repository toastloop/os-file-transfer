#!/usr/bin/env python3
import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from lib import params

BUFFER_SIZE = 65536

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
        if written is None:
            raise IOError("Write operation failed")
        total_written += written

def encode_int(value, size=4):
    return value.to_bytes(size, byteorder='big')

def decode_int(data):
    return int.from_bytes(data, byteorder='big')

def write_header(fd, path):
    path_bytes = path.encode('utf-8')
    file_size = os.path.getsize(path)
    write_exact(fd, encode_int(len(path_bytes), 4))
    write_exact(fd, path_bytes)
    write_exact(fd, encode_int(file_size, 8))

def read_header(fd):
    path_length = decode_int(read_exact(fd, 4))
    path_bytes = read_exact(fd, path_length)
    file_size = decode_int(read_exact(fd, 8))
    return path_bytes.decode('utf-8'), file_size

def write_file(fd, path):
    write_header(fd, path)
    f = os.open(path, os.O_RDONLY)
    while True:
        chunk = os.read(f, BUFFER_SIZE)
        if not chunk:
            break
        write_exact(fd, chunk)
    os.close(f)

def read_file(fd, output_dir):
    path, file_size = read_header(fd)
    output_path = os.path.join(output_dir, path)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    f = os.open(output_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o666)
    try:
        bytes_read = 0
        while bytes_read < file_size:
            remaining = file_size - bytes_read
            chunk_size = min(BUFFER_SIZE, remaining)
            chunk = os.read(fd, chunk_size)
            if not chunk:
                raise EOFError("Unexpected end of file while reading file data")
            os.write(f, chunk)
            bytes_read += len(chunk)
    finally:
        os.close(f)

def archive(fd, files):
    for path in files:
        write_file(fd, path)

def extract(fd, output_dir):
    while True:
        try:
            read_file(fd, output_dir)
        except EOFError:
            break

def main():
    params.progName = "archiver"
    args = params.parseParams([
        (["-a", "--archive"], "archive", False),
        (["-x", "--extract"], "extract", False),
        (["-o", "--output"], "output_dir", "output"),
    ])
    
    if args.get('archive'):
        archive(1, args.get('files', []))
    elif args.get('extract'):
        extract(0, args.get('output_dir'))
    else:
        params.usage()

if __name__ == "__main__":
    main()