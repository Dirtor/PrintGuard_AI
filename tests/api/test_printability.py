"""Printability report: four user-facing questions, not a single score."""

from services.api.ml.printability import analyze_printability

PLA_PRINTER = {
    "display_name": "Bambu Lab A1",
    "build_volume_x": 256,
    "build_volume_y": 256,
    "build_volume_z": 256,
    "supported_materials": ["pla", "petg"],
    "enclosure": False,
}

SMALL_PRINTER = {
    "display_name": "Tiny Bed",
    "build_volume_x": 220,
    "build_volume_y": 220,
    "build_volume_z": 250,
    "supported_materials": ["pla"],
    "enclosure": False,
}


def _geom(**overrides):
    data = {
        "bbox_mm": [0.0, 0.0, 0.0, 20.0, 20.0, 20.0],
        "extents_mm": [20.0, 20.0, 20.0],
        "bed_contact_mm2": 400.0,
        "overhang_ratio": 0.0,
        "min_extent_mm": 20.0,
        "volume_reliable": True,
        "triangle_count": 12,
    }
    data.update(overrides)
    return data


def test_simple_part_on_matching_printer_is_print_directly():
    report = analyze_printability(_geom(), material="pla", printer=PLA_PRINTER)

    assert report["verdict"] == "print_directly"
    assert report["verdict_label"] == "建议直接打印"
    assert report["success"]["likelihood"] == "high"
    assert report["success"]["likelihood_label"] == "文件级成功可能性较高"
    assert report["success"]["estimate_low"] == 80
    assert report["success"]["estimate_high"] == 90
    assert report["success"]["confidence"] == "medium"
    assert report["success"]["confidence_label"] == "中等"
    assert report["failure_reasons"] == []
    assert report["actions"] == []


def test_model_larger_than_printer_is_not_recommended():
    report = analyze_printability(
        _geom(
            bbox_mm=[0, 0, 0, 300, 300, 300],
            extents_mm=[300, 300, 300],
            bed_contact_mm2=90_000.0,
            min_extent_mm=300.0,
        ),
        material="pla",
        printer=SMALL_PRINTER,
    )

    assert report["verdict"] == "not_recommended"
    assert report["verdict_label"] == "当前配置不建议打印"
    assert report["success"]["likelihood"] == "low"
    codes = [item["code"] for item in report["failure_reasons"]]
    assert "printer_too_small" in codes
    assert any(item["label"] == "当前打印机尺寸不足" for item in report["failure_reasons"])
    assert any(item["label"] == "换用更合适的打印机或材料" for item in report["actions"])


def test_small_bed_contact_recommends_brim_and_slower_first_layer():
    report = analyze_printability(
        _geom(
            bbox_mm=[0, 0, 0, 8, 8, 60],
            extents_mm=[60, 8, 8],
            bed_contact_mm2=64.0,
            min_extent_mm=8.0,
        ),
        material="pla",
        printer=PLA_PRINTER,
    )

    assert report["verdict"] == "modify_then_print"
    assert report["verdict_label"] == "建议修改后打印"
    codes = [item["code"] for item in report["failure_reasons"]]
    assert "small_bed_contact" in codes
    assert any(item["label"] == "底部接触面积太小" for item in report["failure_reasons"])
    action_labels = [item["label"] for item in report["actions"]]
    assert "增加Brim" in action_labels
    assert "降低首层速度" in action_labels


def test_large_overhang_recommends_supports():
    report = analyze_printability(
        _geom(overhang_ratio=0.22),
        material="pla",
        printer=PLA_PRINTER,
    )

    assert report["verdict"] == "modify_then_print"
    codes = [item["code"] for item in report["failure_reasons"]]
    assert "large_overhang" in codes
    assert any(item["label"] == "某处悬垂过大" for item in report["failure_reasons"])
    assert any(item["label"] == "开启支撑" for item in report["actions"])


def test_thin_wall_is_flagged():
    report = analyze_printability(
        _geom(
            bbox_mm=[0, 0, 0, 40, 30, 0.8],
            extents_mm=[40, 30, 0.8],
            bed_contact_mm2=1200.0,
            min_extent_mm=0.8,
        ),
        material="pla",
        printer=PLA_PRINTER,
    )

    codes = [item["code"] for item in report["failure_reasons"]]
    assert "thin_wall" in codes
    assert any(item["label"] == "模型存在薄壁" for item in report["failure_reasons"])
    assert any(item["label"] == "改变摆放方向" for item in report["actions"])


def test_unsupported_material_and_open_frame_abs_are_mismatch():
    report = analyze_printability(
        _geom(),
        material="abs",
        printer=PLA_PRINTER,
    )

    codes = [item["code"] for item in report["failure_reasons"]]
    assert "material_mismatch" in codes
    assert any(item["label"] == "材料与机器结构不匹配" for item in report["failure_reasons"])
    assert any(item["label"] == "换用更合适的打印机或材料" for item in report["actions"])


def test_part_that_fits_only_after_rotation_recommends_reorient():
    report = analyze_printability(
        _geom(
            bbox_mm=[0, 0, 0, 230, 50, 50],
            extents_mm=[230, 50, 50],
            bed_contact_mm2=11_500.0,
            min_extent_mm=50.0,
        ),
        material="pla",
        printer=SMALL_PRINTER,
    )

    codes = [item["code"] for item in report["failure_reasons"]]
    assert "printer_too_small" not in codes
    assert any(item["label"] == "改变摆放方向" for item in report["actions"])
    assert report["verdict"] == "modify_then_print"


def test_missing_geometry_lowers_confidence():
    report = analyze_printability({}, material="pla", printer=PLA_PRINTER)

    assert report["success"]["confidence"] == "low"
    assert report["success"]["confidence_label"] == "低"
