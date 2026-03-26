import os
import sys
import socket
import threading

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from lib import params
from src import archive

DEFAULT_PORT = 50001
clientThreads = {}
clientThreadsLock = threading.Lock()


def write_message(fd, message):
    os.write(fd, (message + '\n').encode('utf-8'))

def create_server_socket(port):
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind(('', port))
    server_socket.listen(1)
    return server_socket


def recv_exact(sock, size):
    data = b''
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise EOFError("Unexpected end of stream")
        data += chunk
    return data

def handle_client_connection(client_socket):
    try:
        archive_name_length_data = recv_exact(client_socket, 4)
        archive_name_length = archive.decode_int(archive_name_length_data)
        if archive_name_length <= 0:
            raise ValueError("Invalid archive name length")

        archive_name_data = recv_exact(client_socket, archive_name_length)
        archive_name = archive_name_data.decode('utf-8')

        archive_fd = os.open(archive_name, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        try:
            while True:
                chunk = client_socket.recv(4096)
                if not chunk:
                    break
                archive.write_exact(archive_fd, chunk)
        finally:
            os.close(archive_fd)

        if not archive.is_archive(archive_name):
            os.remove(archive_name)
            raise ValueError("Received file is not a valid archive")

        write_message(1, f"Received and validated archive: {archive_name}")
    finally:
        client_socket.close()

def handle_client_thread(client_socket, addr):
    write_message(1, f"Accepted connection from {addr}")
    try:
        handle_client_connection(client_socket)
    except Exception as error:
        write_message(2, f"Client {addr} failed: {error}")


def reap_completed_threads():
    with clientThreadsLock:
        completed = [
            thread
            for thread in clientThreads.keys()
            if not thread.is_alive()
        ]
        for thread in completed:
            del clientThreads[thread]
        write_message(1, f"Currently {len(clientThreads)} clients")

def parse_args(argv):
    switches_var_defaults = (
        (('-l', '--listenPort'), 'listenPort', DEFAULT_PORT),
        (('-?', '--usage'), 'usage', False),
    )
    params.argv = list(argv)
    param_map = params.parseParams(switches_var_defaults)
    if param_map['usage']:
        params.usage()
    return param_map

def main():
    args = parse_args(sys.argv)
    server_socket = create_server_socket(int(args['listenPort']))
    write_message(1, f"Server listening on port {args['listenPort']}...")

    try:
        while True:
            client_socket, addr = server_socket.accept()
            thread = threading.Thread(target=handle_client_thread, args=(client_socket, addr), daemon=True)
            thread.start()
            with clientThreadsLock:
                clientThreads[thread] = addr
            reap_completed_threads()
    finally:
        server_socket.close()

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        write_message(2, f"Error: {e}")
        sys.exit(1)