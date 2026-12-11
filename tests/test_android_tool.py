import json
import os
import subprocess
from pathlib import Path

import responses

# Import tool functions directly (not via registry)
from tools.android_tool import (
    android_shell,
    android_ping,
    android_read_screen,
    android_tap,
    android_tap_text,
    android_type,
    android_swipe,
    android_open_app,
    android_press_key,
    android_screenshot,
    android_scroll,
    android_wait,
    android_get_apps,
    android_current_app,
    android_setup,
    android_clipboard_read,
    android_clipboard_write,
    android_notifications,
    android_long_press,
    android_drag,
    android_describe_node,
    android_screen_hash,
    android_macro,
    android_location,
    android_send_sms,
    android_call,
    android_events,
    android_event_stream,
    android_screen_record,
    android_mic_record,
    android_mic_stop,
    android_mic_status,
    android_mic_fetch,
    android_usb_devices,
    android_usb_connections,
    android_usb_authorize,
    android_usb_connect,
    android_usb_disconnect,
    android_usb_bulk_transfer,
    android_usb_control_transfer,
    android_read_widgets,
    android_media,
    android_search_contacts,
    android_send_intent,
    android_broadcast,
    android_speak,
    android_speak_stop,
    android_find_nodes,
    android_diff_screen,
    android_pinch,
    _SCHEMAS,
    _HANDLERS,
)


class TestSchemas:
    def test_all_50_tools_have_schemas(self):
        assert len(_SCHEMAS) == 50

    def test_all_50_tools_have_handlers(self):
        assert len(_HANDLERS) == 50

    def test_schema_names_match_handler_names(self):
        assert set(_SCHEMAS.keys()) == set(_HANDLERS.keys())

    def test_all_schemas_have_required_fields(self):
        for name, schema in _SCHEMAS.items():
            assert "name" in schema, f"{name} missing 'name'"
            assert "description" in schema, f"{name} missing 'description'"
            assert "parameters" in schema, f"{name} missing 'parameters'"


class TestCodeQuality:
    def test_no_unused_relay_imports_in_setup(self):
        """Verify android_setup only imports what it uses from android_relay."""
        import inspect
        import tools.android_tool as mod

        source = inspect.getsource(mod.android_setup)
        # is_relay_running was imported but never used — should not appear
        assert "is_relay_running" not in source, (
            "is_relay_running is imported but unused in android_setup"
        )
        # These should be present (used functions)
        assert "start_relay" in source
        assert "is_phone_connected" in source

    def test_plugin_copy_registers_all_tools_without_device_specific_values(self):
        import runpy
        from pathlib import Path

        plugin_path = Path(__file__).parents[1] / "hermes-android-plugin" / "android_tool.py"
        plugin_source = plugin_path.read_text(encoding="utf-8")
        plugin = runpy.run_path(str(plugin_path))

        assert len(plugin["_SCHEMAS"]) == 50
        assert set(plugin["_SCHEMAS"]) == set(plugin["_HANDLERS"])
        assert ("scp " + "-P") not in plugin_source


