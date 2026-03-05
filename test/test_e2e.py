#!/usr/bin/env python3
import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))
import shutil
import tempfile
import traceback
import archiver

def run_tests():
    test_dir = tempfile.mkdtemp()
    print(f"Running tests in {test_dir}...")
    try:
        source_dir = os.path.join(test_dir, 'src')
        out_dir = os.path.join(test_dir, 'out')
        os.makedirs(source_dir)
        os.makedirs(out_dir)

        # Create source files
        f1_content = b'Content of file 1\n'
        f2_content = b'Content of file 2\n'

        with open(os.path.join(source_dir, 'file1.txt'), 'wb') as f:
            f.write(f1_content)
        with open(os.path.join(source_dir, 'file2.txt'), 'wb') as f:
            f.write(f2_content)

        archive_path = os.path.join(test_dir, 'test.archive')

        # 1. Archive
        print("-> Archiving files...")
        archive_fd = os.open(archive_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
        
        # Change dir so relative paths are archived
        original_cwd = os.getcwd()
        os.chdir(source_dir)
        try:
            archiver.archive(archive_fd, ['file1.txt', 'file2.txt'])
        finally:
            os.chdir(original_cwd)
            os.close(archive_fd)

        # 2. Extract
        print("-> Extracting files...")
        extract_fd = os.open(archive_path, os.O_RDONLY)
        try:
            archiver.extract(extract_fd, out_dir)
        finally:
            os.close(extract_fd)

        # 3. Verify
        print("-> Verifying Output...")
        
        extracted_f1 = os.path.join(out_dir, 'file1.txt')
        if not os.path.exists(extracted_f1):
            print("ERROR: file1.txt not extracted!")
        else:
            with open(extracted_f1, 'rb') as f:
                data = f.read()
                if data != f1_content:
                    print(f"ERROR: file1.txt content mismatch. Expected: {f1_content}, Got: {data}")
                else:
                    print("SUCCESS: file1.txt matches.")

        extracted_f2 = os.path.join(out_dir, 'file2.txt')
        if not os.path.exists(extracted_f2):
            print("ERROR: file2.txt not extracted!")
        else:
            with open(extracted_f2, 'rb') as f:
                data = f.read()
                if data != f2_content:
                    print(f"ERROR: file2.txt content mismatch. Expected: {f2_content}, Got: {data}")
                else:
                    print("SUCCESS: file2.txt matches.")

    except Exception as e:
        print(f"Unhandled exception during test:")
        traceback.print_exc()
    finally:
        # Clean up
        shutil.rmtree(test_dir)
        print("Test cleanup finished.")

if __name__ == '__main__':
    run_tests()
