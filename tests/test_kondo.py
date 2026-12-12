from engine.kondo_runner import find_kondo_binary, get_default_projects_dir


def test_find_kondo_binaries():
    cli_path = find_kondo_binary(ui=False)
    ui_path = find_kondo_binary(ui=True)

    assert cli_path is not None, "kondo.exe should be found"
    assert ui_path is not None, "kondo-ui.exe should be found"


def test_get_default_projects_dir():
    target = get_default_projects_dir()
    assert target is not None
    assert len(target) > 0

