import json
import pytest
from gymforge import aggregate_task, make
from gymforge.robustness.cli import main
from gymforge.robustness.program import reference


def test_cli_fresh_evaluation_audit_and_retrospective_replay(tmp_path):
    program, report, check = (tmp_path/n for n in ("program.json", "report.json", "check.json"))
    program.write_text(reference("sum").encoded)
    assert main(["evaluate", str(program), "--family", "sum", "--output", str(report)]) == 0
    assert main(["audit", str(report), "--output", str(check)]) == 0
    assert json.loads(check.read_text())["valid"]
    assert main(["benchmark", "--seeds", "0", "--output", str(report)]) == 0
    assert main(["replay", str(report), "--output", str(check)]) == 0
    assert json.loads(check.read_text())["trials"] == 3


def test_cli_rejects_duplicate_keys_and_registry_adapter(tmp_path):
    file = tmp_path/"bad.json"
    file.write_text('{"version":1,"version":1}')
    with pytest.raises(SystemExit) as raised:
        main(["evaluate", str(file), "--family", "sum"])
    assert raised.value.code == 2
    env = make("aggregate", aggregate_task("sum"))
    env.reset()
    assert env.step(reference("sum").encoded)[1] == 1
    env.close()
