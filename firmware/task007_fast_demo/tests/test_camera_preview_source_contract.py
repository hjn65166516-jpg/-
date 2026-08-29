from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def source(name: str) -> str:
    return (ROOT / "main" / name).read_text(encoding="utf-8")


def test_capture_rejects_non_rgb565_before_visitor() -> None:
    camera = source("camera_demo.c")
    format_gate = camera.index("fb->format != PIXFORMAT_RGB565")
    visitor = camera.index("visitor(fb->buf")
    assert format_gate < visitor
    assert "WQ_CAPTURE_FORMAT_MISMATCH" in camera


def test_preview_uses_same_visitor_frame_without_recapture() -> None:
    preview = source("camera_preview.c")
    main = source("main.c")
    assert "esp_camera_fb_get" not in preview
    assert "camera_preview_render_frame(\n            data, len, width, height" in main
    assert "wq_green_verify_rgb565_mapped(\n        data, len, width, height" in main
    assert "wq_camera_color_diag_compute(data, len, width, height" in main


def test_lcd_submits_only_persistent_framebuffer() -> None:
    lcd = source("lcd_demo.c")
    draw = lcd[lcd.index("esp_err_t lcd_demo_draw_rgb565_frame") :]
    assert "wq_rgb565_to_lcd_be(frame, len, mapping, s_framebuffer, len)" in draw
    assert "esp_lcd_panel_draw_bitmap(s_panel" in draw
    assert "s_framebuffer);" in draw
    assert "frame);" not in draw


def test_thresholds_remain_frozen() -> None:
    verifier = source("green_verifier.h")
    assert "#define WQ_GREEN_MIN_LEVEL         72U" in verifier
    assert "#define WQ_GREEN_MIN_DOMINANCE     24U" in verifier
    assert "#define WQ_GREEN_MIN_SPREAD        32U" in verifier
    assert "#define WQ_GREEN_FAIL_THRESHOLD_BP     800U" in verifier
    assert "#define WQ_GREEN_SUCCESS_THRESHOLD_BP 2500U" in verifier
