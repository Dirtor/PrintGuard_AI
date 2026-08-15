from services.api.app.services.printer_profiles import (
    get_printer,
    list_printers,
    resolve_print_params,
)


def test_catalog_includes_requested_families():
    ids = {p["id"] for p in list_printers()}
    assert "bambu-lab-p1s" in ids
    assert "bambu-lab-a1" in ids
    assert "bambu-lab-a1-mini" in ids
    assert "bambu-lab-x1-carbon" in ids
    assert "creality-ender-3" in ids
    assert "creality-ender-3-v3-se" in ids
    assert "creality-ender-3-v3-ke" in ids
    assert "creality-k1c" in ids
    assert any(i.startswith("anycubic-kobra") for i in ids)
    assert any(i.startswith("elegoo-neptune") for i in ids)
    assert len(ids) >= 16


def test_resolve_p1s_pla():
    result = resolve_print_params("bambu-lab-p1s", "pla")
    params = result.print_params
    assert result.material_recommended is True
    assert result.warnings == []
    assert params.material == "pla"
    assert params.layer_height == 0.2
    assert params.print_speed == 200
    assert params.nozzle_temperature == 210
    assert params.bed_temperature == 60
    assert params.fan_speed == 100
    assert params.wall_thickness == 2
    assert params.infill_density == 20


def test_resolve_a1_mini_clamps_bed_for_petg():
    result = resolve_print_params("bambu-lab-a1-mini", "petg")
    assert result.print_params.bed_temperature <= 80
    assert result.print_params.material == "petg"
    assert result.material_recommended is True


def test_a1_allows_abs_with_warnings():
    result = resolve_print_params("bambu-lab-a1", "abs")
    assert result.print_params.material == "abs"
    assert result.material_recommended is False
    assert result.print_params.bed_temperature == 90
    assert result.print_params.fan_speed <= 20
    assert any("not in the manufacturer's recommended list" in w for w in result.warnings)
    assert any("enclosure" in w.lower() for w in result.warnings)


def test_get_printer():
    p = get_printer("creality-k1c")
    assert p["enclosure"] is True
    assert p["build_volume_x"] == 220
