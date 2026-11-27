"""
models.py —— 实体类模块（角色 A：数据与建模）

数据集主题：线上歌曲音乐播放数据。
需求书中的 ShortVideo 实体类在本项目中对应为 Song，字段职责一一对应：
    video_id -> song_id
    publish_time -> 歌曲上线时间（仍叫 publish_time，方便复用 utils 的时间解析）

约定：
1. __init__ 参数顺序固定为 song_id, title, tags, play_count,
   like_count, publish_time, duration, artist，便于批量构建；
2. 所有方法只返回结果，不打印，打印交给 main.py；
3. 本模块不依赖 utils.py，避免 utils 与 models 循环导入。
"""

from datetime import datetime

# 周末判定：Python 中 Monday=0 ... Sunday=6
WEEKEND_WEEKDAYS = (5, 6)

# 流量档位阈值（与 utils 中“高流量 >= 10w”的约定保持一致）
LOW_PLAY_UPPER = 1_000            # 播放量 < 1000 为低
HIGH_PLAY_LOWER = 100_000         # 播放量 >= 10w 为高
EXPLOSIVE_PLAY_LOWER = 1_000_000  # 播放量 >= 100w 记为“爆款”

TIME_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d")


def _to_datetime(value):
    """
    把字符串或 datetime 统一转成 datetime 对象。

    :param value: datetime 对象、时间字符串或 None
    :return: datetime 对象；无法解析时返回 None
    """
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        text = value.strip()
        for fmt in TIME_FORMATS:
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
    return None


class Song:
    """线上歌曲实体类，负责保存一首歌的播放相关属性。"""

    def __init__(self, song_id, title, tags, play_count,
                 like_count, publish_time, duration, artist):
        """
        构造一首歌曲实体。

        :param song_id: 歌曲唯一 ID，如 m001
        :param title: 歌名
        :param tags: 风格标签列表，缺失时自动补为空列表
        :param play_count: 播放量（清洗后保证为正整数）
        :param like_count: 点赞数，缺失时按 0 处理
        :param publish_time: 上线时间，支持 "YYYY-MM-DD HH:MM" 字符串或 datetime
        :param duration: 时长（秒），缺失时按 0 处理
        :param artist: 歌手，缺失时记为“未知歌手”
        """
        self.song_id = song_id
        self.title = title
        self.tags = list(tags) if tags else []
        self.play_count = play_count
        self.like_count = like_count if like_count is not None else 0
        self.publish_time = _to_datetime(publish_time)
        self.duration = duration if duration is not None else 0
        self.artist = artist if artist else "未知歌手"

    def get_intro(self):
        """
        返回一句话简介。

        :return: 形如“《夏夜晚风》｜歌手：林夏｜风格：流行、夏日｜播放量：120000（高）”的字符串
        """
        tags_text = "、".join(self.tags) if self.tags else "无标签"
        return (
            f"《{self.title}》｜歌手：{self.artist}｜风格：{tags_text}"
            f"｜播放量：{self.play_count}（{self.get_play_level()}）"
        )

    def is_weekend(self):
        """
        判断歌曲是否在休息日（周六 / 周日）上线。

        :return: 休息日返回 True，否则返回 False；时间无效时返回 False
        """
        if self.publish_time is None:
            return False
        return self.publish_time.weekday() in WEEKEND_WEEKDAYS

    def get_slot(self):
        """
        返回上线时段。

        :return: "凌晨"（0~5 时）/ "上午"（6~11 时）/ "下午"（12~17 时）/ "晚间"（18~23 时）
        """
        if self.publish_time is None:
            return "未知时段"
        hour = self.publish_time.hour
        if 0 <= hour < 6:
            return "凌晨"
        if 6 <= hour < 12:
            return "上午"
        if 12 <= hour < 18:
            return "下午"
        return "晚间"

    def get_play_level(self):
        """
        返回播放量档位。

        :return: "低"（< 1000）/ "中"（1000 ~ 99999）/ "高"（>= 100000）
        """
        if self.play_count < LOW_PLAY_UPPER:
            return "低"
        if self.play_count < HIGH_PLAY_LOWER:
            return "中"
        return "高"

    def to_dict(self):
        """
        转成可直接 json.dump 的字典，用于导出清洗结果。

        :return: 包含 8 个基础字段的字典，publish_time 为 "YYYY-MM-DD HH:MM" 字符串
        """
        return {
            "song_id": self.song_id,
            "title": self.title,
            "tags": list(self.tags),
            "play_count": self.play_count,
            "like_count": self.like_count,
            "publish_time": (
                self.publish_time.strftime("%Y-%m-%d %H:%M")
                if self.publish_time else ""
            ),
            "duration": self.duration,
            "artist": self.artist,
        }

    @classmethod
    def from_dict(cls, item):
        """
        由清洗后的字典构建实体，供 build_objects 批量使用。

        :param item: 至少包含 song_id/title/play_count/publish_time 的字典
        :return: Song 实例（子类调用时返回子类实例）
        """
        return cls(
            song_id=item.get("song_id"),
            title=item.get("title", ""),
            tags=item.get("tags"),
            play_count=item.get("play_count"),
            like_count=item.get("like_count"),
            publish_time=item.get("publish_time"),
            duration=item.get("duration"),
            artist=item.get("artist"),
        )

    def __repr__(self):
        """调试用表示，便于在控制台直接查看对象。"""
        return f"<{self.__class__.__name__} {self.song_id} {self.title!r}>"


class HotSong(Song):
    """高流量歌曲子类：播放量 >= 10w 时使用，附加 hot_level 属性。"""

    def __init__(self, song_id, title, tags, play_count,
                 like_count, publish_time, duration, artist):
        """参数顺序与父类完全一致，额外计算 hot_level。"""
        super().__init__(song_id, title, tags, play_count,
                         like_count, publish_time, duration, artist)
        self.hot_level = (
            "爆款" if play_count >= EXPLOSIVE_PLAY_LOWER else "热门"
        )

    def get_intro(self):
        """
        重写简介方法，在父类结果前加流量等级前缀。

        :return: 形如“【爆款】《热浪》｜歌手：…… ”的字符串
        """
        return f"【{self.hot_level}】" + super().get_intro()


def make_song(item):
    """
    根据清洗后的字典自动选择实体类型：高流量用 HotSong，其余用 Song。

    :param item: 清洗后的字典（play_count 必须为正整数）
    :return: Song 或 HotSong 实例
    """
    play_count = item.get("play_count") or 0
    if play_count >= HIGH_PLAY_LOWER:
        return HotSong.from_dict(item)
    return Song.from_dict(item)


__all__ = ["Song", "HotSong", "make_song"]
