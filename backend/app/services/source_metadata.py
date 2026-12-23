def source_metadata(chunk: dict) -> dict:
    """Return available, well-formed optional source fields."""
    metadata = chunk.get("metadata")
    if not isinstance(metadata, dict):
        return {}

    fields = {}
    filename = metadata.get("filename")
    if isinstance(filename, str) and filename.strip():
        fields["filename"] = filename

    scope = metadata.get("access_scope")
    if scope in ("company", "department"):
        fields["access_scope"] = scope

    department_name = metadata.get("department_name")
    if isinstance(department_name, str) and department_name.strip():
        fields["department_name"] = department_name

    for key in ("total_pages", "chunk_index"):
        value = metadata.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            fields[key] = value
    return fields
