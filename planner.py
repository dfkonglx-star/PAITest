"""规划：把最短路和 AI 连起来"""
from graph import make_graph, shortest_path
from optimizer import decode, optimize

SPEED = {"walk": 72, "drive": 333}                    # 每分钟多少米


def plan(nodes, edges, start, targets, budget, mode="walk", stay=5, closed=(), memetic=True):
    graph = make_graph(nodes, edges, mode, closed)
    targets = [t for t in targets if t != start]
    reachable = [t for t in targets if shortest_path(graph, start, t)[0]]
    places = [start] + reachable
    table = [[shortest_path(graph, a, b)[1] / SPEED[mode] + stay for b in places]
             for a in places]                         # 每两个地点要几分钟
    route, minutes = decode(optimize(table, budget, memetic), table, budget)
    visit = [places[p] for p in route]

    legs, metres = [], 0                              # legs：一站一站的路
    for a, b in zip([start] + visit, visit):
        leg, d = shortest_path(graph, a, b)
        legs.append(leg)
        metres += d
    return {"visit": visit, "legs": legs, "minutes": minutes, "metres": metres,
            "skipped": [t for t in reachable if t not in visit],
            "unreachable": [t for t in targets if t not in reachable]}


def road_shape(edges, u, v):
    """从 u 到 v 这条路的真实形状"""
    for e in edges:
        if (e["u"], e["v"]) == (u, v):
            return e["shape"]
        if (e["u"], e["v"]) == (v, u):
            return e["shape"][::-1]
