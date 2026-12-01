# utils.py 角色B：清洗与工具模块
import json
import os
from datetime import datetime
from models import Song  # 和models保持一致的时间格式列表

TIME_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d")


def parse_time(time_str: str):
    """
    时间解析函数B角色：字符串转datetime对象
    :param time_str: 待解析的时间字符串
    :return: datetime对象；解析失败/空输入返回None
    """
    if not isinstance(time_str, str) or not time_str.strip():
        return None
    text = time_str.strip()
    for fmt in TIME_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def clean_data(raw_list: list) -> tuple[list, dict]:
    """
    数据清洗函数 B角色
    :param raw_list: tools.load_raw_data()得到的原始歌曲字典列表
    :return: (有效数据列表, 脏数据统计字典)
    """
    clean_result = []
    # 脏数据统计字典
    dirty_stats = {
        "title_empty": 0,        # 标题为空/全空白
        "play_missing": 0,       # play_count字段缺失
        "play_invalid": 0,       # play_count负数、0、非整数
        "play_too_big": 0,       # play_count超大异常 >10亿
        "time_parse_fail": 0     # publish_time时间格式解析失败
    }

    for item in raw_list:
        # 拷贝副本，不修改原始传入数据
        song_item = item.copy()

        # --------1. 标题清洗--------
        title = song_item.get("title", "")
        title_strip = str(title).strip()
        if not title_strip:
            dirty_stats["title_empty"] += 1
            continue
        song_item["title"] = title_strip

        # --------2. tags处理：缺失补空列表，不剔除（对齐A统计）---------
        tags_val = song_item.get("tags")
        if tags_val is None:
            song_item["tags"] = []

        # --------3. play_count播放量校验--------
        pc_raw = song_item.get("play_count")
        # 字段缺失
        if pc_raw is None:
            dirty_stats["play_missing"] += 1
            continue
        # 字符串类型，无法转为数字
        if isinstance(pc_raw, str):
            if not pc_raw.isdigit():
                dirty_stats["play_invalid"] += 1
                continue
            pc_raw = int(pc_raw)
        # 浮点数转整数
        if isinstance(pc_raw, float):
            pc_raw = int(pc_raw)
        # 小于等于0 非法
        if pc_raw <= 0:
            dirty_stats["play_invalid"] += 1
            continue
        # 大于10亿超大异常值
        if pc_raw > 1_000_000_000:
            dirty_stats["play_too_big"] += 1
            continue
        song_item["play_count"] = pc_raw

        # --------4. publish_time时间校验--------
        publish_time_raw = song_item.get("publish_time", "")
        dt = parse_time(publish_time_raw)
        if dt is None:
            dirty_stats["time_parse_fail"] += 1
            continue

        # 全部校验通过，加入有效列表
        clean_result.append(song_item)

    return clean_result, dirty_stats


# ========== 给C同学调用的对外接口 ==========
def load_and_clean() -> list[Song]:
    """
    【对外接口，给C的三个分析函数使用】
    加载原始数据、执行清洗、构建Song实体对象
    返回：清洗完成后的 Song 对象列表，直接传给分析函数做统计
    """
    from tools import load_raw_data, build_objects
    raw_data = load_raw_data()
    clean_dict_list, _ = clean_data(raw_data)
    song_obj_list = build_objects(clean_dict_list)
    return song_obj_list
# ===============================================


def export_json(data, save_path: str):
    """
    通用JSON导出函数 B角色
    :param data: 要导出的字典/列表数据
    :param save_path: 文件输出路径
    """
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    # 导出后打印路径和文件大小
    size = os.path.getsize(save_path)
    print(f"✅ JSON已导出：{save_path}，文件大小：{size} 字节")


def export_report(text: str, save_path: str):
    """
    导出txt文本报告 B角色
    :param text: 完整报告字符串
    :param save_path: txt报告路径
    """
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    with open(save_path, "w", encoding="utf-8") as f:
        f.write(text)
    # 导出后打印路径和文件大小
    size = os.path.getsize(save_path)
    print(f"✅ 报告已导出：{save_path}，文件大小：{size} 字节")


