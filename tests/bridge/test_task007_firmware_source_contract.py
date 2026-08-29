"""Source-level guards for the narrow TASK-007 readiness framing fix."""

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
MAIN = ROOT / "firmware" / "task007_fast_demo" / "main" / "main.c"


def test_boot_path_has_no_unsolicited_ready():
    source = MAIN.read_text(encoding="utf-8")
    app_main = source[source.index("void app_main(void)") :]
    assert "emit_ready(" not in app_main


def test_get_ready_is_the_only_ready_call_site():
    source = MAIN.read_text(encoding="utf-8")
    handler = source[source.index("static void handle_line") : source.index("void app_main")]
    ready_branch = handler.index("command.cmd == WQ_CMD_GET_READY")
    ready_emit = handler.index("emit_ready(", ready_branch)
    fsm_call = handler.index("wq_fsm_begin_quest", ready_emit)
    assert ready_branch < ready_emit < fsm_call
    ready_calls = re.findall(r"(?<![A-Za-z0-9_])emit_ready\(", source)
    assert len(ready_calls) == 2  # definition + GET_READY call


def test_all_application_jsonl_uses_common_writer():
    source = MAIN.read_text(encoding="utf-8")
    assert "printf(" not in source
    assert "puts(" not in source
    assert "fwrite(" not in source
    assert "xTaskCreate" not in source
