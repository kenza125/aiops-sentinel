from ml.parsing.parse_logs import BLOCK_RE, LINE_RE, parse

SAMPLE = [
    "081109 203518 143 INFO dfs.DataNode$DataXceiver: Receiving block blk_1 src: /10.250.19.102:54106 dest: /10.250.19.102:50010",
    "081109 203519 145 INFO dfs.DataNode$PacketResponder: PacketResponder 1 for block blk_1 terminating",
    "081109 203520 145 INFO dfs.DataNode$DataXceiver: Receiving block blk_2 src: /10.250.10.6:40524 dest: /10.250.10.6:50010",
]


def test_line_regex_extracts_message():
    match = LINE_RE.match(SAMPLE[0])
    assert match is not None
    assert match.group(1).startswith("Receiving block")


def test_block_regex_finds_block_id():
    assert BLOCK_RE.findall(SAMPLE[1]) == ["blk_1"]


def test_parse_counts_events_per_block(tmp_path):
    log = tmp_path / "test.log"
    log.write_text("\n".join(SAMPLE) + "\n", encoding="utf-8")
    _, counts = parse(str(log))
    assert set(counts) == {"blk_1", "blk_2"}
    assert sum(counts["blk_1"].values()) == 2
    assert sum(counts["blk_2"].values()) == 1
