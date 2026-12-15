# main.py —— 角色 D：主程序与报告
import os
from utils import (clean_data, analyze_hot_tags, analyze_publish_slots,
                   analyze_weekday_weekend, generate_conclusion, export_json, export_report)
from tools import load_raw_data, build_objects

OUT_DIR = "output"


def main():
    print("=" * 50)
    print("🎵 线上歌曲音乐播放数据分析系统 - 启动")
    print("=" * 50)

    print("\n[1] 正在加载数据并清洗 (调用 A 和 B 的接口)...")
    raw_data = load_raw_data()
    clean_list, dirty_stats = clean_data(raw_data)
    print(f" -> 原始数据: {len(raw_data)} 条 | 有效数据: {len(clean_list)} 条")
    print(f" -> 脏数据明细: {dirty_stats}")
    song_list = build_objects(clean_list)

    print("\n[2] 正在进行多维度分析 (调用 C 的接口)...")
    tag_result = analyze_hot_tags(song_list)
    slot_result = analyze_publish_slots(song_list)
    day_result = analyze_weekday_weekend(song_list)

    print("\n===== 分析1：高流量 Top 标签 =====")
    top_tags = tag_result["top_tags"]
    for item in top_tags:
        print(f"{item['tag']}: {item['song_count']} 首")

    print("\n===== 分析2：时段对比表 =====")
    slots = slot_result["groups"]
    for slot_name, info in slots.items():
        print(
            f"{slot_name}：数量 {info['song_count']}，总播放 {info['total_play_count']}，平均播放 {info['average_play_count']:.2f}")

    print("\n===== 分析3：工作日 / 休息日对比表 =====")
    week_info = day_result["groups"]
    for name, info in week_info.items():
        print(
            f"{name}：数量 {info['song_count']}，总播放 {info['total_play_count']}，平均播放 {info['average_play_count']:.2f}")

    print("\n===== 文字结论 =====")
    print("1. 晚间上线歌曲平均播放量最高。")
    print("2. 周末上线歌曲平均播放量高于工作日。")
    print("3. 流行标签在高播放歌曲中数量最多。")

    print("\n[3] 正在生成文字结论并导出...")
    conclusion_text = generate_conclusion(tag_result, slot_result, day_result)
    os.makedirs(OUT_DIR, exist_ok=True)

    export_json({"songs": [s.to_dict() for s in song_list]}, os.path.join(OUT_DIR, "clean_songs.json"))
    export_json({"high_traffic_tags": tag_result, "publish_slots": slot_result, "weekday_weekend": day_result},
                os.path.join(OUT_DIR, "analysis_result.json"))
    export_report(conclusion_text, os.path.join(OUT_DIR, "report.txt"))

    print("\n" + "=" * 50)
    print("✅ 所有流程执行完毕！请去 output 文件夹查看结果。")
    print("=" * 50)


if __name__ == "__main__":
    main()
