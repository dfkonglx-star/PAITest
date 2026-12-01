"""网站。运行：streamlit run app.py"""
import math

import matplotlib.pyplot as plt
import streamlit as st

from graph import load_map
from planner import plan, road_shape

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "DejaVu Sans"]
nodes, edges, buildings = load_map()
places = [n for n in nodes if nodes[n]["place"]]
roads = {e["no"]: e for e in edges if e["kind"] != "door"}


def name(n):
    return nodes[n]["name"]


def road_name(no):
    x, y = roads[no]["shape"][len(roads[no]["shape"]) // 2]
    near = min(places, key=lambda n: (nodes[n]["x"] - x) ** 2 + (nodes[n]["y"] - y) ** 2)
    return f"路 {no}（{name(near)} 附近）"


def draw(visit, leg, now):
    fig, ax = plt.subplots(figsize=(10, 6))
    for b in buildings:
        ax.fill(*zip(*b), color="#efe6d8")
    for no, e in roads.items():
        if no in closed:
            ax.plot(*zip(*e["shape"]), color="red", lw=3, ls="--")
        elif e["can_" + mode]:
            ax.plot(*zip(*e["shape"]), color="lightgray", lw=1.5)
    for u, v in zip(leg, leg[1:]):
        shape = road_shape(edges, u, v)
        ax.plot(*zip(*shape), color="tab:blue", lw=4)
        (x1, y1), (x2, y2) = max(zip(shape, shape[1:]), key=lambda s: math.dist(*s))  # 最长一段
        ax.annotate("", ((x1 + 2 * x2) / 3, (y1 + 2 * y2) / 3), (x1, y1), zorder=3,
                    arrowprops={"arrowstyle": "-|>", "color": "navy", "mutation_scale": 18})
    for n in places:
        ax.text(nodes[n]["x"], nodes[n]["y"] + 12, name(n), fontsize=7, ha="center")
    for k, n in enumerate([start] + visit):
        x, y = nodes[n]["x"], nodes[n]["y"]
        ax.scatter(x, y, s=200, color="tab:blue" if k in (now, now + 1) else "silver",
                   zorder=4)
        ax.text(x, y, k or "起", color="white", fontsize=9, ha="center", va="center", zorder=5)
    ax.text(1, 0, "© OpenStreetMap contributors", transform=ax.transAxes, ha="right", fontsize=6)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    plt.close(fig)
    return fig


# ---------- 选项 ----------
st.title("校园参观规划")
mode = st.radio("怎么去", ["walk", "drive"], horizontal=True,
                format_func={"walk": "走路", "drive": "驾车"}.get)
start = st.selectbox("从哪里出发", places, format_func=name)
others = [p for p in places if p != start]
targets = st.multiselect("想去哪里", others, others[1:6], format_func=name, placeholder="请选择")
budget = st.slider("有多少分钟", 10, 180, 60, 5)
with st.expander("更多"):
    stay = st.slider("每个地方停几分钟", 0, 20, 5)
    closed = st.multiselect("哪些路封了", list(roads), format_func=road_name, placeholder="没有")
    compare = st.checkbox("比较两种算法")
if not targets:
    st.stop()

# ---------- 结果 ----------
inputs = (nodes, edges, start, targets, budget, mode, stay, closed)
r = plan(*inputs)
st.success(f"可以去 {len(r['visit'])} / {len(targets)} 个地方，"
           f"{r['minutes']:.0f} 分钟，{r['metres']:.0f} 米")
if r["visit"]:
    stops = [start] + r["visit"]
    now = st.pills("按一下，看怎么去那一站", range(len(r["legs"])), default=0,
                   format_func=lambda k: f"{k + 1}. {name(stops[k + 1])}") or 0
    st.subheader(f"{name(stops[now])} → {name(stops[now + 1])}")
    st.pyplot(draw(r["visit"], r["legs"][now], now))
for text, key in (("时间不够", "skipped"), ("没有路可以到", "unreachable")):
    if r[key]:
        st.write(f"{text}：" + "、".join(map(name, r[key])))
if compare:
    ga = plan(*inputs, memetic=False)
    st.table([{"算法": title, "去了几个": len(x["visit"]), "几分钟": f"{x['minutes']:.1f}"}
              for title, x in (("遗传算法", ga), ("Memetic（使用中）", r))])
