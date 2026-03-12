#!/usr/bin/env python3
import os
import sys


def write_out(message):
    os.write(1, (message + "\n").encode("utf-8"))


def write_err(message):
    os.write(2, (message + "\n").encode("utf-8"))


def run_command(command):
    status = os.system(command)
    if status != 0:
        raise RuntimeError(f"Command failed with status {status}: {command}")


def build_python_command(python_exec, args):
    quoted = '"' + python_exec.replace('"', '\\"') + '"'
    return quoted + " " + " ".join(args)


def main():
    venv_dir = ".venv"
    if len(sys.argv) > 1:
        venv_dir = sys.argv[1]

    project_root = os.path.abspath(os.path.dirname(__file__))
    venv_path = os.path.join(project_root, venv_dir)

    if os.path.isdir(venv_path):
        write_out(f"Virtual environment already exists at: {venv_path}")
    else:
        write_out(f"Creating virtual environment at: {venv_path}")
        create_venv_cmd = build_python_command(sys.executable, ["-m", "venv", '"' + venv_path + '"'])
        run_command(create_venv_cmd)

    if os.name == "nt":
        venv_python = os.path.join(venv_path, "Scripts", "python.exe")
        activate_hint = f"{venv_dir}\\Scripts\\activate"
    else:
        venv_python = os.path.join(venv_path, "bin", "python")
        activate_hint = f"source {venv_dir}/bin/activate"

    write_out("Upgrading pip in the virtual environment...")
    upgrade_pip_cmd = build_python_command(venv_python, ["-m", "pip", "install", "--upgrade", "pip"])
    run_command(upgrade_pip_cmd)

    write_out("Setup complete.")
    write_out("Activate the environment:")
    write_out(f"  {activate_hint}")
    write_out("Run tests:")
    write_out(f"  {venv_python} -m unittest discover -s test -p 'test_*.py' -v")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        write_err(f"Setup failed: {error}")
        sys.exit(1)
