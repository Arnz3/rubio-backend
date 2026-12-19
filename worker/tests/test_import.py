import importlib.util


def test_workspace_packages_resolvable() -> None:
    """De worker ziet de API en de face-engine via de uv-workspace."""
    import face_engine
    import rubio_worker  # noqa: F401

    assert hasattr(face_engine, "FaceEngine")
    # rubio_api niet importeren: dat leest meteen de DB-config uit de omgeving.
    assert importlib.util.find_spec("rubio_api") is not None
