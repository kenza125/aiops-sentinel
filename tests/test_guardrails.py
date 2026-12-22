import sys

sys.path.insert(0, "services/agent-langgraph")
import guardrails


def test_validate_report_removes_unknown_commands():
    corpus = 'Use "hdfs dfsadmin -report" and ping the node.'
    report = (
        "1. Run `hdfs dfsadmin -report` or `netstat` to check the network.\n"
        "2. Run `hdfs dfs -getblock <id>` with `--verbose` for details.\n"
        "3. Check the DataNode logs."
    )
    cleaned, removed = guardrails.validate_report(report, corpus)
    assert "`hdfs dfsadmin -report`" in cleaned
    assert removed == ["netstat", "hdfs dfs -getblock <id>", "--verbose"]
    assert "netstat" not in cleaned
    assert "getblock" not in cleaned
    assert "3. Check the DataNode logs." in cleaned


def test_validate_report_keeps_known_content():
    corpus = "Check dfs.client.socket-timeout and run ping."
    report = "Tune `dfs.client.socket-timeout` and use `ping`."
    cleaned, removed = guardrails.validate_report(report, corpus)
    assert cleaned == report
    assert removed == []
