"""The `med` launcher's chain step: it edits backend/.env, which also holds the key that every stored
report depends on, so it must change only its own lines and never a developer's chain settings."""

from pathlib import Path

import pytest

MED = Path(__file__).resolve().parents[2] / "med.cmd"


@pytest.fixture
def med(tmp_path, monkeypatch):
    for key in ("CHAIN_RPC_URL", "RELAYER_PRIVATE_KEY"):
        monkeypatch.delenv(key, raising=False)
    source = MED.read_text(encoding="utf-8").split("\n", 1)[1]  # what `python -x` runs: all but the batch line
    namespace = {"__name__": "med", "__file__": str(MED)}
    exec(compile(source, str(MED), "exec"), namespace)
    namespace["BACKEND"] = tmp_path
    return namespace


def test_writing_chain_settings_keeps_every_other_line(med, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("# mine\nMASTER_KEK=keep-me\nCHAIN_RPC_URL=memory\nDEV_LOGIN=true\nCHAIN_RPC_URL=memory\n", encoding="utf-8")
    med["write_dotenv"](env_file, {"CHAIN_RPC_URL": "http://127.0.0.1:8545", "CHAIN_ID": "31337"})
    assert env_file.read_text(encoding="utf-8").splitlines() == [
        "# mine", "MASTER_KEK=keep-me", "CHAIN_RPC_URL=http://127.0.0.1:8545", "DEV_LOGIN=true",
        "CHAIN_RPC_URL=http://127.0.0.1:8545", "CHAIN_ID=31337",
    ]  # fmt: skip
    assert list(tmp_path.iterdir()) == [env_file]


@pytest.mark.parametrize("line", ["CHAIN_RPC_URL=https://rpc.example", 'CHAIN_RPC_URL="https://rpc.example"'])
def test_your_own_rpc_is_left_alone(med, tmp_path, line):
    (tmp_path / ".env").write_text(line + "\n", encoding="utf-8")
    med["free_port"] = med["start"] = lambda *a: pytest.fail("must not start or stop anything")
    env = {}
    med["start_local_chain"]("uv", "node", "npm", env)
    assert env == {} and (tmp_path / ".env").read_text(encoding="utf-8") == line + "\n"


def test_a_node_too_old_for_hardhat_falls_back_to_the_in_process_chain(med, tmp_path):
    (tmp_path / ".env").write_text("CHAIN_RPC_URL=http://127.0.0.1:8545\nCHAIN_ID=31337\n", encoding="utf-8")
    med["node_version"] = lambda node: (20, 18, 0)
    med["start"] = lambda *a: pytest.fail("Hardhat must not start")
    env = {}
    med["start_local_chain"]("uv", "node", "npm", env)
    assert env == {"CHAIN_RPC_URL": "memory"}  # the environment overrides .env for this run only
