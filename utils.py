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
