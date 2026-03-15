def _paginate(qs, limit: int, offset: int):
    count = qs.count()
    off = 0 if offset is None else max(0, offset)
    lim = 100 if limit is None else max(1, min(limit, 500))  # cap to protect DB
    return list(qs[off: off + lim]), count, lim, off
