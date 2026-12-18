"""arXiv 公告批次。

arXiv 每个工作日美东 14:00 截止收稿，当晚 20:00 公告；周五、周六晚不公告。
周四 14:00 到周五 14:00 的投稿在周日晚公告，周五 14:00 到周一 14:00 的在周一晚公告。
批次用公告时刻的 UTC 日期命名（与 arXiv 列表页标注的日期一致），因此批次键只会是周一到周五。
每个批次的收稿窗口首尾相接、互不重叠，一篇论文按 v1 提交时间只会落进一个批次。
"""
import os
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
# 公告后 arXiv API 的索引会滞后一段时间，留出余量再认为该批次可抓
ANNOUNCE_DELAY_HOURS = float(os.environ.get("ARXIV_ANNOUNCE_DELAY_HOURS", "2"))


def key_of(batch_date):
    return batch_date.strftime("%Y%m%d")


def date_of(key):
    return datetime.strptime(key, "%Y%m%d").date()


def prev_batch(batch_date):
    d = batch_date - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def announce_time(batch_date):
    return datetime.combine(batch_date - timedelta(days=1), time(20), ET)


def cutoff_time(batch_date):
    days_back = 3 if batch_date.weekday() == 0 else 1
    return datetime.combine(batch_date - timedelta(days=days_back), time(14), ET)


def batch_window(batch_date):
    """该批次的收稿窗口 [start, end)，UTC。"""
    start = cutoff_time(prev_batch(batch_date)).astimezone(timezone.utc)
    end = cutoff_time(batch_date).astimezone(timezone.utc)
    return start, end


def latest_batch(now=None):
    """now 时刻已经公告（并过了索引余量）的最近一个批次。"""
    now = now or datetime.now(timezone.utc)
    d = now.astimezone(timezone.utc).date() + timedelta(days=1)
    while d.weekday() >= 5 or announce_time(d) + timedelta(hours=ANNOUNCE_DELAY_HOURS) > now:
        d -= timedelta(days=1)
    return d


def current_batch_key():
    """ARXIV_BATCH_DATE=YYYYMMDD 可手动指定批次重跑。"""
    override = os.environ.get("ARXIV_BATCH_DATE", "").strip()
    if override:
        if date_of(override).weekday() >= 5:
            raise ValueError(f"ARXIV_BATCH_DATE={override} 是周末，arXiv 批次只有周一到周五")
        return override
    return key_of(latest_batch())