class TestPing:
    @responses.activate
    def test_ping_success(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/ping",
            json={"status": "ok", "accessibilityService": True, "version": "0.1.0"},
        )
        result = json.loads(android_ping())
        assert result["status"] == "ok"
        assert result["bridge"]["accessibilityService"] is True

    @responses.activate
    def test_ping_failure(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/ping",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_ping())
        assert result["status"] == "error"


class TestReadScreen:
    @responses.activate
    def test_read_screen(self, bridge_url):
        tree = [{"nodeId": "n1", "text": "Hello", "clickable": True}]
        responses.add(
            responses.GET,
            f"{bridge_url}/screen",
            json={"tree": tree, "count": 1},
        )
        result = json.loads(android_read_screen())
        assert result["tree"][0]["text"] == "Hello"

    @responses.activate
    def test_read_screen_with_bounds(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/screen",
            json={"tree": [], "count": 0},
        )
        result = json.loads(android_read_screen(include_bounds=True))
        assert "tree" in result

    @responses.activate
    def test_read_screen_filters_system_ui_by_default(self, bridge_url):
        # Issue #34: System UI must be excluded by default for token efficiency.
        responses.add(
            responses.GET,
            f"{bridge_url}/screen",
            json={"tree": [], "count": 0},
        )
        json.loads(android_read_screen())
        assert "system_ui=false" in responses.calls[0].request.url

    @responses.activate
    def test_read_screen_includes_system_ui_when_requested(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/screen",
            json={"tree": [], "count": 0},
        )
        json.loads(android_read_screen(include_system_ui=True))
        assert "system_ui=true" in responses.calls[0].request.url


class TestTap:
    @responses.activate
    def test_tap_by_coordinates(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/tap",
            json={"success": True, "message": "Tapped (100, 200)"},
        )
        result = json.loads(android_tap(x=100, y=200))
        assert result["success"] is True

    @responses.activate
    def test_tap_by_node_id(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/tap",
            json={"success": True, "message": "Tapped node n1"},
        )
        result = json.loads(android_tap(node_id="n1"))
        assert result["success"] is True

    def test_tap_no_args(self):
        result = json.loads(android_tap())
        assert "error" in result


class TestTapText:
    @responses.activate
    def test_tap_text(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/tap_text",
            json={"success": True, "message": "Tapped 'Continue'"},
        )
        result = json.loads(android_tap_text("Continue"))
        assert result["success"] is True

    @responses.activate
    def test_tap_text_exact(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/tap_text",
            json={"success": True},
        )
        result = json.loads(android_tap_text("OK", exact=True))
        assert result["success"] is True


class TestType:
    @responses.activate
    def test_type_text(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/type",
            json={"success": True, "message": "Typed text"},
        )
        result = json.loads(android_type("hello world"))
        assert result["success"] is True

    @responses.activate
    def test_type_clear_first(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/type",
            json={"success": True},
        )
        result = json.loads(android_type("new text", clear_first=True))
        assert result["success"] is True


class TestSwipe:
    @responses.activate
    def test_swipe(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/swipe",
            json={"success": True, "message": "Swiped up (medium)"},
        )
        result = json.loads(android_swipe("up"))
        assert result["success"] is True

    @responses.activate
    def test_swipe_long(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/swipe",
            json={"success": True},
        )
        result = json.loads(android_swipe("down", distance="long"))
        assert result["success"] is True


class TestOpenApp:
    @responses.activate
    def test_open_app(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/open_app",
            json={"success": True, "message": "Opening com.ubercab"},
        )
        result = json.loads(android_open_app("com.ubercab"))
        assert result["success"] is True


class TestPressKey:
    @responses.activate
    def test_press_key(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/press_key",
            json={"success": True, "message": "Pressed back"},
        )
        result = json.loads(android_press_key("back"))
        assert result["success"] is True


class TestScreenshot:
    @responses.activate
    def test_screenshot(self, bridge_url):
        import base64

        valid_png = base64.b64encode(b"\x89PNG\r\n\x1a\n").decode()
        responses.add(
            responses.GET,
            f"{bridge_url}/screenshot",
            json={"image": valid_png, "width": 1080, "height": 1920},
        )
        result = android_screenshot()
        assert "Screenshot captured" in result
        assert "1080x1920" in result


class TestScroll:
    @responses.activate
    def test_scroll(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/scroll",
            json={"success": True},
        )
        result = json.loads(android_scroll("down"))
        assert result["success"] is True

    @responses.activate
    def test_scroll_with_node(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/scroll",
            json={"success": True},
        )
        result = json.loads(android_scroll("up", node_id="scroll_view_1"))
        assert result["success"] is True


class TestWait:
    @responses.activate
    def test_wait_found(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/wait",
            json={"success": True, "message": "Element found"},
        )
        result = json.loads(android_wait(text="Loading complete"))
        assert result["success"] is True

    @responses.activate
    def test_wait_timeout(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/wait",
            json={"success": False, "message": "Timeout"},
        )
        result = json.loads(android_wait(text="Never appears", timeout_ms=1000))
        assert result["success"] is False


class TestGetApps:
    @responses.activate
    def test_get_apps(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/apps",
            json={
                "apps": [{"packageName": "com.ubercab", "label": "Uber"}],
                "count": 1,
            },
        )
        result = json.loads(android_get_apps())
        assert result["count"] == 1


class TestCurrentApp:
    @responses.activate
    def test_current_app(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/current_app",
            json={"package": "com.ubercab", "className": "MainActivity"},
        )
        result = json.loads(android_current_app())
        assert result["package"] == "com.ubercab"


class TestSetup:
    @responses.activate
    def test_setup_saves_config(self, monkeypatch, tmp_path):
        """android_setup saves pairing code via Hermes config API or session env (never writes raw .env)."""
        import sys

        monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
        monkeypatch.setitem(sys.modules, "hermes_cli", None)
        monkeypatch.setitem(sys.modules, "hermes_cli.config", None)
        monkeypatch.setattr("tools.android_tool._get_public_ip", lambda: "1.2.3.4")
        monkeypatch.setattr("tools.android_relay.start_relay", lambda **kwargs: None)
        monkeypatch.setattr("tools.android_relay.is_phone_connected", lambda: False)
        result = json.loads(android_setup("ABC123"))
        assert result["status"] == "ok"
        assert os.environ.get("ANDROID_BRIDGE_TOKEN") == "ABC123"
        assert "localhost" in os.environ.get("ANDROID_BRIDGE_URL", "")
        assert not (tmp_path / ".hermes" / ".env").exists()

    @responses.activate
    def test_setup_uses_hermes_config_save_env_value_when_available(self, monkeypatch):
        """Inside Hermes, android_setup persists credentials via hermes_cli.config.save_env_value."""
        import sys
        import types

        saved = {}
        fake_cli = types.ModuleType("hermes_cli")
        fake_cli.__path__ = []
        fake_cfg = types.ModuleType("hermes_cli.config")
        fake_cfg.save_env_value = lambda k, v: saved.__setitem__(k, v)
        monkeypatch.setitem(sys.modules, "hermes_cli", fake_cli)
        monkeypatch.setitem(sys.modules, "hermes_cli.config", fake_cfg)
        monkeypatch.setattr("tools.android_tool._get_public_ip", lambda: "1.2.3.4")
        monkeypatch.setattr("tools.android_relay.start_relay", lambda **kwargs: None)
        monkeypatch.setattr("tools.android_relay.is_phone_connected", lambda: False)

        result = json.loads(android_setup("XYZ789"))
        assert result["status"] == "ok"
        assert saved["ANDROID_BRIDGE_TOKEN"] == "XYZ789"
        assert saved["ANDROID_BRIDGE_URL"] == "http://localhost:8766"
        assert saved["ANDROID_RELAY_PORT"] == "8766"


class TestSecretScopeResolution:
    """Catalog Rule 11: read credentials via agent.secret_scope.get_secret(),
    falling back to os.environ only when running standalone outside Hermes,
    and never reading ~/.hermes/.env directly."""

    def test_reads_credentials_from_hermes_secret_scope(self, monkeypatch):
        import sys
        import types
        from tools import android_tool

        monkeypatch.delenv("ANDROID_BRIDGE_TOKEN", raising=False)
        monkeypatch.delenv("ANDROID_BRIDGE_URL", raising=False)

        secrets = {
            "ANDROID_BRIDGE_TOKEN": "SCOPED_TOKEN",
            "ANDROID_BRIDGE_URL": "http://10.0.0.5:8766",
            "ANDROID_RELAY_PORT": "9001",
            "ANDROID_BRIDGE_TIMEOUT": "12",
        }
        fake_agent = types.ModuleType("agent")
        fake_agent.__path__ = []
        fake_scope = types.ModuleType("agent.secret_scope")
        fake_scope.get_secret = lambda key, default=None: secrets.get(key, default)
        monkeypatch.setitem(sys.modules, "agent", fake_agent)
        monkeypatch.setitem(sys.modules, "agent.secret_scope", fake_scope)

        assert android_tool._bridge_token() == "SCOPED_TOKEN"
        assert android_tool._bridge_url() == "http://10.0.0.5:8766"
        assert android_tool._relay_port() == 9001
        assert android_tool._timeout() == 12.0

    def test_standalone_falls_back_to_os_environ_without_reading_dotenv(self, monkeypatch, tmp_path):
        import sys
        from tools import android_tool

        monkeypatch.setitem(sys.modules, "agent", None)
        monkeypatch.setitem(sys.modules, "agent.secret_scope", None)
        monkeypatch.delenv("ANDROID_BRIDGE_TOKEN", raising=False)
        monkeypatch.delenv("ANDROID_BRIDGE_URL", raising=False)

        env_file = tmp_path / ".env"
        env_file.write_text("ANDROID_BRIDGE_TOKEN=FROM_DOTENV\nANDROID_BRIDGE_URL=http://1.2.3.4:8766\n")
        monkeypatch.setenv("HERMES_HOME", str(tmp_path))

        # Must NOT read .env directly (Catalog Rule 11)
        assert android_tool._bridge_token() is None
        assert android_tool._bridge_url() == "http://localhost:8766"

        # Standalone os.environ fallback works
        monkeypatch.setenv("ANDROID_BRIDGE_TOKEN", "FROM_ENV")
        assert android_tool._bridge_token() == "FROM_ENV"

    def test_plugin_manifest_declares_all_50_tools_and_plugin_data_dir(self, monkeypatch, tmp_path):
        import re
        import sys
        import types
        from tools import android_tool

        manifest_text = (Path(__file__).parents[1] / "hermes-android-plugin" / "plugin.yaml").read_text(
            encoding="utf-8"
        )
        declared = set(re.findall(r"^\s*-\s+(android_[a-z0-9_]+)\s*$", manifest_text, flags=re.MULTILINE))
        assert declared == set(_SCHEMAS.keys())
        assert len(declared) == 50

        fake_plugins = types.ModuleType("plugins")
        fake_plugins.__path__ = []
        fake_storage = types.ModuleType("plugins.plugin_storage")
        data_root = tmp_path / "plugin-data" / "hermes-android"
        data_root.mkdir(parents=True)
        fake_storage.plugin_data_dir = lambda name: data_root
        monkeypatch.setitem(sys.modules, "plugins", fake_plugins)
        monkeypatch.setitem(sys.modules, "plugins.plugin_storage", fake_storage)

        assert android_tool._plugin_data_dir() == data_root
        assert android_tool._media_dir() == str(data_root / "media")


class TestClipboardRead:
    @responses.activate
    def test_clipboard_read(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/clipboard",
            json={"success": True, "message": "Clipboard read", "data": "Hello world"},
        )
        result = json.loads(android_clipboard_read())
        assert result["success"] is True
        assert result["data"] == "Hello world"

    @responses.activate
    def test_clipboard_read_empty(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/clipboard",
            json={"success": True, "message": "Clipboard is empty", "data": ""},
        )
        result = json.loads(android_clipboard_read())
        assert result["success"] is True
        assert result["data"] == ""

    @responses.activate
    def test_clipboard_read_failure(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/clipboard",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_clipboard_read())
        assert "error" in result


class TestClipboardWrite:
    @responses.activate
    def test_clipboard_write(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/clipboard",
            json={"success": True, "message": "Copied to clipboard", "data": "Hello"},
        )
        result = json.loads(android_clipboard_write("Hello"))
        assert result["success"] is True

    @responses.activate
    def test_clipboard_write_failure(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/clipboard",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_clipboard_write("test"))
        assert "error" in result


class TestNotifications:
    @responses.activate
    def test_notifications(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/notifications",
            json={
                "notifications": [
                    {
                        "packageName": "com.whatsapp",
                        "title": "John",
                        "text": "Hey!",
                        "timestamp": 1700000000000,
                    }
                ],
                "count": 1,
                "listenerActive": True,
            },
        )
        result = json.loads(android_notifications())
        assert result["count"] == 1
        assert result["notifications"][0]["packageName"] == "com.whatsapp"
        assert result["listenerActive"] is True

    @responses.activate
    def test_notifications_with_since(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/notifications",
            json={"notifications": [], "count": 0, "listenerActive": True},
        )
        result = json.loads(android_notifications(since=1700000000000))
        assert result["count"] == 0

    @responses.activate
    def test_notifications_listener_inactive(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/notifications",
            json={"notifications": [], "count": 0, "listenerActive": False},
        )
        result = json.loads(android_notifications())
        assert result["listenerActive"] is False

    @responses.activate
    def test_notifications_failure(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/notifications",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_notifications())
        assert "error" in result


class TestLongPress:
    @responses.activate
    def test_long_press_by_coordinates(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/long_press",
            json={"success": True, "message": "Long pressed (100, 200) 500ms"},
        )
        result = json.loads(android_long_press(x=100, y=200))
        assert result["success"] is True

    @responses.activate
    def test_long_press_by_node(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/long_press",
            json={"success": True, "message": "Long pressed node n1"},
        )
        result = json.loads(android_long_press(node_id="n1"))
        assert result["success"] is True

    @responses.activate
    def test_long_press_custom_duration(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/long_press",
            json={"success": True},
        )
        result = json.loads(android_long_press(x=100, y=200, duration=1000))
        assert result["success"] is True

    def test_long_press_no_args(self):
        result = json.loads(android_long_press())
        assert "error" in result


class TestDrag:
    @responses.activate
    def test_drag(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/drag",
            json={"success": True, "message": "Dragged (100,200) to (300,400)"},
        )
        result = json.loads(android_drag(100, 200, 300, 400))
        assert result["success"] is True

    @responses.activate
    def test_drag_with_duration(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/drag",
            json={"success": True},
        )
        result = json.loads(android_drag(0, 0, 100, 100, duration=800))
        assert result["success"] is True

    @responses.activate
    def test_drag_failure(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/drag",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_drag(0, 0, 100, 100))
        assert "error" in result


class TestDescribeNode:
    @responses.activate
    def test_describe_node(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/describe_node",
            json={
                "success": True,
                "data": {
                    "nodeId": "n1",
                    "className": "android.widget.EditText",
                    "text": "Hello",
                    "clickable": True,
                    "editable": True,
                    "childCount": 0,
                },
            },
        )
        result = json.loads(android_describe_node("n1"))
        assert result["success"] is True
        assert result["data"]["editable"] is True

    @responses.activate
    def test_describe_node_not_found(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/describe_node",
            json={"success": False, "message": "Node not found: bad_id"},
        )
        result = json.loads(android_describe_node("bad_id"))
        assert result["success"] is False

    @responses.activate
    def test_describe_node_failure(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/describe_node",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_describe_node("n1"))
        assert "error" in result


class TestScreenHash:
    @responses.activate
    def test_screen_hash(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/screen_hash",
            json={"success": True, "data": {"hash": "abc123", "nodeCount": 42}},
        )
        result = json.loads(android_screen_hash())
        assert result["success"] is True
        assert result["data"]["hash"] == "abc123"

    @responses.activate
    def test_screen_hash_failure(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/screen_hash",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_screen_hash())
        assert "error" in result


class TestMacro:
    @responses.activate
    def test_macro_open_and_wait(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/open_app",
            json={"success": True, "message": "Opening com.ubercab"},
        )
        responses.add(
            responses.POST,
            f"{bridge_url}/wait",
            json={"success": True, "message": "Element found"},
        )
        result = json.loads(
            android_macro(
                steps=[
                    {"tool": "android_open_app", "args": {"package": "com.ubercab"}},
                    {"tool": "android_wait", "args": {"text": "Where to?"}},
                ],
                name="open_uber",
            )
        )
        assert result["success"] is True
        assert result["completed"] == 2

    @responses.activate
    def test_macro_stops_on_failure(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/tap_text",
            json={"success": False, "message": "Not found"},
        )
        result = json.loads(
            android_macro(
                steps=[
                    {"tool": "android_tap_text", "args": {"text": "nonexistent"}},
                ]
            )
        )
        assert "error" in result
        assert result["completed"] == 0

    def test_macro_unknown_tool(self):
        result = json.loads(
            android_macro(
                steps=[
                    {"tool": "android_nonexistent", "args": {}},
                ]
            )
        )
        assert "error" in result


class TestLocation:
    @responses.activate
    def test_location(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/location",
            json={
                "success": True,
                "data": {"latitude": 37.7749, "longitude": -122.4194, "accuracy": 10.0},
            },
        )
        result = json.loads(android_location())
        assert result["success"] is True
        assert result["data"]["latitude"] == 37.7749

    @responses.activate
    def test_location_failure(self, bridge_url):
        responses.add(
            responses.GET, f"{bridge_url}/location", body=ConnectionError("refused")
        )
        result = json.loads(android_location())
        assert "error" in result


class TestSendSms:
    @responses.activate
    def test_send_sms(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/send_sms",
            json={"success": True, "message": "SMS sent to +1234567890"},
        )
        result = json.loads(android_send_sms("+1234567890", "Hello!"))
        assert result["success"] is True

    @responses.activate
    def test_send_sms_failure(self, bridge_url):
        responses.add(
            responses.POST, f"{bridge_url}/send_sms", body=ConnectionError("refused")
        )
        result = json.loads(android_send_sms("+1234567890", "test"))
        assert "error" in result


class TestCall:
    @responses.activate
    def test_call(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/call",
            json={"success": True, "message": "Calling +1234567890"},
        )
        result = json.loads(android_call("+1234567890"))
        assert result["success"] is True

    @responses.activate
    def test_call_failure(self, bridge_url):
        responses.add(
            responses.POST, f"{bridge_url}/call", body=ConnectionError("refused")
        )
        result = json.loads(android_call("+1234567890"))
        assert "error" in result


class TestEvents:
    @responses.activate
    def test_events(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/events",
            json={
                "events": [
                    {
                        "eventType": "VIEW_CLICKED",
                        "text": "OK",
                        "packageName": "com.example",
                        "timestamp": 1700000000000,
                    },
                    {
                        "eventType": "WINDOW_STATE_CHANGED",
                        "className": "MainActivity",
                        "timestamp": 1700000001000,
                    },
                ],
                "count": 2,
                "streaming": True,
            },
        )
        result = json.loads(android_events())
        assert result["count"] == 2
        assert result["events"][0]["eventType"] == "VIEW_CLICKED"

    @responses.activate
    def test_events_with_since(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/events",
            json={"events": [], "count": 0, "streaming": False},
        )
        result = json.loads(android_events(since=1700000000000))
        assert result["count"] == 0

    @responses.activate
    def test_events_failure(self, bridge_url):
        responses.add(
            responses.GET, f"{bridge_url}/events", body=ConnectionError("refused")
        )
        result = json.loads(android_events())
        assert "error" in result


class TestEventStream:
    @responses.activate
    def test_enable_stream(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/events/stream",
            json={"success": True, "streaming": True},
        )
        result = json.loads(android_event_stream(True))
        assert result["streaming"] is True

    @responses.activate
    def test_disable_stream(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/events/stream",
            json={"success": True, "streaming": False},
        )
        result = json.loads(android_event_stream(False))
        assert result["streaming"] is False

    @responses.activate
    def test_stream_failure(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/events/stream",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_event_stream(True))
        assert "error" in result


class TestScreenRecord:
    @responses.activate
    def test_screen_record(self, bridge_url):
        import base64

        fake_video = base64.b64encode(b"\x00\x00\x00\x18ftypmp42").decode()
        responses.add(
            responses.POST,
            f"{bridge_url}/screen_record",
            json={
                "success": True,
                "data": {
                    "video": fake_video,
                    "width": 1080,
                    "height": 1920,
                    "durationMs": 5000,
                    "mimeType": "video/mp4",
                },
            },
        )
        result = android_screen_record()
        assert "Screen recorded" in result

    @responses.activate
    def test_screen_record_custom_duration(self, bridge_url):
        import base64

        fake_video = base64.b64encode(b"fake").decode()
        responses.add(
            responses.POST,
            f"{bridge_url}/screen_record",
            json={
                "success": True,
                "data": {
                    "video": fake_video,
                    "width": 1080,
                    "height": 1920,
                    "durationMs": 10000,
                },
            },
        )
        result = android_screen_record(duration_ms=10000)
        assert "Screen recorded" in result

    @responses.activate
    def test_screen_record_failure(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/screen_record",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_screen_record())
        assert "error" in result


class TestMicrophone:
    @responses.activate
    def test_start_recording(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/mic_start",
            json={"status": "starting", "duration": 12},
            status=202,
        )
        result = json.loads(android_mic_record(duration=12))
        assert result == {"status": "starting", "duration": 12}
        assert json.loads(responses.calls[0].request.body) == {"duration": 12}

    def test_rejects_invalid_duration_without_network_call(self):
        result = json.loads(android_mic_record(duration=1801))
        assert "error" in result

    @responses.activate
    def test_stop_recording(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/mic_stop",
            json={"status": "stopping"},
            status=202,
        )
        assert json.loads(android_mic_stop())["status"] == "stopping"

    @responses.activate
    def test_recording_status(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/mic_status",
            json={"phase": "ready", "recording": False, "latest": "recording_test.wav"},
        )
        assert json.loads(android_mic_status())["phase"] == "ready"

    @responses.activate
    def test_fetch_streams_wav_to_media_path(self, bridge_url):
        from pathlib import Path

        wav = b"RIFF" + (b"\x00" * 4) + b"WAVE" + (b"\x00" * 52)
        responses.add(
            responses.GET,
            f"{bridge_url}/mic_file",
            body=wav,
            status=200,
            headers={"Content-Type": "audio/wav", "Content-Length": str(len(wav))},
        )

        result = android_mic_fetch("recording_test.wav")
        media_path = Path(result.split("MEDIA:", 1)[1])
        try:
            assert media_path.read_bytes() == wav
            assert "name=recording_test.wav" in responses.calls[0].request.url
        finally:
            media_path.unlink(missing_ok=True)

    def test_fetch_rejects_device_paths(self):
        result = json.loads(android_mic_fetch("../recording.wav"))
        assert "error" in result


class TestShizukuShell:
    def test_runs_command_without_host_shell(self, monkeypatch):
        calls = {}

        monkeypatch.setattr(
            "tools.android_tool.shutil.which", lambda name: "/usr/bin/rish"
        )

        def fake_run(args, **kwargs):
            calls["args"] = args
            calls["kwargs"] = kwargs
            return subprocess.CompletedProcess(
                args=args,
                returncode=0,
                stdout="uid=2000(shell)\n",
                stderr="",
            )

        monkeypatch.setattr("tools.android_tool.subprocess.run", fake_run)
        result = json.loads(android_shell("id", timeout_seconds=5))

        assert calls["args"] == ["/usr/bin/rish", "-c", "id"]
        assert calls["kwargs"]["timeout"] == 5
        assert "shell" not in calls["kwargs"]
        assert result["status"] == "ok"
        assert result["exit_code"] == 0
        assert result["stdout"] == "uid=2000(shell)\n"

    def test_reports_missing_rish(self, monkeypatch):
        monkeypatch.setattr("tools.android_tool.shutil.which", lambda name: None)
        result = json.loads(android_shell("id"))
        assert "not installed" in result["error"]

    def test_rejects_invalid_timeout(self):
        result = json.loads(android_shell("id", timeout_seconds=0))
        assert "between 1 and 120" in result["error"]


class TestUsb:
    @responses.activate
    def test_lists_usb_devices(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/usb/devices",
            json={"devices": [{"deviceId": 7, "permissionGranted": False}], "count": 1},
        )
        result = json.loads(android_usb_devices())
        assert result["devices"][0]["deviceId"] == 7

    @responses.activate
    def test_lists_usb_connections(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/usb/connections",
            json={"connections": [{"connectionId": "usb-1"}], "count": 1},
        )
        assert json.loads(android_usb_connections())["count"] == 1

    @responses.activate
    def test_requests_usb_permission(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/usb/request_permission",
            json={"status": "permission_requested", "deviceId": 7},
            status=202,
        )
        result = json.loads(android_usb_authorize(7))
        assert result["status"] == "permission_requested"
        assert json.loads(responses.calls[0].request.body) == {"deviceId": 7}

    @responses.activate
    def test_connects_and_disconnects_usb_interface(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/usb/connect",
            json={"status": "connected", "connectionId": "usb-1"},
        )
        responses.add(
            responses.POST,
            f"{bridge_url}/usb/disconnect",
            json={"status": "disconnected", "connectionId": "usb-1"},
        )
        assert json.loads(android_usb_connect(7, 2))["connectionId"] == "usb-1"
        assert json.loads(responses.calls[0].request.body) == {
            "deviceId": 7,
            "interfaceId": 2,
        }
        assert json.loads(android_usb_disconnect("usb-1"))["status"] == "disconnected"

    @responses.activate
    def test_bulk_out_encodes_hex_as_base64(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/usb/bulk_transfer",
            json={"status": "ok", "bytesTransferred": 3},
        )
        result = json.loads(android_usb_bulk_transfer("usb-1", 2, data_hex="00a5ff"))
        assert result["bytesTransferred"] == 3
        payload = json.loads(responses.calls[0].request.body)
        assert payload["dataBase64"] == "AKX/"
        assert "readLength" not in payload

    @responses.activate
    def test_bulk_in_decodes_base64_as_hex(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/usb/bulk_transfer",
            json={"status": "ok", "bytesTransferred": 3, "dataBase64": "AKX/"},
        )
        result = json.loads(android_usb_bulk_transfer("usb-1", 129, read_length=64))
        assert result["dataHex"] == "00a5ff"
        payload = json.loads(responses.calls[0].request.body)
        assert payload["readLength"] == 64
        assert "dataBase64" not in payload

    def test_bulk_rejects_invalid_hex_without_network(self):
        result = json.loads(android_usb_bulk_transfer("usb-1", 2, data_hex="abc"))
        assert "error" in result

    @responses.activate
    def test_control_in_uses_request_direction_and_decodes_data(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/usb/control_transfer",
            json={"status": "ok", "bytesTransferred": 2, "dataBase64": "EjQ="},
        )
        result = json.loads(
            android_usb_control_transfer(
                "usb-1",
                request_type=0xC0,
                request=1,
                value=2,
                index=3,
                read_length=16,
            )
        )
        assert result["dataHex"] == "1234"
        payload = json.loads(responses.calls[0].request.body)
        assert payload["readLength"] == 16
        assert "dataBase64" not in payload


class TestReadWidgets:
    @responses.activate
    def test_read_widgets(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/widgets",
            json={
                "success": True,
                "data": {
                    "widgets": [{"text": "72°F", "className": "WeatherWidget"}],
                    "count": 1,
                },
            },
        )
        result = json.loads(android_read_widgets())
        assert result["success"] is True

    @responses.activate
    def test_read_widgets_failure(self, bridge_url):
        responses.add(
            responses.GET, f"{bridge_url}/widgets", body=ConnectionError("refused")
        )
        result = json.loads(android_read_widgets())
        assert "error" in result


class TestMedia:
    @responses.activate
    def test_media_toggle(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/media",
            json={"success": True, "message": "Media toggle sent"},
        )
        result = json.loads(android_media("toggle"))
        assert result["success"] is True

    @responses.activate
    def test_media_next(self, bridge_url):
        responses.add(responses.POST, f"{bridge_url}/media", json={"success": True})
        result = json.loads(android_media("next"))
        assert result["success"] is True

    @responses.activate
    def test_media_failure(self, bridge_url):
        responses.add(
            responses.POST, f"{bridge_url}/media", body=ConnectionError("refused")
        )
        result = json.loads(android_media("play"))
        assert "error" in result


class TestSearchContacts:
    @responses.activate
    def test_search_contacts(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/contacts",
            json={
                "success": True,
                "data": {
                    "contacts": [{"name": "John", "phones": "+1234567890"}],
                    "count": 1,
                },
            },
        )
        result = json.loads(android_search_contacts("John"))
        assert result["success"] is True
        assert result["data"]["count"] == 1

    @responses.activate
    def test_search_contacts_not_found(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/contacts",
            json={"success": False, "message": "No contacts found matching 'zzz'"},
        )
        result = json.loads(android_search_contacts("zzz"))
        assert result["success"] is False

    @responses.activate
    def test_search_contacts_failure(self, bridge_url):
        responses.add(
            responses.GET, f"{bridge_url}/contacts", body=ConnectionError("refused")
        )
        result = json.loads(android_search_contacts("test"))
        assert "error" in result

    @responses.activate
    def test_search_contacts_special_chars_url_encoded(self, bridge_url):
        """Query strings with special chars (& ? +) must be URL-encoded."""
        responses.add(
            responses.GET,
            f"{bridge_url}/contacts",
            json={"success": True, "data": {"contacts": [], "count": 0}},
        )
        # The ampersand, plus, and space must NOT break the URL
        result = json.loads(android_search_contacts("Tom & Jerry+Smith"))
        assert result["success"] is True
        # Verify the actual request URL has the query properly encoded
        assert len(responses.calls) == 1
        request_url = responses.calls[0].request.url
        assert "query=" in request_url
        # The raw '&' in the name must be encoded so it doesn't create a new param
        assert "Tom%20%26%20Jerry%2BSmith" in request_url or "Tom+%26+Jerry%2BSmith" in request_url

    @responses.activate
    def test_search_contacts_unicode_url_encoded(self, bridge_url):
        """Unicode query strings must be properly encoded."""
        responses.add(
            responses.GET,
            f"{bridge_url}/contacts",
            json={"success": True, "data": {"contacts": [], "count": 0}},
        )
        result = json.loads(android_search_contacts("José García"))
        assert result["success"] is True
        assert len(responses.calls) == 1


class TestSendIntent:
    @responses.activate
    def test_send_intent(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/intent",
            json={
                "success": True,
                "message": "Intent sent: android.settings.WIFI_SETTINGS",
            },
        )
        result = json.loads(android_send_intent("android.settings.WIFI_SETTINGS"))
        assert result["success"] is True

    @responses.activate
    def test_send_intent_with_extras(self, bridge_url):
        responses.add(responses.POST, f"{bridge_url}/intent", json={"success": True})
        result = json.loads(
            android_send_intent(
                "android.intent.action.VIEW",
                data_uri="https://example.com",
                extras={"key": "value"},
            )
        )
        assert result["success"] is True

    @responses.activate
    def test_send_intent_failure(self, bridge_url):
        responses.add(
            responses.POST, f"{bridge_url}/intent", body=ConnectionError("refused")
        )
        result = json.loads(android_send_intent("test"))
        assert "error" in result


class TestBroadcast:
    @responses.activate
    def test_broadcast(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/broadcast",
            json={"success": True, "message": "Broadcast sent: test.ACTION"},
        )
        result = json.loads(android_broadcast("test.ACTION"))
        assert result["success"] is True

    @responses.activate
    def test_broadcast_failure(self, bridge_url):
        responses.add(
            responses.POST, f"{bridge_url}/broadcast", body=ConnectionError("refused")
        )
        result = json.loads(android_broadcast("test"))
        assert "error" in result


class TestHTTPErrorPreservation:
    """Tests that HTTP error response bodies are preserved in error messages."""

    @responses.activate
    def test_post_preserves_json_error_body(self, bridge_url):
        """When the bridge returns a JSON error with non-200 status, the error body is preserved."""
        responses.add(
            responses.POST,
            f"{bridge_url}/tap",
            json={"error": "Node not found: bad_id", "code": "NODE_MISSING"},
            status=404,
        )
        result = json.loads(android_tap(node_id="bad_id"))
        assert "error" in result
        # The error message should contain the JSON body from the response
        assert "Node not found" in str(result["error"])

    @responses.activate
    def test_get_preserves_json_error_body(self, bridge_url):
        """When the bridge returns a JSON error on GET, the error body is preserved."""
        responses.add(
            responses.GET,
            f"{bridge_url}/screen",
            json={"error": "Accessibility service not running", "code": "SERVICE_DOWN"},
            status=503,
        )
        result = json.loads(android_read_screen())
        assert "error" in result
        assert "Accessibility service not running" in str(result["error"])

    @responses.activate
    def test_post_handles_non_json_error(self, bridge_url):
        """When the bridge returns a non-JSON error, we still get a useful message."""
        responses.add(
            responses.POST,
            f"{bridge_url}/tap",
            body="Internal Server Error",
            status=500,
        )
        result = json.loads(android_tap(x=100, y=200))
        assert "error" in result


class TestHardwareUnavailable:
    @responses.activate
    def test_send_sms_unavailable(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/send_sms",
            json={"success": False, "error": "SMS not available on this device"},
            status=200,
        )
        result = json.loads(android_send_sms("+1234567890", "test"))
        assert result["success"] is False
        assert "not available" in result["error"]

    @responses.activate
    def test_call_unavailable(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/call",
            json={"success": False, "error": "Phone calls not available on this device"},
            status=200,
        )
        result = json.loads(android_call("+1234567890"))
        assert result["success"] is False
        assert "not available" in result["error"]

    @responses.activate
    def test_contacts_unavailable(self, bridge_url):
        responses.add(
            responses.GET,
            f"{bridge_url}/contacts",
            json={"success": False, "error": "Contacts not available on this device"},
            status=200,
        )
        result = json.loads(android_search_contacts("John"))
        assert result["success"] is False
        assert "not available" in result["error"]
class TestSpeak:
    @responses.activate
    def test_speak(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/speak",
            json={"success": True, "message": "Speaking: Hello world"},
        )
        result = json.loads(android_speak("Hello world"))
        assert result["success"] is True

    @responses.activate
    def test_speak_flush(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/speak",
            json={"success": True},
        )
        result = json.loads(android_speak("Urgent!", flush=True))
        assert result["success"] is True

    @responses.activate
    def test_speak_failure(self, bridge_url):
        responses.add(
            responses.POST, f"{bridge_url}/speak", body=ConnectionError("refused")
        )
        result = json.loads(android_speak("test"))
        assert "error" in result


class TestSpeakStop:
    @responses.activate
    def test_speak_stop(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/stop_speaking",
            json={"success": True, "message": "Speech stopped"},
        )
        result = json.loads(android_speak_stop())
        assert result["success"] is True

    @responses.activate
    def test_speak_stop_failure(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/stop_speaking",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_speak_stop())
        assert "error" in result


class TestFindNodes:
    @responses.activate
    def test_find_nodes_by_text(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/find_nodes",
            json={
                "success": True,
                "nodes": [{"nodeId": "n5", "text": "Login", "clickable": True}],
                "count": 1,
            },
        )
        result = json.loads(android_find_nodes(text="Login"))
        assert result["success"] is True
        assert result["count"] == 1

    @responses.activate
    def test_find_nodes_by_class(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/find_nodes",
            json={"success": True, "nodes": [], "count": 0},
        )
        result = json.loads(
            android_find_nodes(class_name="android.widget.Button")
        )
        assert result["success"] is True

    @responses.activate
    def test_find_nodes_clickable(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/find_nodes",
            json={"success": True, "nodes": [], "count": 0},
        )
        result = json.loads(android_find_nodes(clickable=True))
        assert result["success"] is True

    @responses.activate
    def test_find_nodes_with_limit(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/find_nodes",
            json={"success": True, "nodes": [], "count": 0},
        )
        result = json.loads(android_find_nodes(text="a", limit=5))
        assert result["success"] is True

    @responses.activate
    def test_find_nodes_failure(self, bridge_url):
        responses.add(
            responses.POST, f"{bridge_url}/find_nodes", body=ConnectionError("refused")
        )
        result = json.loads(android_find_nodes(text="test"))
        assert "error" in result


class TestDiffScreen:
    @responses.activate
    def test_diff_screen_changed(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/diff_screen",
            json={"success": True, "changed": True, "newHash": "def456"},
        )
        result = json.loads(android_diff_screen("abc123"))
        assert result["success"] is True
        assert result["changed"] is True
        assert result["newHash"] == "def456"

    @responses.activate
    def test_diff_screen_unchanged(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/diff_screen",
            json={"success": True, "changed": False, "newHash": "abc123"},
        )
        result = json.loads(android_diff_screen("abc123"))
        assert result["changed"] is False

    @responses.activate
    def test_diff_screen_failure(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/diff_screen",
            body=ConnectionError("refused"),
        )
        result = json.loads(android_diff_screen("abc"))
        assert "error" in result


class TestPinch:
    @responses.activate
    def test_pinch_zoom_in(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/pinch",
            json={"success": True, "message": "Pinched at (540, 960) scale=2.0"},
        )
        result = json.loads(android_pinch(540, 960, scale=2.0))
        assert result["success"] is True

    @responses.activate
    def test_pinch_zoom_out(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/pinch",
            json={"success": True},
        )
        result = json.loads(android_pinch(540, 960, scale=0.5))
        assert result["success"] is True

    @responses.activate
    def test_pinch_custom_duration(self, bridge_url):
        responses.add(
            responses.POST,
            f"{bridge_url}/pinch",
            json={"success": True},
        )
        result = json.loads(android_pinch(540, 960, duration=500))
        assert result["success"] is True

    @responses.activate
    def test_pinch_failure(self, bridge_url):
        responses.add(
            responses.POST, f"{bridge_url}/pinch", body=ConnectionError("refused")
        )
        result = json.loads(android_pinch(0, 0))
        assert "error" in result


class TestMicFetchErrorRedaction:
    """#99: requests exception text embeds the bridge host:port, which tool
    responses must not expose (AGENTS.md convention)."""

    @responses.activate
    def test_connection_error_does_not_leak_bridge_url(self, monkeypatch):
        import requests

        leaked_url = "http://192.168.7.42:8766"
        monkeypatch.setenv("ANDROID_BRIDGE_URL", leaked_url)
        responses.add(
            responses.GET,
            f"{leaked_url}/mic_file",
            body=requests.exceptions.ConnectionError(
                "HTTPConnectionPool(host='192.168.7.42', port=8766): "
                "Max retries exceeded with url: /mic_file"
            ),
        )

        result = json.loads(android_mic_fetch())

        assert "error" in result
        assert "192.168.7.42" not in result["error"]
        assert "8766" not in result["error"]
        assert result["error"] == "Could not download microphone recording from the bridge"
