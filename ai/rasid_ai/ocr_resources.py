"""Apply Linux resource limits inside the isolated OCR worker."""

import resource


def apply_resource_limits(*, memory_bytes: int, cpu_seconds: int):
    for value in (memory_bytes, cpu_seconds):
        if type(value) is not int or value <= 0:
            raise ValueError("Invalid worker resource limit.")

    resource.setrlimit(
        resource.RLIMIT_AS, (memory_bytes, memory_bytes)
    )
    resource.setrlimit(
        resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds)
    )
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
