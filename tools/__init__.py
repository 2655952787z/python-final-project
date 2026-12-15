"""
tools 包 —— 工具层（对外接口，供 B 调用）

A 负责本包：读取原始数据、构建实体对象、造数脚本；
B 负责 clean_data 清洗，调用本包暴露的两个函数。

调用顺序：
    raw_list   = tools.load_raw_data()
    clean_list = B.clean_data(raw_list)
    song_list  = tools.build_objects(clean_list)
"""

import json
import os

from models import make_song

# 默认数据路径：项目根目录/data/songs_raw.json
DEFAULT_DATA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "songs_raw.json",
)

def load_raw_data(path=DEFAULT_DATA_PATH):
    """读取原始歌曲数据 JSON，返回未清洗的字典列表。"""
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)
    return data.get("songs", [])

def build_objects(clean_list):
    """把清洗后的字典列表批量构建成 Song / HotSong 对象。"""
    return [make_song(item) for item in clean_list]

__all__ = ["load_raw_data", "build_objects", "DEFAULT_DATA_PATH"]