# ========= B角色本地自测代码，只运行python utils.py才会执行，D导入不会运行 =========
if __name__ == "__main__":
    from tools import load_raw_data, build_objects

    raw = load_raw_data()
    print(f"原始总条数：{len(raw)}")

    valid_clean_list, dirty_stat = clean_data(raw)
    print(f"清洗之后有效条数：{len(valid_clean_list)}")
    print("脏数据统计：", dirty_stat)
    total_dirty = sum(dirty_stat.values())
    print(f"脏数据总数量：{total_dirty}")

    song_objs = build_objects(valid_clean_list)
    print(f"生成实体对象数量：{len(song_objs)}")

    # 文档规定输出文件名 output/clean_songs.json
    export_json({"songs": [s.to_dict() for s in song_objs]}, "output/clean_songs.json")
    export_report("这是B自测的测试报告文本", "output/test_report.txt")
    print("✅ clean_songs.json、report文本导出自测完成")




# ========== 角色 C：歌曲统计分析与文字结论（新增） ==========
def analyze_hot_tags(song_list: list[Song], top_n=5) -> dict:
    """统计高播放歌曲的标签 TOP；一首歌的同名标签只计一次。

    songs 为 B 的 load_and_clean() 返回的 Song/HotSong 对象列表。
    高播放沿用 A 的 get_play_level()；按出现次数降序、标签名升序排序。
    并列按标签名确定展示顺序；最多返回 top_n 项，不扩展并列名次。
    返回可直接导出 JSON 的字典，不改变输入对象。
    """
    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n <= 0:
        raise ValueError("top_n 必须是正整数")
    hot_songs = [song for song in song_list if song.get_play_level() == "高"]
    counts = {}
    for song in hot_songs:
        for tag in set(song.tags):
            counts[tag] = counts.get(tag, 0) + 1
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return {
        "high_play_song_count": len(hot_songs),
        "tag_count": len(counts),
        "ranking_rule": "高播放歌曲中标签出现的歌曲数；每首歌的同名标签只计一次",
        "top_tags": [{"tag": tag, "song_count": count}
                     for tag, count in ordered[:top_n]],
    }


def analyze_publish_slots(song_list: list[Song]) -> dict:
    """沿用 A 的 get_slot()，统计四个上线时段的数量、总量、均值。

    平均值为每首歌曲的平均累计播放量，保留两位小数。
    空组的均值为 None；无上线时间的歌曲单列，不参与时段比较。
    """
    groups = {slot: {"song_count": 0, "total_play_count": 0,
                     "average_play_count": None}
              for slot in ("凌晨", "上午", "下午", "晚间")}
    unknown = 0
    for song in song_list:
        slot = song.get_slot()
        if slot not in groups:
            unknown += 1
            continue
        groups[slot]["song_count"] += 1
        groups[slot]["total_play_count"] += song.play_count
    for group in groups.values():
        if group["song_count"]:
            group["average_play_count"] = round(
                group["total_play_count"] / group["song_count"], 2)
    return {"groups": groups, "unknown_time_count": unknown}


def analyze_weekday_weekend(song_list: list[Song]) -> dict:
    """按歌曲上线日期划分工作日、周末，比较每首歌平均累计播放量。

    周末为周六、周日，不处理法定调休。缺少任一组时，不计算差值。
    difference 为周末减工作日；百分比以工作日均值为基数。
    """
    groups = {name: {"song_count": 0, "total_play_count": 0,
                     "average_play_count": None}
              for name in ("工作日", "周末")}
    unknown = 0
    for song in song_list:
        if song.publish_time is None:
            unknown += 1
            continue
        name = "周末" if song.is_weekend() else "工作日"
        groups[name]["song_count"] += 1
        groups[name]["total_play_count"] += song.play_count
    averages = {}
    for name, group in groups.items():
        if group["song_count"]:
            averages[name] = group["total_play_count"] / group["song_count"]
            group["average_play_count"] = round(averages[name], 2)
    difference = None
    percent = None
    comparison = "数据不足"
    if len(averages) == 2:
        delta = averages["周末"] - averages["工作日"]
        difference = round(delta, 2)
        comparison = "相同" if delta == 0 else ("周末较高" if delta > 0 else "工作日较高")
        if averages["工作日"] != 0:
            percent = round(delta / averages["工作日"] * 100, 2)
    return {"groups": groups, "unknown_time_count": unknown,
            "comparison": comparison,
            "weekend_minus_weekday_average": difference,
            "weekend_change_percent": percent}


