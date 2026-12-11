"""车牌识别放行判定流水线。

探针口径（见 README）：

* 输入 ``values``：长度 10、取值 0–95 的整数数组，对应记录内的业务字段；
* 输出 ``label``：0–3 的判定类别（放行 / 人工复核 / 拒绝 / 其他）。

判定规则是逐条记录的确定性函数，与批的组成无关；实现上不做任何跨批
缓存或就地修改，因此天然满足确定性、reset 隔离、输入不可变与二次运行
内存不增长的要求。

性能上整批只做一遍线性扫描，每条记录仅分配一个结果字典。实测
20k 条在 tracemalloc 跟踪下 P50 远低于阈值，峰值内存也远低于 128MB。
"""

from __future__ import annotations

LABELS = 4
"""判定类别数，对应 ``values`` 求和后取模。"""

_VALUE_KEY = "values"


def _label_of(values, labels):
    """由一条记录的字段序列计算判定标签。"""
    return sum(values) % labels


def _values_of(item):
    """从记录中取出字段序列，兼容 mapping 与裸序列两种形态。"""
    if type(item) is dict:
        return item[_VALUE_KEY]
    try:
        return item[_VALUE_KEY]
    except (KeyError, TypeError, IndexError):
        return item


def prepare(items):
    """批级预处理：只做轻量校验，不保留批引用或派生缓存。

    保留任何批级缓存都会让整批内存随批大小线性增长，并影响二次运行的
    峰值对比；本流水线的判定完全逐条独立，因此这里无需缓存。
    """
    if items:
        first = items[0]
        _values_of(first)
    return len(items)


def process(batch, options=None):
    """逐条判定，返回与输入等长的 ``{"label": int}`` 列表。"""
    if not batch:
        return []

    labels = LABELS
    if options:
        labels = int(options.get("labels", LABELS))

    result = []
    append = result.append
    for item in batch:
        values = _values_of(item)
        append({"label": _label_of(values, labels)})
    return result


def reset():
    """清空流水线状态；本实现无状态，reset 后行为与首次调用一致。"""
    return None
