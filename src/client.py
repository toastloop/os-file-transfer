import os
import sys
import socket

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from lib import params
from src import archive

DEFAULT_PORT = 50001


def write_message(fd, message):
    os.write(fd, (message + '\n').encode('utf-8'))

def create_client_socket(server_host, server_port):
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((server_host, server_port))
    return client_socket

def send_archive(client_socket, archive_path):
    archive_name = os.path.basename(archive_path)
    archive_name_bytes = archive_name.encode('utf-8')
    client_socket.sendall(archive.encode_int(len(archive_name_bytes)))
    client_socket.sendall(archive_name_bytes)

    archive_fd = os.open(archive_path, os.O_RDONLY)
    try:
        while True:
            chunk = os.read(archive_fd, 4096)
            if not chunk:
                break
            client_socket.sendall(chunk)
    finally:
        os.close(archive_fd)


def parse_args(argv):
    switches_var_defaults = (
        (('-s', '--server'), 'server', 'localhost'),
        (('-p', '--port'), 'port', DEFAULT_PORT),
        (('-?', '--usage'), 'usage', False),
    )
    params.argv = list(argv)
    param_map = params.parseParams(switches_var_defaults)
    if param_map['usage']:
        params.usage()
    return param_map

def main():
    args = parse_args(sys.argv)
    
    archive_path = 'data.arc'
    if args.get('files') and len(args['files']) > 0:
        archive_path = args['files'][0]
    
    if not os.path.isfile(archive_path):
        write_message(2, f"Error: Archive file '{archive_path}' does not exist.")
        return 1

    try:
        client_socket = create_client_socket(args['server'], int(args['port']))
    except (socket.error, ConnectionRefusedError) as error:
        write_message(2, f"Error: Failed to connect to {args['server']}:{args['port']}: {error}")
        return 1

    try:
        send_archive(client_socket, archive_path)
        write_message(1, f"Sent archive '{archive_path}' to {args['server']}:{args['port']}")
    except Exception as error:
        write_message(2, f"Error: Failed to send archive: {error}")
        return 1
    finally:
        client_socket.close()
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        write_message(2, f"Error: {e}")
        sys.exit(1)