def normalize_name(name: str) -> str:
    """Normalize a user-supplied name and reject empty inputs."""
    normalized = " ".join(name.split())
    if not normalized:
        raise ValueError("name must not be empty")
    return normalized


def greeting(name: str) -> str:
    return f"Hello, {normalize_name(name)}!"
