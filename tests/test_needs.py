"""What the plugin needs of a machine (0.4.3: NEEDS, the needs plan's rows, liminal-libs 1.103.0): Windows, required,
and a desktop for its changes, a part. Its base's NEEDS is read through getattr alone (by ast here: a plain
Admin.NEEDS would fail to load on a library before 1.103.0), and its own not_for_here() says the same off Windows.
Judged against the library's recorded machines once it has them; nothing of this machine is read."""
from __future__ import annotations

import ast
import copy
import inspect

import pytest

import plugin_platform_admin_windows as module
from plugin_platform_admin_windows import WindowsAdminPlugin
from test_plugin import FakeWindows, plugin


def test_the_bases_needs_are_read_through_getattr_alone():
    tree = ast.parse(inspect.getsource(module))
    assert [n for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr == "NEEDS"] == []
    read = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "getattr"
            and len(n.args) == 3 and isinstance(n.args[1], ast.Constant) and n.args[1].value == "NEEDS"]
    assert len(read) == 1 and read[0].args[0].id == "Admin"
    assert isinstance(read[0].args[2], ast.Tuple) and not read[0].args[2].elts
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.AnnAssign) and getattr(n.target, "id", "") == "NEEDS"]


def test_its_rows_windows_required_and_a_desktop_for_its_changes():
    rows = WindowsAdminPlugin.NEEDS
    assert [(r[0], r[1], r[2]) for r in rows] == [("kernel", "windows", "required"), ("desktop", "yes", "part")]
    assert all(len(r) == 4 and all(isinstance(x, str) and x for x in r) for r in rows)
    assert "UAC" in rows[1][3]


def test_not_for_here_off_windows_alone():
    assert plugin(FakeWindows()).not_for_here() == ""
    assert plugin(FakeWindows(), system="cygwin").not_for_here() == ""
    said = plugin(FakeWindows(), system="linux").not_for_here()
    assert said == "Windows administration is Windows' own, and this machine runs Linux"
    assert "macOS" in plugin(FakeWindows(), system="darwin").not_for_here()


def test_off_windows_its_status_asks_nothing_and_its_setup_changes_nothing():
    fake = FakeWindows()
    a = plugin(fake, system="linux")
    st = a.status()
    assert st["valid"] is False and st["applies"] is False and st["summary"] == "not for this machine"
    assert st["why"].startswith("Windows administration is Windows' own")
    done = a.setup(log=lambda m: None)
    assert [d["ok"] for d in done] == [False]
    assert fake.scripts == []  # nothing asked of PowerShell


def test_the_librarys_own_check_of_them():
    needs = pytest.importorskip("liminal_libs.needs", reason="the library has no needs module yet (1.103.0)")
    assert needs.says(WindowsAdminPlugin) and needs.problems(WindowsAdminPlugin) == []
    assert needs.problems(module.MACHINE) == []


def test_judged_met_on_every_windows_and_not_for_any_linux():
    needs = pytest.importorskip("liminal_libs.needs", reason="the library has no needs module yet (1.103.0)")
    machines = pytest.importorskip("liminal_libs.needs_machines")
    rows = needs.declared(WindowsAdminPlugin)
    for name in machines.WINDOWS:
        a = needs.judge(rows, machines.facts_of(name))
        assert a["met"] is True and a["sort"] == "", name
    for name in machines.LINUX:
        own = plugin(FakeWindows(), system="linux").not_for_here()
        a = needs.judge(rows, machines.facts_of(name), own=own)
        assert a["met"] is False and a["sort"] == "machine", name  # shaded: nothing can change it here
        assert {r["attribute"]: r["state"] for r in a["rows"]}["kernel"] == "unmet"
        assert a["rows"][0]["said"] == own  # its own words first


def test_on_no_desktop_its_changes_alone_are_said_unavailable():
    needs = pytest.importorskip("liminal_libs.needs", reason="the library has no needs module yet (1.103.0)")
    machines = pytest.importorskip("liminal_libs.needs_machines")
    from liminal_libs import facts

    raw = copy.deepcopy(machines.WINDOWS["this-pc"][1])
    raw["desktop"] = False  # a boot task's platform, before anyone signs in
    a = needs.judge(needs.declared(WindowsAdminPlugin), facts.parse_windows(raw))
    assert a["met"] is True  # the plugin stays: a part is unmet
    assert {r["attribute"]: r["state"] for r in a["rows"]} == {"kernel": "met", "desktop": "unmet"}
