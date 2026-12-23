"""営業日（土日・祝日・会社の休業日を除く）の計算。"""
from __future__ import annotations

import unicodedata
from datetime import date, timedelta

import jpholiday


MAX_CLOSED_DAYS = 60  # 1つの期間の上限。1年中が休みになる入力で、日付の計算が終わらなくなるのを防ぐ

_closed: list[tuple] = []  # (開始, 終了)。毎年の期間は (月, 日) の組、その年だけの期間は date の組


def parse_closed_periods(text: str) -> list[tuple]:
    """会社の休業日の入力を読む。1行に1つ。「12/29～1/3」は毎年、「2026/8/13～2026/8/15」はその年だけ。
    1日だけなら「～」は要らない。読めない行があれば ValueError。"""
    out: list[tuple] = []
    for line in (text or "").splitlines():
        v = unicodedata.normalize("NFKC", line).replace("〜", "~").strip()
        if not v:
            continue
        try:
            ends = [[int(x) for x in part.strip().split("/")] for part in v.split("~")]
            a, b = ends[0], ends[-1]
            if len(ends) > 2 or len(a) != len(b):
                raise ValueError
            if len(a) == 3:
                start, end = date(*a), date(*b)
                length = (end - start).days + 1
            elif len(a) == 2:
                start, end = (a[0], a[1]), (b[0], b[1])
                first, last = date(2000, *start), date(2000, *end)  # 2/29も書けるよう、うるう年で確かめる
                length = (last - first).days % 366 + 1  # 年末年始のように、年をまたいでもよい
            else:
                raise ValueError
            if not 1 <= length <= MAX_CLOSED_DAYS:
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError(f"休業日を読み取れません: {line.strip()}") from None
        out.append((start, end))
    return out


def set_closed_periods(text: str) -> None:
    """以後の営業日の計算で使う休業日を設定する。読めない行は無視する。"""
    _closed.clear()
    for line in (text or "").splitlines():
        try:
            _closed.extend(parse_closed_periods(line))
        except ValueError:
            pass


def is_closed_day(d: date) -> bool:
    md = (d.month, d.day)
    for start, end in _closed:
        if isinstance(start, date):
            if start <= d <= end:
                return True
        elif (start <= md <= end) if start <= end else (md >= start or md <= end):
            return True
    return False


def is_business_day(d: date) -> bool:
    return d.weekday() < 5 and not jpholiday.is_holiday(d) and not is_closed_day(d)


def add_business_days(start: date, n: int) -> date:
    """start の翌日から数えて、n 営業日後の日付。"""
    d = start
    while n > 0:
        d += timedelta(days=1)
        if is_business_day(d):
            n -= 1
    return d


def business_days_between(start: date, end: date) -> int:
    """start の翌日から end までに含まれる営業日の数。start より前の end は 0。"""
    if end <= start:
        return 0
    n = 0
    d = start + timedelta(days=1)
    while d <= end:
        if is_business_day(d):
            n += 1
        d += timedelta(days=1)
    return n
