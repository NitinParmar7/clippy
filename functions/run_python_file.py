import os
import subprocess

schema_run_python_file = {
    "type": "function",
    "function": {
        "name": "run_python_file",
        "description": "execute the provided python file relative to the working directory, optionally with arguments",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "file which needs to be executed, relative to working directory",
                },
                "args": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "optional arguments python script needs to execute. takes list of string",
                },
            },
            "required": ["file_path"],
        },
    },
}


def run_python_file(
    working_directory: str, file_path: str, args: list[str] | None = None
) -> str:
    try:
        working_dir_abs = os.path.abspath(working_directory)
        target_file = os.path.normpath(os.path.join(working_dir_abs, file_path))
        valid_target_dir = (
            os.path.commonpath([working_dir_abs, target_file]) == working_dir_abs
        )

        if not valid_target_dir:
            return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
        elif not os.path.isfile(target_file):
            return f'Error: "{file_path}" does not exist or is not a regular file'
        elif not target_file.endswith(".py"):
            return f'Error: "{file_path}" is not a Python file'
        elif args is not None and not (
            isinstance(args, list) and all(isinstance(a, str) for a in args)
        ):
            return f"Error: expected list of string but found {type(args).__name__}"
        command = ["python", target_file]
        if args:
            command.extend(args)
        result = subprocess.run(
            command,
            check=False,
            cwd=working_dir_abs,
            capture_output=True,
            text=True,
            timeout=30,
        )
        output: list[str] = []
        if result.returncode != 0:
            output.append(f"Process exited with code {result.returncode}")
        if not result.stdout and not result.stderr:
            output.append("No output produced")
        if result.stdout:
            output.append(f"STDOUT:\n{result.stdout}")
        if result.stderr:
            output.append(f"STDERR:\n{result.stderr}")
        return "\n".join(output)
    except Exception as e:  # noqa: BLE001
        return f"Error: executing Python file: {e}"