def generate_conclusion(tag_result, slot_result, day_result):
    """把三个分析函数的结果转成报告字符串，交给 B 的 export_report。

    结论仅描述本模拟数据集；按上线时间分组，不推断真实收听时刻或因果。
    """
    lines = ["线上歌曲播放数据分析报告", "",
             "统计口径：使用清洗后的模拟歌曲数据，按歌曲上线时间分组。",
             "播放量为歌曲累计播放量；周末指周六、周日，不处理法定调休。",
             "", "一、高播放歌曲标签 TOP",
             f"高播放标准沿用歌曲类的高档位（当前为播放量至少100000）。"
             f"高播放歌曲共{tag_result['high_play_song_count']}首。",
             tag_result["ranking_rule"] + "。"]
    if tag_result["top_tags"]:
        for index, item in enumerate(tag_result["top_tags"], 1):
            lines.append(f"{index}. {item['tag']}：{item['song_count']}首")
        lines.append("并列标签按标签名排序，展示顺序不代表并列标签之间存在差异。")
    else:
        lines.append("暂无可排名标签：没有高播放歌曲，或这些歌曲均无标签。")
    lines.extend(["", "二、不同上线时段的歌曲播放量"])
    populated = []
    for slot, group in slot_result["groups"].items():
        if group["song_count"]:
            populated.append((slot, group))
            lines.append(f"{slot}：{group['song_count']}首，总播放量"
                         f"{group['total_play_count']}，平均播放量"
                         f"{group['average_play_count']:.2f}。")
        else:
            lines.append(f"{slot}：0首，无数据，平均播放量不计算。")
    if populated:
        best = max(g["total_play_count"] / g["song_count"] for _, g in populated)
        winners = [slot for slot, g in populated
                   if g["total_play_count"] / g["song_count"] == best]
        if len(populated) == 1:
            lines.append("只有一个时段有数据，无法比较不同时段。")
        else:
            lines.append("按每首歌平均播放量比较，" + "、".join(winners)
                         + ("并列最高。" if len(winners) > 1 else "最高。"))
    else:
        lines.append("暂无有效时段数据，无法比较。")
    lines.extend(["", "三、工作日与周末上线歌曲的比较"])
    for name, group in day_result["groups"].items():
        if group["song_count"]:
            lines.append(f"{name}：{group['song_count']}首，总播放量"
                         f"{group['total_play_count']}，平均播放量"
                         f"{group['average_play_count']:.2f}。")
        else:
            lines.append(f"{name}：0首，无数据，平均播放量不计算。")
    if day_result["comparison"] == "数据不足":
        lines.append("缺少工作日或周末组的数据，无法进行两组比较。")
    elif day_result["comparison"] == "相同":
        lines.append("工作日与周末上线歌曲的平均播放量相同。")
    else:
        lines.append("平均播放量比较：" + day_result["comparison"] + "。")
        percent = day_result["weekend_change_percent"]
        if percent is not None:
            direction = "高" if day_result["comparison"] == "周末较高" else "低"
            lines.append(f"周末组平均播放量比工作日组{direction}{abs(percent):.2f}%。")
    lines.extend(["", f"时段分析中未知时间数量：{slot_result['unknown_time_count']}；"
                  f"工作日/周末分析中未知时间数量：{day_result['unknown_time_count']}。",
                  "结论仅适用于当前模拟样本，不能据此判断用户实际收听高峰，",
                  "也不能证明某个上线时段或某种标签会导致播放量增长。"])
    return "\n".join(lines)
# ========== 角色 C 新增代码结束 ==========
