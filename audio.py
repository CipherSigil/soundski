import subprocess


def get_sinks() -> list[dict]:
    result = subprocess.run(
        ["pactl", "list", "sinks", "short"],
        capture_output=True, text=True, check=True,
    )
    sinks = []
    for line in result.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 5:
            sinks.append({
                "pactl_name": parts[1],
                "description": parts[1],
                "state": parts[4],
            })
    return sinks


def get_sink_inputs() -> list[str]:
    result = subprocess.run(
        ["pactl", "list", "sink-inputs", "short"],
        capture_output=True, text=True, check=True,
    )
    ids = []
    for line in result.stdout.splitlines():
        parts = line.split("\t")
        if parts and parts[0].strip():
            ids.append(parts[0].strip())
    return ids


def set_default_sink(pactl_name: str) -> None:
    subprocess.run(
        ["pactl", "set-default-sink", pactl_name],
        check=True,
    )


def move_all_streams(pactl_name: str) -> None:
    for input_id in get_sink_inputs():
        subprocess.run(
            ["pactl", "move-sink-input", input_id, pactl_name],
            check=False,
        )


def switch_to(pactl_name: str) -> None:
    set_default_sink(pactl_name)
    move_all_streams(pactl_name)
