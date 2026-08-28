import unittest

try:
    from corpus_snapshot import extract_chinese_passages
except ModuleNotFoundError:
    extract_chinese_passages = None


SAMPLE = """176\t## 1
178\t[\ue200cite\ue20298†编辑\ue201 ]
180\t夏天的飞鸟，飞到我的窗前唱歌，又飞去了。
181\t秋天的黄叶，它们没有什么可唱，只叹息一声，飞落在那里。
182\tStray birds of summer come to my window to sing and fly away.
185\t## 2
189\t世界上的一队小小的漂泊者呀，请留下你们的足印在我的文字里。
190\tO troupe of little vagrants of the world,
"""


class SnapshotParserTest(unittest.TestCase):
    def test_extracts_numbered_chinese_passages_without_english_original(self):
        self.assertIsNotNone(extract_chinese_passages, "snapshot parser has not been implemented")
        passages = extract_chinese_passages(SAMPLE)
        self.assertEqual([item["section"] for item in passages], ["1", "2"])
        self.assertEqual(
            passages[0]["text"],
            "夏天的飞鸟，飞到我的窗前唱歌，又飞去了。\n秋天的黄叶，它们没有什么可唱，只叹息一声，飞落在那里。",
        )
        self.assertNotIn("编辑", passages[0]["text"])


if __name__ == "__main__":
    unittest.main()
