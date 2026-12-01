"""地图：读取地图、最短路（Dijkstra）"""
import heapq
import json
import os

FOLDER = os.path.dirname(os.path.abspath(__file__))


def load_map():
    with open(FOLDER + "/data/map.json", encoding="utf-8") as f:
        data = json.load(f)
    return {n["id"]: n for n in data["nodes"]}, data["edges"], data["buildings"]


def make_graph(nodes, edges, mode, closed=()):
    """graph[点] = [(相邻的点, 米), ...]，只保留能走的路"""
    graph = {n: [] for n in nodes}
    for e in edges:
        if e["can_" + mode] and e["no"] not in closed:
            graph[e["u"]].append((e["v"], e["distance_m"]))
            if mode == "walk" or not e["oneway"]:
                graph[e["v"]].append((e["u"], e["distance_m"]))
    return graph


def shortest_path(graph, start, goal):
    """Dijkstra：每次处理离起点最近的点。返回（路径，米）；走不到时路径是空的"""
    dist, prev, done, queue = {start: 0}, {}, set(), [(0, start)]
    while queue:
        d, u = heapq.heappop(queue)
        if u == goal:
            path = [u]
            while path[-1] != start:
                path.append(prev[path[-1]])
            return path[::-1], d
        if u in done:
            continue
        done.add(u)
        for v, metres in graph[u]:
            if d + metres < dist.get(v, float("inf")):
                dist[v], prev[v] = d + metres, u
                heapq.heappush(queue, (dist[v], v))
    return [], float("inf")
