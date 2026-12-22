from config.source_registry import SOURCES


def get_source_snapshot() -> list[dict]:
    return [record.as_dict() for record in SOURCES.values()]
