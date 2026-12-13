import os
import sys

from figgy.utils import runner


def test_runner_uses_current_interpreter(monkeypatch):
    calls = []

    def fake_call(args):
        calls.append(args)
        return 3

    monkeypatch.setattr(runner.subprocess, "call", fake_call)

    assert runner.main() == 3
    (args,) = calls
    assert args[:3] == [sys.executable, "-m", "pgzero"]
    assert os.path.basename(args[3]) == "main.py"
    assert os.path.isfile(args[3])
