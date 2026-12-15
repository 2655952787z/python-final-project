"""角色 C 独立自测：放在项目根目录运行，不修改 A/B/D 文件。"""
from pathlib import Path
from models import Song
from utils import (load_and_clean, analyze_hot_tags, analyze_publish_slots,
                   analyze_weekday_weekend, generate_conclusion,
                   export_json, export_report)


def check_examples():
    """用可手算样本验证阈值、标签去重、时间边界、均值及空组。"""
    examples = [
        Song("t1", "歌一", ["流行", "流行", "摇滚"], 100000, 0,
             "2024-06-03 05:59", 180, "测试"),
        Song("t2", "歌二", ["流行"], 200000, 0,
             "2024-06-08 06:00", 180, "测试"),
        Song("t3", "歌三", [], 99999, 0,
             "2024-06-09 12:00", 180, "测试"),
        Song("t4", "歌四", [], 1, 0,
             "2024-06-04 18:00", 180, "测试"),
    ]
    tags = analyze_hot_tags(examples)
    assert tags["high_play_song_count"] == 2
    assert tags["top_tags"] == [{"tag": "流行", "song_count": 2},
                                {"tag": "摇滚", "song_count": 1}]
    slots = analyze_publish_slots(examples)
    assert [g["song_count"] for g in slots["groups"].values()] == [1, 1, 1, 1]
    days = analyze_weekday_weekend(examples)
    assert days["groups"]["工作日"]["average_play_count"] == 50000.5
    assert days["groups"]["周末"]["average_play_count"] == 149999.5
    assert days["weekend_minus_weekday_average"] == 99999
    assert analyze_hot_tags([])["top_tags"] == []
    assert analyze_hot_tags(examples[2:])["high_play_song_count"] == 0
    assert all(g["average_play_count"] is None
               for g in analyze_publish_slots([])["groups"].values())
    assert analyze_weekday_weekend(examples[:1])["comparison"] == "数据不足"
    assert analyze_weekday_weekend(examples[1:3])["comparison"] == "数据不足"
    tied = [Song("a", "歌", ["甲", "乙"], 100000, 0,
                 "2024-06-03 00:00", 180, "测试"),
            Song("b", "歌", [], 100000, 0,
                 "2024-06-08 23:59", 180, "测试")]
    assert analyze_weekday_weekend(tied)["comparison"] == "相同"
    tied_report = generate_conclusion(analyze_hot_tags(tied),
                                     analyze_publish_slots(tied),
                                     analyze_weekday_weekend(tied))
    assert "并列最高" in tied_report
    unknown = [Song("x", "未知", [], 10, 0, None, 180, "测试")]
    assert analyze_publish_slots(unknown)["unknown_time_count"] == 1
    assert analyze_weekday_weekend(unknown)["unknown_time_count"] == 1
    empty_report = generate_conclusion(analyze_hot_tags([]),
                                      analyze_publish_slots([]),
                                      analyze_weekday_weekend([]))
    assert "无法" in empty_report
    try:
        analyze_hot_tags(examples, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("应拒绝无效 top_n")
    assert examples[0].tags == ["流行", "流行", "摇滚"]
    print("手算样本、边界和空数据测试通过。")


def main():
    """通过 B 的接口分析实际数据，调用 B 的导出功能保存 C 自测结果。"""
    check_examples()
    songs = load_and_clean()
    tags = analyze_hot_tags(songs)
    slots = analyze_publish_slots(songs)
    days = analyze_weekday_weekend(songs)
    assert sum(g["song_count"] for g in slots["groups"].values()) == len(songs)
    assert sum(g["total_play_count"] for g in slots["groups"].values()) == sum(
        s.play_count for s in songs)
    assert sum(g["song_count"] for g in days["groups"].values()) == len(songs)
    report = generate_conclusion(tags, slots, days)
    out = Path(__file__).resolve().parent / "output" / "c_selftest"
    export_json({"hot_tags": tags, "publish_slots": slots,
                 "weekday_weekend": days}, str(out / "analysis_result.json"))
    export_report(report, str(out / "report.txt"))
    print(f"\nC 分析完成：使用 B 清洗后的 {len(songs)} 首歌曲。\n")
    print(report)


if __name__ == "__main__":
    main()
